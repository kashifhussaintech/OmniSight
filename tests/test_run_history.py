from src import run_history

def test_empty_metrics(tmp_path, monkeypatch):
    monkeypatch.setattr(run_history, 'DB_PATH', tmp_path / 'history.sqlite3')
    assert run_history.metrics()['total'] == 0
    assert run_history.recent_runs() == []

def test_real_run_aggregation(tmp_path, monkeypatch):
    monkeypatch.setattr(run_history, 'DB_PATH', tmp_path / 'history.sqlite3')
    run_history.save_run({'test': 'demo', 'status': 'passed'}, 1.25)
    run_history.save_run({'test': 'demo', 'status': 'failed', 'repaired': False}, 2.0)
    run_history.save_run({'test': 'demo', 'status': 'error'}, 0.2, 'browser unavailable')
    summary = run_history.metrics()
    assert (summary['total'], summary['passed'], summary['failed'], summary['errors']) == (3,1,1,1)
    assert summary['confirmed_repairs'] == 0
    assert summary['unknown_repairs'] == 2
    assert summary['pass_rate'] == 33.3
    assert run_history.recent_runs()[0]['error'] == 'browser unavailable'


def test_legacy_database_migration_preserves_existing_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "legacy_history.sqlite3",
    )

    with run_history.connect() as conn:
        conn.execute("""
            CREATE TABLE runs (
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

        conn.execute("""
            INSERT INTO runs (
                test_name, status, strategy, duration_seconds,
                repaired, expected, observed, error, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Legacy Test",
            "passed",
            "primary",
            1.5,
            None,
            "Success",
            "Success",
            None,
            "2026-11-01T10:00:00+00:00",
        ))

    existing_run = run_history.get_run(1)

    assert existing_run["test_name"] == "Legacy Test"
    assert existing_run["status"] == "passed"
    assert existing_run["strategy"] == "primary"
    assert existing_run["confidence"] is None
    assert existing_run["explanation"] is None
    assert existing_run["healed"] is None
    assert existing_run["repair_verified"] is None

def test_confirmed_repairs_require_healing_and_verification(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "history.sqlite3",
    )

    run_history.save_run(
        {
            "test": "Normal Test",
            "status": "passed",
            "healed": False,
            "repair_verified": True,
        },
        1.0,
    )

    run_history.save_run(
        {
            "test": "Healed Test",
            "status": "passed",
            "healed": True,
            "repair_verified": True,
        },
        1.5,
    )

    summary = run_history.metrics()

    assert summary["confirmed_repairs"] == 1

def test_correlation_id_is_persisted(tmp_path, monkeypatch):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "correlation_history.sqlite3",
    )

    correlation_id = "execution-uuid-001"

    run_id = run_history.save_run(
        {
            "test": "Correlated Test",
            "status": "passed",
            "correlation_id": correlation_id,
        },
        1.2,
    )

    saved = run_history.get_run(run_id)

    assert saved["id"] == run_id
    assert saved["correlation_id"] == correlation_id


def test_legacy_database_migration_adds_correlation_id(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        run_history,
        "DB_PATH",
        tmp_path / "legacy_correlation.sqlite3",
    )

    with run_history.connect() as conn:
        conn.execute("""
            CREATE TABLE runs (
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
        conn.execute("""
            INSERT INTO runs (
                test_name, status, duration_seconds, created_at
            )
            VALUES ('Old Test', 'passed', 1.0, '2026-11-01T10:00:00+00:00')
        """)

    legacy_run = run_history.get_run(1)

    assert legacy_run["test_name"] == "Old Test"
    assert legacy_run["correlation_id"] is None
