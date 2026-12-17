import json
from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[3]

LOG_FILE = ROOT / "data" / "processed" / "tool_calls.jsonl"


def log_tool_call(
    tool_name,
    arguments,
    status,
    duration_ms,
    error_code=None
):

    LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "arguments": arguments,
        "status": status,
        "duration_ms": duration_ms,
        "error_code": error_code
    }

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, default=str) + "\n")

    return record