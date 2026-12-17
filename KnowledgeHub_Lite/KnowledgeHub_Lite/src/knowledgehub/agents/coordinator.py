from pydantic import BaseModel, Field


class CoordinatedAssessment(BaseModel):
    claim_id: str
    policy_result: dict
    policy_finding: dict
    evidence_finding: dict
    estimate: dict | None = None
    recommendation: str
    preliminary: bool = True


def coordinate_assessment(
    claim: dict,
    policy_result: dict,
    policy_finding: dict,
    evidence_finding: dict,
    estimate: dict | None
) -> dict:

    missing = evidence_finding.get(
        "missing_evidence", []
    )

    if not policy_result.get("policy_active_on_date", False):

        recommendation = "needs_review"

    elif missing:

        recommendation = "needs_information"

    elif policy_result.get("coverage_result") != "covered":

        recommendation = "needs_review"

    else:

        recommendation = "ready_for_human_review"

    result = CoordinatedAssessment(
        claim_id=claim["claim_id"],
        policy_result=policy_result,
        policy_finding=policy_finding,
        evidence_finding=evidence_finding,
        estimate=estimate,
        recommendation=recommendation
    )

    return result.model_dump()