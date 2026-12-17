from langgraph.types import Command

from knowledgehub.review.reviews import (
    get_review_request,
    record_review_decision
)

from knowledgehub.workflows.review_graph import review_graph


def submit_review_decision(
    review_id: str,
    decision: str,
    reviewer_id: str,
    reason: str = "",
    new_recommendation: str | None = None
):

    # 1. Retrieve review
    review_result = get_review_request(review_id)

    if not review_result["ok"]:
        return review_result

    review = review_result["review"]

    # 2. Ensure review is still pending
    if review["current_status"] != "pending_review":

        return {
            "ok": False,
            "error_code": "REVIEW_ALREADY_DECIDED"
        }

    # 3. Use the original checkpoint thread
    config = {
        "configurable": {
            "thread_id": review["thread_id"]
        }
    }

    # 4. Verify graph is paused
    snapshot = review_graph.get_state(config)

    if "human_review" not in snapshot.next:

        return {
            "ok": False,
            "error_code": "REVIEW_NOT_PAUSED"
        }

    # 5. Record human decision
    decision_result = record_review_decision(
        review_id=review_id,
        decision=decision,
        reviewer_id=reviewer_id,
        reason=reason,
        new_recommendation=new_recommendation
    )

    if not decision_result["ok"]:
        return decision_result

    # 6. Resume the same LangGraph checkpoint
    try:

        resumed = review_graph.invoke(
            Command(resume=decision_result),
            config=config
        )

    except Exception:

        return {
            "ok": False,
            "error_code": "WORKFLOW_RESUME_FAILED",
            "review_id": review_id,
            "decision_id": decision_result["decision_id"]
        }

    # 7. Return result
    return {
        "ok": True,
        "review_id": review_id,
        "decision": decision_result,
        "workflow_result": resumed
    }