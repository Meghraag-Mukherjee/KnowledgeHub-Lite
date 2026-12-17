from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.estimates import calculate_repair_estimate


def test_claim_not_found():

    result = get_claim_details("CLM-9999")

    assert result["ok"] is False
    assert result["error_code"] == "CLAIM_NOT_FOUND"


def test_invalid_policy_date():

    result = lookup_policy_coverage(
        "POLICY-5004",
        "invalid-date",
        "front_bumper"
    )

    assert result["ok"] is False
    assert result["error_code"] == "INVALID_INPUT"


def test_invalid_estimate_severity():

    result = calculate_repair_estimate(
        "front_bumper",
        "hatchback",
        "extreme"
    )

    assert result["ok"] is False
    assert result["error_code"] == "INVALID_INPUT"


def test_estimate_determinism():

    first = calculate_repair_estimate(
        "front_bumper",
        "hatchback",
        "moderate"
    )

    second = calculate_repair_estimate(
        "front_bumper",
        "hatchback",
        "moderate"
    )

    assert first == second