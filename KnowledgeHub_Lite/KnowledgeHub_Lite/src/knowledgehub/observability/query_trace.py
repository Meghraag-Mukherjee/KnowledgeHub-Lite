import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]

LOG_FILE = ROOT / "data" / "processed" / "query_traces.jsonl"


def record_query_trace(
    question,
    filters,
    result,
    session_id=None
):

    LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    trace = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "session_id": session_id,

        "question": question,

        "filters": filters,

        "sources": [
            citation.get("document_id")
            for citation in result.get("citations", [])
        ],

        "answer": result.get("answer"),

        "abstained": result.get("abstained")
    }

    with open(
        LOG_FILE,
        "a",
        encoding="utf-8"
    ) as file:

        file.write(
            json.dumps(trace) + "\n"
        )

    return trace