import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]

LOG_FILE = ROOT / "data/processed/tool_logs.jsonl"


def save_tool_log(log: dict):

    LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        LOG_FILE,
        "a",
        encoding="utf-8"
    ) as file:
        file.write(
            json.dumps(log, default=str) + "\n"
        )