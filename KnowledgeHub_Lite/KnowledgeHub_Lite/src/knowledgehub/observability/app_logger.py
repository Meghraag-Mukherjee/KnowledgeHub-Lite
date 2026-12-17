import json
import logging
from datetime import datetime, timezone


logger = logging.getLogger("knowledgehub")

logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    logger.addHandler(handler)


def log_event(
    event,
    correlation_id,
    status,
    duration_ms=None,
    details=None
):

    record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "event": event,

        "correlation_id": correlation_id,

        "status": status,

        "duration_ms": duration_ms,

        "details": details or {}
    }

    logger.info(json.dumps(record))

    return record