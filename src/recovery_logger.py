import json
from datetime import datetime, timezone
from pathlib import Path


def log_recovery(event, log_path="artifacts/recovery_log.jsonl"):
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **event
    }

    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")

    return record