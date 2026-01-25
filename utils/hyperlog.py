import json
import os
from datetime import datetime, timezone
from typing import Any, Dict

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "hyperlog.jsonl")


def log_event(event_type: str, payload: Dict[str, Any]) -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        "payload": payload,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
