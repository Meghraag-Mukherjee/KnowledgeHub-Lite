from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.estimates import calculate_repair_estimate


def fixed_claim_workflow(claim_id: str):

    claim_result = get_claim_details(claim_id)

    if not claim_result["ok"]:
        return claim_result

    claim = claim_result["claim"]

    coverage = lookup_policy_coverage(
        claim["policy_number"],
        claim["incident_date"],
        claim["damage_type"]
    )

    if not coverage["ok"]:
        return coverage

    estimate = calculate_repair_estimate(
        claim["damage_type"],
        claim["vehicle_type"],
        claim["severity"]
    )

    return {
        "claim": claim_result,
        "coverage": coverage,
        "estimate": estimate,
        "preliminary": True
    }