from typing import Literal

from pydantic import BaseModel, Field


AllowedAction = Literal[
    "get_claim_details",
    "lookup_policy_coverage",
    "calculate_repair_estimate"
]


class PlanStep(BaseModel):
    action: AllowedAction


class ClaimPlan(BaseModel):
    claim_id: str = Field(
        pattern=r"^CLM-[0-9]+$"
    )

    steps: list[PlanStep] = Field(
        min_length=1,
        max_length=3
    )


def create_claim_plan(claim_id: str) -> ClaimPlan:

    return ClaimPlan(
        claim_id=claim_id,
        steps=[
            PlanStep(action="get_claim_details"),
            PlanStep(action="lookup_policy_coverage"),
            PlanStep(action="calculate_repair_estimate")
        ]
    )
