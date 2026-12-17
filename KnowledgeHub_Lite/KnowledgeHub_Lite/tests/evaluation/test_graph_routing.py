import pytest

from knowledgehub.workflows.claim_graph import (
    route_after_claim,
    route_after_policy,
    route_assessment
)


@pytest.mark.parametrize(
    "status,expected",
    [
        ("error", "end"),
        ("claim_loaded", "continue")
    ]
)
def test_route_after_claim(status, expected):

    state = {"status": status}

    assert route_after_claim(state) == expected


@pytest.mark.parametrize(
    "status,expected",
    [
        ("error", "end"),
        ("policy_checked", "continue")
    ]
)
def test_route_after_policy(status, expected):

    state = {"status": status}

    assert route_after_policy(state) == expected


@pytest.mark.parametrize(
    "policy_active,coverage,missing,errors,expected",
    [
        (True, "covered", [], [], "ready_for_human_review"),
        (False, "not_covered", [], [], "needs_review"),
        (True, "covered", ["police_report"], [], "needs_information"),
        (True, "covered", [], ["EVIDENCE_RETRIEVAL_ERROR"], "needs_review")
    ]
)
def test_route_assessment(
    policy_active,
    coverage,
    missing,
    errors,
    expected
):

    state = {
        "policy_result": {
            "policy_active_on_date": policy_active,
            "coverage_result": coverage
        },
        "missing_information": missing,
        "errors": errors
    }

    result = route_assessment(state)

    assert result["status"] == expected