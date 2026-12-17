import sqlite3

from pathlib import Path
from typing import TypedDict

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.types import interrupt

from langgraph.checkpoint.sqlite import SqliteSaver

from knowledgehub.workflows.specialist_graph import (
    specialist_graph
)


ROOT = Path(__file__).resolve().parents[3]

CHECKPOINT_FILE = (
    ROOT / "data" / "processed" / "review_checkpoints.sqlite"
)

CHECKPOINT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)


class ReviewState(TypedDict):

    claim_id: str

    claim: dict

    policy_result: dict

    retrieved_evidence: list[dict]

    estimate: dict | None

    policy_finding: dict | None

    evidence_finding: dict | None

    coordinated_assessment: dict | None

    original_recommendation: str | None

    reviewer_decision: dict | None

    status: str


# Run the specialist workflow
def run_specialists(state: ReviewState):

    result = specialist_graph.invoke({
        "claim": state["claim"],
        "policy_result": state["policy_result"],
        "retrieved_evidence": state["retrieved_evidence"],
        "estimate": state["estimate"],
        "policy_finding": None,
        "evidence_finding": None,
        "coordinated_assessment": None,
        "next_worker": ""
    })

    assessment = result["coordinated_assessment"]

    return {
        "policy_finding": result["policy_finding"],
        "evidence_finding": result["evidence_finding"],
        "coordinated_assessment": assessment,
        "original_recommendation": assessment["recommendation"],
        "status": "awaiting_human_review"
    }


# Pause for a human decision
def human_review(state: ReviewState):

    decision = interrupt({
        "claim_id": state["claim_id"],
        "recommendation": state["original_recommendation"],
        "policy_finding": state["policy_finding"],
        "evidence_finding": state["evidence_finding"],
        "message": "Human review required"
    })

    return {
        "reviewer_decision": decision,
        "status": "review_decision_received"
    }


# Build graph
builder = StateGraph(ReviewState)

builder.add_node(
    "run_specialists",
    run_specialists
)

builder.add_node(
    "human_review",
    human_review
)

builder.add_edge(
    START,
    "run_specialists"
)

builder.add_edge(
    "run_specialists",
    "human_review"
)

builder.add_edge(
    "human_review",
    END
)


connection = sqlite3.connect(
    str(CHECKPOINT_FILE),
    check_same_thread=False
)

checkpointer = SqliteSaver(connection)

review_graph = builder.compile(
    checkpointer=checkpointer
)