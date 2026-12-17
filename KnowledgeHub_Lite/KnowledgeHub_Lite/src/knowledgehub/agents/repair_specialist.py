from pydantic import BaseModel, Field

from knowledgehub.tools.estimates import (
    calculate_repair_estimate
)


# --------------------------------------------------
# 1. Structured output schema
# --------------------------------------------------

class RepairFinding(BaseModel):

    claim_id: str

    damage_type: str

    vehicle_type: str

    severity: str

    parts: float

    labour: float

    tax: float

    total: float

    currency: str

    line_items: list[dict] = Field(
        default_factory=list
    )

    assumptions: list[str] = Field(
        default_factory=list
    )

    explanation: str

    preliminary: bool = True


# --------------------------------------------------
# 2. Repair Specialist
# --------------------------------------------------

def run_repair_specialist(claim: dict) -> dict:

    result = calculate_repair_estimate(
        damage_type=claim["damage_type"],
        vehicle_type=claim["vehicle_type"],
        severity=claim["severity"]
    )

    if not result.get("ok"):

        return {
            "ok": False,
            "error_code": result.get(
                "error_code",
                "ESTIMATE_FAILED"
            )
        }

    # Use only authoritative rate-card outputs.
    parts = result["parts"]
    labour = result["labour"]
    tax = result["tax"]
    total = result["total"]

    explanation = (
        f"The indicative repair estimate for "
        f"{claim['damage_type']} damage on a "
        f"{claim['vehicle_type']} with "
        f"{claim['severity']} severity is "
        f"{result['currency']} {total:,.2f}. "
        f"This includes parts of {parts:,.2f}, "
        f"labour of {labour:,.2f}, "
        f"and tax of {tax:,.2f}. "
        f"The estimate is based on the synthetic "
        f"rate card and requires human review."
    )

    finding = RepairFinding(
        claim_id=claim["claim_id"],
        damage_type=claim["damage_type"],
        vehicle_type=claim["vehicle_type"],
        severity=claim["severity"],
        parts=parts,
        labour=labour,
        tax=tax,
        total=total,
        currency=result["currency"],
        line_items=result["line_items"],
        assumptions=result["assumptions"],
        explanation=explanation
    )

    return {
        "ok": True,
        "finding": finding.model_dump()
    }