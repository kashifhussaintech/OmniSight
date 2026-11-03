import json
from datetime import datetime
from src.recovery_logger import log_recovery


def test_recovery_log_created(tmp_path):
    log_file = tmp_path / "recovery_log.jsonl"
    event = {
        "event": "self_healing",
        "strategy": "role",
        "confidence": 0.95,
        "status": "success",
    }

    result = log_recovery(event, log_file)

    assert log_file.exists()
    assert result["event"] == "self_healing"
    assert "timestamp" in result

    with open(log_file, encoding="utf-8") as file:
        saved_event = json.loads(file.readline())

    assert saved_event["confidence"] == 0.95
    assert saved_event["status"] == "success"


def test_multiple_recovery_logs(tmp_path):
    log_file = tmp_path / "recovery_log.jsonl"

    log_recovery({"status": "success"}, log_file)
    log_recovery({"status": "failed"}, log_file)

    with open(log_file, encoding="utf-8") as file:
        records = [json.loads(line) for line in file]

    assert len(records) == 2
    assert records[0]["status"] == "success"
    assert records[1]["status"] == "failed"


def test_recovery_events_have_unique_ids(tmp_path):
    log_file = tmp_path / "recovery_log.jsonl"

    first = log_recovery({"status": "success"}, log_file)
    second = log_recovery({"status": "failed"}, log_file)

    assert first["event_id"]
    assert second["event_id"]
    assert first["event_id"] != second["event_id"]


def test_generated_timestamp_cannot_be_overridden(tmp_path):
    log_file = tmp_path / "recovery_log.jsonl"

    result = log_recovery(
        {"status": "success", "timestamp": "fake-timestamp"},
        log_file,
    )

    assert result["timestamp"] != "fake-timestamp"

    parsed_timestamp = datetime.fromisoformat(result["timestamp"])
    assert parsed_timestamp.tzinfo is not None
