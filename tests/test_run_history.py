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
