from knowledgehub.review.reviews import (
    get_connection,
    initialize_reviews
)


def get_case_audit(case_id: str) -> dict:

    initialize_reviews()

    with get_connection() as conn:

        reviews = conn.execute(
            """
            SELECT *
            FROM reviews
            WHERE claim_id = ?
            ORDER BY created_at
            """,
            (case_id,)
        ).fetchall()

        decisions = conn.execute(
            """
            SELECT d.*
            FROM review_decisions d
            JOIN reviews r
                ON d.review_id = r.review_id
            WHERE r.claim_id = ?
            ORDER BY d.decided_at
            """,
            (case_id,)
        ).fetchall()

    timeline = []

    for row in reviews:

        timeline.append({
            "event": "review_requested",
            "timestamp": row["created_at"],
            "review_id": row["review_id"],
            "claim_id": row["claim_id"],
            "original_recommendation": row[
                "original_recommendation"
            ],
            "status": "pending_review"
        })

    for row in decisions:

        timeline.append({
            "event": "review_decision",
            "timestamp": row["decided_at"],
            "review_id": row["review_id"],
            "reviewer_id": row["reviewer_id"],
            "decision": row["decision"],
            "reason": row["reason"],
            "old_status": row["old_status"],
            "new_status": row["new_status"],
            "new_recommendation": row["new_recommendation"]
        })

    timeline.sort(key=lambda item: item["timestamp"])

    return {
        "case_id": case_id,
        "timeline": timeline,
        "total_events": len(timeline)
    }