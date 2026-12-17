from pydantic import BaseModel, Field

from knowledgehub.tools.claims import get_claim_details


class ClaimFinding(BaseModel):
    claim_id: str
    policy_number: str
    incident_date: str
    claim_status: str
    vehicle_type: str
    damage_type: str
    severity: str

    evidence_present: list[str] = Field(
        default_factory=list
    )

    evidence_missing: list[str] = Field(
        default_factory=list
    )


def claims_analyst(claim_id: str) -> dict:
    """
    Retrieve authoritative claim facts.

    This worker cannot invent or modify claim details.
    """

    result = get_claim_details(claim_id)

    if not result.get("ok"):
        return {
            "ok": False,
            "error_code": result.get(
                "error_code",
                "CLAIM_LOOKUP_FAILED"
            )
        }

    claim = result["claim"]

    finding = ClaimFinding(
        claim_id=claim["claim_id"],
        policy_number=claim["policy_number"],
        incident_date=claim["incident_date"],
        claim_status=claim["claim_status"],
        vehicle_type=claim["vehicle_type"],
        damage_type=claim["damage_type"],
        severity=claim["severity"],
        evidence_present=claim.get(
            "evidence_present",
            []
        ),
        evidence_missing=claim.get(
            "evidence_missing",
            []
        )
    )

    return {
        "ok": True,
        "finding": finding.model_dump()
    }