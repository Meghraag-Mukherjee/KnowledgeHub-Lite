import json
from pathlib import Path

import pytest

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.estimates import calculate_repair_estimate


TOOLS = {
    "get_claim_details": get_claim_details,
    "lookup_policy_coverage": lookup_policy_coverage,
    "calculate_repair_estimate": calculate_repair_estimate
}


CASES_FILE = Path(__file__).with_name("tool_cases.json")

with open(CASES_FILE, encoding="utf-8") as f:
    CASES = json.load(f)


@pytest.mark.parametrize(
    "case",
    CASES,
    ids=[case["id"] for case in CASES]
)
def test_tool_case(case):

    tool = TOOLS[case["tool"]]

    result = tool(**case["arguments"])

    assert result["ok"] == case["expected_ok"]

    if not case["expected_ok"]:

        assert (
            result["error_code"]
            == case["expected_error_code"]
        )

    if "expected_coverage_result" in case:

        assert (
            result["coverage_result"]
            == case["expected_coverage_result"]
        )

    if "expected_total" in case:

        assert (
            result["total"]
            == case["expected_total"]
        )