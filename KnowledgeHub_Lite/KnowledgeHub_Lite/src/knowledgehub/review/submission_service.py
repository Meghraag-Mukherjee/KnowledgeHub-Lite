from uuid import uuid4

from knowledgehub.workflows.assessment_service import (
    run_preliminary_assessment
)

from knowledgehub.workflows.review_graph import review_graph

from knowledgehub.review.reviews import create_review_request
from knowledgehub.review.reviews import (
    get_connection,
    initialize_reviews
)
from knowledgehub.review.reviews import get_review_request
def submit_claim_for_review(claim_id: str,idempotency_key: str | None = None):
    initialize_reviews()
    if idempotency_key:
        with get_connection() as conn:
         
                existing = conn.execute(
                    """
                    SELECT review_id, claim_id
                    FROM reviews
                    WHERE idempotency_key = ?
                    """,
                    (idempotency_key,)
                ).fetchone()
         
        if existing:
         
                if existing["claim_id"] != claim_id:
                    return {
                        "ok": False,
                        "error_code": "IDEMPOTENCY_KEY_CONFLICT"
                    }
         
                return get_review_request(
                    existing["review_id"]
                )["review"]
        
 
    


    assessment = run_preliminary_assessment(claim_id)

    if assessment["status"] == "error":
        return {
            "ok": False,
            "error_code": "ASSESSMENT_FAILED",
            "errors": assessment["errors"]
        }

    # Retrieve authoritative claim state from the assessment checkpoint.
    from knowledgehub.workflows.claim_graph import claim_assessment_graph

    config = {
        "configurable": {
            "thread_id": assessment["thread_id"]
        }
    }

    state = claim_assessment_graph.get_state(config).values

    thread_id = f"review-{uuid4().hex}"

    review_config = {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": 15
    }

    review_graph.invoke(
        {
            "claim_id": claim_id,
            "claim": state["claim"],
            "policy_result": state["policy_result"],
            "retrieved_evidence": state["retrieved_evidence"],
            "estimate": state["estimate"],
            "policy_finding": None,
            "evidence_finding": None,
            "coordinated_assessment": None,
            "original_recommendation": None,
            "reviewer_decision": None,
            "status": "started"
        },
        config=review_config
    )

    snapshot = review_graph.get_state(review_config)

    if "human_review" not in snapshot.next:
        return {
            "ok": False,
            "error_code": "REVIEW_INTERRUPT_FAILED"
        }

    references = (
        snapshot.values["policy_finding"].get("citations", [])
        + snapshot.values["evidence_finding"].get("citations", [])
    )

    review = create_review_request(
    claim_id=claim_id,
    recommendation=snapshot.values["original_recommendation"],
    rationale="Preliminary assessment requires human review.",
    evidence_references=references,
    thread_id=thread_id,
    idempotency_key=idempotency_key
)
    return review