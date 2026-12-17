import pytest

from knowledgehub.services.reliability import (
    retry_transient,
    TransientError,
    PermanentError
)

from knowledgehub.services.fallback import generation_fallback


# R01: Transient failure followed by success
def test_transient_recovery():

    attempts = 0

    @retry_transient(
        max_retries=2,
        base_delay=0
    )
    def operation():

        nonlocal attempts
        attempts += 1

        if attempts == 1:
            raise TransientError("Temporary timeout")

        return "success"

    result = operation()

    assert result == "success"
    assert attempts == 2


# R02: Retry exhaustion
def test_retry_exhaustion():

    attempts = 0

    @retry_transient(
        max_retries=2,
        base_delay=0
    )
    def operation():

        nonlocal attempts
        attempts += 1

        raise TransientError("Service unavailable")

    with pytest.raises(TransientError):
        operation()

    assert attempts == 3


# R03: Permanent errors are not retried
def test_permanent_error():

    attempts = 0

    @retry_transient(
        max_retries=2,
        base_delay=0
    )
    def operation():

        nonlocal attempts
        attempts += 1

        raise PermanentError("Invalid claim ID")

    with pytest.raises(PermanentError):
        operation()

    assert attempts == 1


# R04: Gemini fallback preserves citations
def test_generation_fallback():

    documents = [
        {
            "chunk_id": "POL-001_14",
            "content": "Synthetic motor policy evidence.",
            "metadata": {
                "document_id": "POL-001",
                "source_type": "policy",
                "page": 1
            }
        }
    ]

    result = generation_fallback(documents)

    assert result["abstained"] is True

    assert (
        result["error_code"]
        == "GENERATION_UNAVAILABLE"
    )

    assert len(result["citations"]) == 1

    assert (
        result["citations"][0]["chunk_id"]
        == "POL-001_14"
    )


# R05: Idempotency key prevents duplicate review records
def test_review_idempotency(tmp_path, monkeypatch):

    import knowledgehub.review.reviews as reviews

    test_db = tmp_path / "reviews.sqlite"

    monkeypatch.setattr(
        reviews,
        "DB_FILE",
        test_db
    )

    reviews.initialize_reviews()

    arguments = {
        "claim_id": "CLM-1004",
        "recommendation": "needs_information",
        "rationale": "Synthetic review",
        "evidence_references": [],
        "thread_id": "test-thread",
        "idempotency_key": "test-key-001"
    }

    first = reviews.create_review_request(**arguments)

    second = reviews.create_review_request(**arguments)

    assert first["review_id"] == second["review_id"]