"""Persistent history for actual OmniSight demo test executions."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / 'artifacts' / 'run_history.sqlite3'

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
        conn.execute('''CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_name TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('passed','failed','error')),
            strategy TEXT,
            duration_seconds REAL NOT NULL,
            repaired INTEGER,
            expected TEXT,
            observed TEXT,
            error TEXT,
            created_at TEXT NOT NULL
        )''')

def save_run(result, duration_seconds, error=None):
    initialize()
    status = result.get('status', 'error')
    if status not in ('passed', 'failed', 'error'):
        status = 'error'
    # Null means unknown, not false. The current demo cannot prove a repair.
    repaired = result.get('repaired')
    with connect() as conn:
        cursor = conn.execute('''INSERT INTO runs
            (test_name,status,strategy,duration_seconds,repaired,expected,observed,error,created_at)
            VALUES (?,?,?,?,?,?,?,?,?)''', (
            str(result.get('test') or 'OmniSight Demo'), status,
            result.get('strategy'), max(0.0, float(duration_seconds)),
            None if repaired is None else int(bool(repaired)),
            result.get('expected'), result.get('observed'), error,
            datetime.now(timezone.utc).isoformat(),
        ))
        return cursor.lastrowid

def recent_runs(limit=30):
    initialize()
    limit = min(max(int(limit), 1), 100)
    with connect() as conn:
        rows = conn.execute('SELECT * FROM runs ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
        return [dict(row) | {'repaired': None if row['repaired'] is None else bool(row['repaired'])} for row in rows]

def metrics():
    initialize()
    with connect() as conn:
        row = conn.execute('''SELECT COUNT(*) total,
            SUM(CASE WHEN status='passed' THEN 1 ELSE 0 END) passed,
            SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) failed,
            SUM(CASE WHEN status='error' THEN 1 ELSE 0 END) errors,
            SUM(CASE WHEN repaired=1 THEN 1 ELSE 0 END) confirmed_repairs,
            SUM(CASE WHEN repaired IS NULL THEN 1 ELSE 0 END) unknown_repairs,
            AVG(duration_seconds) average_duration FROM runs''').fetchone()
    data = dict(row)
    return {k: (v or 0) for k,v in data.items()} | {
        'pass_rate': round(100 * (data['passed'] or 0) / data['total'], 1) if data['total'] else 0,
        'average_duration': round(data['average_duration'] or 0, 3),
    }
