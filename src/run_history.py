"""Persistent history for actual OmniSight demo test executions."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "artifacts" / "run_history.sqlite3"

VALID_STATUSES = {"passed", "failed", "error"}

RECOVERY_COLUMNS = {
    "healed": "INTEGER",
    "repair_verified": "INTEGER",
    "confidence": "REAL",
    "explanation": "TEXT",
    "repair_reason": "TEXT",
    "correlation_id": "TEXT",
}


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def initialize():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_name TEXT NOT NULL,
                status TEXT NOT NULL
                    CHECK(status IN ('passed','failed','error')),
                strategy TEXT,
                duration_seconds REAL NOT NULL,
                repaired INTEGER,
                expected TEXT,
                observed TEXT,
                error TEXT,
                created_at TEXT NOT NULL
            )
        """)

        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(runs)"
            ).fetchall()
        }

        for column, column_type in RECOVERY_COLUMNS.items():
            if column not in existing_columns:
                conn.execute(
                    f"ALTER TABLE runs ADD COLUMN {column} {column_type}"
                )


def serialize_run(row):
    if row is None:
        return None

    data = dict(row)

    for field in ("repaired", "healed", "repair_verified"):
        if field in data:
            data[field] = (
                None if data[field] is None
                else bool(data[field])
            )

    return data


def save_run(result, duration_seconds, error=None):
    initialize()

    status = result.get("status", "error")
    if status not in VALID_STATUSES:
        status = "error"

    healed = result.get("healed")
    repair_verified = result.get("repair_verified")

    # A confirmed repair requires both locator healing and outcome verification.
    if healed is not None and repair_verified is not None:
        repaired = bool(healed) and bool(repair_verified)
    else:
        # Preserve legacy records that do not contain recovery evidence.
        repaired = result.get("repaired")

    with connect() as conn:
        cursor = conn.execute("""
            INSERT INTO runs (
                test_name,
                status,
                strategy,
                duration_seconds,
                repaired,
                expected,
                observed,
                error,
                created_at,
                healed,
                repair_verified,
                confidence,
                explanation,
                repair_reason,
                correlation_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(result.get("test") or "OmniSight Demo"),
            status,
            result.get("strategy"),
            max(0.0, float(duration_seconds)),
            None if repaired is None else int(bool(repaired)),
            result.get("expected"),
            result.get("observed"),
            error,
            datetime.now(timezone.utc).isoformat(),
            None if healed is None else int(bool(healed)),
            None if repair_verified is None else int(bool(repair_verified)),
            result.get("confidence"),
            result.get("explanation"),
            result.get("repair_reason", result.get("reason")),
            result.get("correlation_id"),
        ))

        return cursor.lastrowid


def recent_runs(limit=30, status=None):
    initialize()

    limit = min(max(int(limit), 1), 100)

    if status is not None and status not in VALID_STATUSES:
        raise ValueError("Invalid execution status")

    query = "SELECT * FROM runs"
    parameters = []

    if status is not None:
        query += " WHERE status = ?"
        parameters.append(status)

    query += " ORDER BY id DESC LIMIT ?"
    parameters.append(limit)

    with connect() as conn:
        rows = conn.execute(query, parameters).fetchall()

    return [serialize_run(row) for row in rows]


def get_run(run_id):
    initialize()

    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM runs WHERE id = ?",
            (run_id,),
        ).fetchone()

    return serialize_run(row)


def metrics():
    initialize()

    with connect() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*) total,
                SUM(CASE WHEN status='passed'
                    THEN 1 ELSE 0 END) passed,
                SUM(CASE WHEN status='failed'
                    THEN 1 ELSE 0 END) failed,
                SUM(CASE WHEN status='error'
                    THEN 1 ELSE 0 END) errors,
                SUM(CASE WHEN repaired=1
                    THEN 1 ELSE 0 END) confirmed_repairs,
                SUM(CASE WHEN repaired IS NULL
                    THEN 1 ELSE 0 END) unknown_repairs,
                AVG(duration_seconds) average_duration
            FROM runs
        """).fetchone()

    data = dict(row)

    return {
        **{key: (value or 0) for key, value in data.items()},
        "pass_rate": (
            round(100 * (data["passed"] or 0) / data["total"], 1)
            if data["total"] else 0
        ),
        "average_duration": round(
            data["average_duration"] or 0, 3
        ),
    }
