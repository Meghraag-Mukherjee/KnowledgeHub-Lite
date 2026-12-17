from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from knowledgehub.agents.policy_specialist import policy_specialist
from knowledgehub.agents.evidence_specialist import evidence_specialist
from knowledgehub.agents.coordinator import coordinate_assessment


class SpecialistState(TypedDict):
    claim: dict
    policy_result: dict
    retrieved_evidence: list[dict]
    estimate: dict | None

    policy_finding: dict | None
    evidence_finding: dict | None
    coordinated_assessment: dict | None

    next_worker: str


def supervisor(state: SpecialistState):

    if state.get("policy_finding") is None:
        return {"next_worker": "policy"}

    if state.get("evidence_finding") is None:
        return {"next_worker": "evidence"}

    return {"next_worker": "coordinator"}


def route_worker(state: SpecialistState):
    return state["next_worker"]


def policy_worker(state: SpecialistState):

    return {
        "policy_finding": policy_specialist(
            state["claim"],
            state["retrieved_evidence"]
        )
    }


def evidence_worker(state: SpecialistState):

    return {
        "evidence_finding": evidence_specialist(
            state["claim"],
            state["retrieved_evidence"]
        )
    }


def coordinator_worker(state: SpecialistState):

    return {
        "coordinated_assessment": coordinate_assessment(
            claim=state["claim"],
            policy_result=state["policy_result"],
            policy_finding=state["policy_finding"],
            evidence_finding=state["evidence_finding"],
            estimate=state["estimate"]
        )
    }


builder = StateGraph(SpecialistState)

builder.add_node("supervisor", supervisor)
builder.add_node("policy", policy_worker)
builder.add_node("evidence", evidence_worker)
builder.add_node("coordinator", coordinator_worker)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_worker,
    {
        "policy": "policy",
        "evidence": "evidence",
        "coordinator": "coordinator"
    }
)

builder.add_edge("policy", "supervisor")
builder.add_edge("evidence", "supervisor")
builder.add_edge("coordinator", END)

specialist_graph = builder.compile()