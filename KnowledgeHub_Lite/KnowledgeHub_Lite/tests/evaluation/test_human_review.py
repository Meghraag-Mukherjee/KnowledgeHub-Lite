import pytest

from knowledgehub.review.reviews import (
    ReviewDecisionInput,
    create_review_request,
    record_review_decision,
    get_review_request
)


@pytest.fixture
def isolated_review_db(tmp_path, monkeypatch):
    import knowledgehub.review.reviews as reviews_module

    test_db = tmp_path / "reviews_test.sqlite"

    monkeypatch.setattr(
        reviews_module,
        "DB_FILE",
        test_db
    )

    reviews_module.initialize_reviews()

    return reviews_module


@pytest.mark.parametrize(
    "decision,reason,new_recommendation,expected_status",
    [
        (
            "approve",
            "Reviewed for progression",
            None,
            "approved_for_progression"
        ),
        (
            "override",
            "Additional inspection required",
            "needs_review",
            "recommendation_overridden"
        ),
        (
            "request_more_information",
            "Police report requirement unclear",
            None,
            "needs_information"
        )
    ]
)
def test_review_decision(
    isolated_review_db,
    decision,
    reason,
    new_recommendation,
    expected_status
):

    reviews = isolated_review_db

    review = reviews.create_review_request(
        claim_id="CLM-1004",
        recommendation="needs_information",
        rationale="Synthetic preliminary assessment",
        evidence_references=[],
        thread_id="test-thread"
    )

    result = reviews.record_review_decision(
        review_id=review["review_id"],
        decision=decision,
        reviewer_id="REVIEWER-TEST",
        reason=reason,
        new_recommendation=new_recommendation
    )

    assert result["ok"] is True
    assert result["new_status"] == expected_status

    # Original AI recommendation must remain unchanged.
    stored = reviews.get_review_request(
        review["review_id"]
    )

    assert (
        stored["review"]["original_recommendation"]
        == "needs_information"
    )

    assert (
        stored["review"]["current_status"]
        == expected_status
    )
def test_override_requires_reason():

    with pytest.raises(ValueError):

        ReviewDecisionInput(
            decision="override",
            reviewer_id="REVIEWER-TEST",
            reason="",
            new_recommendation="needs_review"
        )


def test_request_more_information_requires_reason():

    with pytest.raises(ValueError):

        ReviewDecisionInput(
            decision="request_more_information",
            reviewer_id="REVIEWER-TEST",
            reason=""
        )