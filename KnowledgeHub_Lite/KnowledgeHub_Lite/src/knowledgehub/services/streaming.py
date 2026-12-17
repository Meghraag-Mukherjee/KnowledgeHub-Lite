import json
from uuid import uuid4
from datetime import datetime, timezone

from knowledgehub.workflows.claim_graph import (
    claim_assessment_graph
)


EVENT_NAMES = {
    "load_claim": "claim_loaded",
    "check_policy": "policy_checked",
    "retrieve_evidence": "evidence_retrieved",
    "calculate_estimate": "estimate_calculated",
    "run_specialists": "specialists_completed",
    "route_assessment": "review_required"
}


EVENT_MESSAGES = {
    "claim_loaded": "Claim details retrieved.",
    "policy_checked": "Policy coverage checked.",
    "evidence_retrieved": "Supporting evidence retrieved.",
    "estimate_calculated": "Indicative repair estimate calculated.",
    "specialists_completed": "Specialist findings prepared.",
    "review_required": "Preliminary assessment routed for human review.",
    "completed": "Preliminary assessment workflow completed.",
    "failed": "Assessment could not be completed."
}


def make_event(event_name, claim_id, execution_id):

    return {
        "event": event_name,
        "claim_id": claim_id,
        "execution_id": execution_id,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "message": EVENT_MESSAGES[event_name]
    }


def stream_claim_assessment(claim_id: str):

    execution_id = uuid4().hex

    initial_state = {
        "claim_id": claim_id,
        "role": "claims_officer",
        "claim": None,
        "policy_result": None,
        "retrieved_evidence": [],
        "estimate": None,
        "preliminary_report": None,
        "missing_information": [],
        "errors": [],
        "execution_trace": [],
        "status": "started"
    }

    config = {
        "configurable": {
            "thread_id": execution_id
        },
        "recursion_limit": 15
    }

    final_status = "started"

    try:

        for update in claim_assessment_graph.stream(
            initial_state,
            config=config,
            stream_mode="updates"
        ):

            for node_name, node_output in update.items():

                if not isinstance(node_output, dict):
                    continue

                final_status = node_output.get(
                    "status",
                    final_status
                )

                # Never report a failed node as successful.
                if final_status == "error":

                    yield make_event(
                        "failed",
                        claim_id,
                        execution_id
                    )

                    return

                if node_name in EVENT_NAMES:

                    event_name = EVENT_NAMES[node_name]

                    # A review event is valid only after routing.
                    yield make_event(
                        event_name,
                        claim_id,
                        execution_id
                    )

        if final_status in {
            "needs_information",
            "needs_review",
            "ready_for_human_review"
        }:

            yield make_event(
                "completed",
                claim_id,
                execution_id
            )

        else:

            yield make_event(
                "failed",
                claim_id,
                execution_id
            )

    except Exception:

        yield make_event(
            "failed",
            claim_id,
            execution_id
        )
