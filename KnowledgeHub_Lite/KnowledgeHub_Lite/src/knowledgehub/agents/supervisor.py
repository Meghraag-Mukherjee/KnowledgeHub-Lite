from typing import Literal

from pydantic import BaseModel


WorkerName = Literal[
    "claims_analyst",
    "policy_specialist",
    "repair_specialist",
    "assessment_coordinator",
    "finish"
]


class SupervisorDecision(BaseModel):
    next_worker: WorkerName
    reason: str


def supervisor(state: dict) -> dict:

    if state.get("errors"):
        return SupervisorDecision(
            next_worker="finish",
            reason="Workflow error occurred."
        ).model_dump()

    if state.get("claim") is None:
        return SupervisorDecision(
            next_worker="claims_analyst",
            reason="Claim details are required."
        ).model_dump()

    if state.get("policy_finding") is None:
        return SupervisorDecision(
            next_worker="policy_specialist",
            reason="Policy analysis is required."
        ).model_dump()

    if state.get("repair_finding") is None:
        return SupervisorDecision(
            next_worker="repair_specialist",
            reason="Repair estimate is required."
        ).model_dump()

    if state.get("coordinated_assessment") is None:
        return SupervisorDecision(
            next_worker="assessment_coordinator",
            reason="Prepare preliminary assessment."
        ).model_dump()

    return SupervisorDecision(
        next_worker="finish",
        reason="Assessment completed."
    ).model_dump()