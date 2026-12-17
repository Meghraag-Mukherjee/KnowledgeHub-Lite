from uuid import uuid4

from knowledgehub.workflows.claim_graph import (
    claim_assessment_graph
)


def run_preliminary_assessment(
    claim_id: str,
    role: str = "claims_officer"
):

    initial_state = {
        "claim_id": claim_id,
        "role": role,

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

    # Each assessment receives its own checkpoint thread.
    thread_id = f"{claim_id}-{uuid4().hex}"

    config = {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": 15
    }

    result = claim_assessment_graph.invoke(
        initial_state,
        config=config
    )

    report = result.get("preliminary_report") or {}
    policy = result.get("policy_result") or {}

    return {
        "claim_id": claim_id,
        "policy_status": (
            "active"
            if policy.get("policy_active_on_date") is True
            else "inactive"
            if policy.get("policy_active_on_date") is False
            else "unknown"
        ),
        "coverage_result": policy.get("coverage_result"),
        "citations": report.get("citations", []),
        "missing_information": result.get(
            "missing_information", []
        ),
        "estimate": result.get("estimate"),
        "recommendation": (
            "Human review required. "
            "This is a preliminary assessment only."
        ),
        "status": result["status"],
        "errors": result.get("errors", []),
        "preliminary_report": result.get(
            "preliminary_report"
        ),
        "execution_trace": result.get(
            "execution_trace", []
        ),
        "thread_id": thread_id
    }