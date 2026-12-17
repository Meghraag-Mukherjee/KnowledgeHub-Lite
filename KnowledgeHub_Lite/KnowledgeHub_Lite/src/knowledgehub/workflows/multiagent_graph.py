import sqlite3
from pathlib import Path
from uuid import uuid4
from typing import TypedDict

from langgraph.types import interrupt, Command
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph, START, END

from knowledgehub.agents.supervisor import supervisor
from knowledgehub.agents.claims_analyst import claims_analyst
from knowledgehub.agents.policy_llm_agent import run_policy_agent
from knowledgehub.agents.repair_specialist import run_repair_specialist

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage


# ============================================================
# 1. SHARED STATE
# ============================================================

class MultiAgentState(TypedDict):

    claim_id: str
    role: str

    claim: dict | None
    policy_result: dict | None
    policy_finding: dict | None
    repair_finding: dict | None

    coordinated_assessment: dict | None

    next_worker: str
    status: str
    errors: list[str]
    reviewer_decision: dict | None


# ============================================================
# 2. SUPERVISOR
# ============================================================

def supervisor_node(state: MultiAgentState):

    if state.get("reviewer_decision") is not None:
        return {"next_worker": "finish"}

    decision = supervisor(state)

    return {
        "next_worker": decision["next_worker"]
    }


def route_supervisor(state: MultiAgentState):

    return state["next_worker"]


# ============================================================
# 3. CLAIMS ANALYST
# ============================================================

def claims_analyst_node(state: MultiAgentState):

    result = claims_analyst(state["claim_id"])

    if not result.get("ok"):
        return {
            "errors": [result.get("error_code", "CLAIM_LOOKUP_FAILED")],
            "status": "error"
        }

    claim_result = get_claim_details(state["claim_id"])

    if not claim_result.get("ok"):
        return {
            "errors": ["CLAIM_LOOKUP_FAILED"],
            "status": "error"
        }

    return {
        "claim": claim_result["claim"],
        "status": "claim_loaded"
    }


# ============================================================
# 4. POLICY SPECIALIST
# ============================================================

def policy_specialist_node(state: MultiAgentState):

    claim = state["claim"]

    coverage = lookup_policy_coverage(
        policy_number=claim["policy_number"],
        incident_date=claim["incident_date"],
        damage_type=claim["damage_type"]
    )

    if not coverage.get("ok"):
        return {
            "errors": [coverage.get("error_code", "POLICY_CHECK_FAILED")],
            "status": "error"
        }

    try:
        result = run_policy_agent(
            claim=claim,
            role=state["role"]
        )
    except Exception:
        return {
            "errors": ["POLICY_AGENT_EXECUTION_ERROR"],
            "status": "error"
        }

    if not result.get("ok"):
        return {
            "errors": [result.get("error_code", "POLICY_AGENT_FAILED")],
            "status": "error"
        }

    return {
        "policy_result": coverage,
        "policy_finding": result,
        "status": "policy_analyzed"
    }


# ============================================================
# 5. REPAIR SPECIALIST
# ============================================================

def repair_specialist_node(state: MultiAgentState):

    try:
        result = run_repair_specialist(state["claim"])
    except Exception:
        return {
            "errors": ["REPAIR_AGENT_EXECUTION_ERROR"],
            "status": "error"
        }

    if not result.get("ok"):
        return {
            "errors": [result.get("error_code", "REPAIR_ESTIMATE_FAILED")],
            "status": "error"
        }

    return {
        "repair_finding": result,
        "status": "repair_estimated"
    }


# ============================================================
# 6. PRELIMINARY ASSESSMENT
# ============================================================

def coordinator_node(state: MultiAgentState):

    claim = state["claim"]
    policy_result = state["policy_result"]
    policy_finding = state["policy_finding"]
    repair_finding = state["repair_finding"]

    missing = claim.get("evidence_missing", [])

    policy_details = policy_finding.get("finding", {})

    if not policy_result.get("policy_active_on_date", False):
        recommendation = "needs_review"

    elif policy_details.get("conflicts"):
        recommendation = "needs_review"

    elif missing:
        recommendation = "needs_information"

    elif policy_result.get("coverage_result") != "covered":
        recommendation = "needs_review"

    else:
        recommendation = "ready_for_human_review"

    assessment = {
        "claim_id": claim["claim_id"],
        "claim_status": claim["claim_status"],
        "policy_result": policy_result,
        "policy_finding": policy_finding,
        "repair_finding": repair_finding,
        "missing_information": missing,
        "recommendation": recommendation,
        "preliminary": True,
        "human_review_required": True
    }

    return {
        "coordinated_assessment": assessment,
        "status": recommendation
    }


# ============================================================
# 7. HUMAN REVIEW
# ============================================================

def human_review_node(state: MultiAgentState):

    assessment = state["coordinated_assessment"]

    decision = interrupt({
        "claim_id": state["claim_id"],
        "recommendation": assessment["recommendation"],
        "assessment": assessment,
        "message": "Human review required"
    })

    allowed_decisions = {
        "approve_for_processing",
        "request_information",
        "escalate"
    }

    if (
        not isinstance(decision, dict)
        or decision.get("decision") not in allowed_decisions
        or not isinstance(decision.get("reviewer_id"), str)
        or not decision["reviewer_id"].strip()
    ):
        raise ValueError("Invalid human review decision")

    return {
        "reviewer_decision": decision,
        "status": "review_completed"
    }


# ============================================================
# 8. BUILD LANGGRAPH
# ============================================================

builder = StateGraph(MultiAgentState)

builder.add_node("supervisor", supervisor_node)
builder.add_node("claims_analyst", claims_analyst_node)
builder.add_node("policy_specialist", policy_specialist_node)
builder.add_node("repair_specialist", repair_specialist_node)
builder.add_node("assessment_coordinator", coordinator_node)
builder.add_node("human_review", human_review_node)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "claims_analyst": "claims_analyst",
        "policy_specialist": "policy_specialist",
        "repair_specialist": "repair_specialist",
        "assessment_coordinator": "assessment_coordinator",
        "human_review": "human_review",
        "finish": END
    }
)

builder.add_edge("claims_analyst", "supervisor")
builder.add_edge("policy_specialist", "supervisor")
builder.add_edge("repair_specialist", "supervisor")
builder.add_edge("assessment_coordinator", "human_review")
builder.add_edge("human_review", "supervisor")

DB_PATH = Path("checkpoints.sqlite")
conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
checkpointer = SqliteSaver(conn)

multiagent_graph = builder.compile(checkpointer=checkpointer)


# ============================================================
# 9. INITIAL STATE
# ============================================================

def create_multiagent_state(
    claim_id: str,
    role: str = "claims_officer"
) -> MultiAgentState:

    return {
        "claim_id": claim_id,
        "role": role,
        "claim": None,
        "policy_result": None,
        "policy_finding": None,
        "repair_finding": None,
        "coordinated_assessment": None,
        "next_worker": "",
        "status": "started",
        "errors": [],
        "reviewer_decision": None
    }


# ============================================================
# 10. RUNNERS
# ============================================================

def run_multiagent_assessment(
    claim_id: str,
    role: str = "claims_officer",
    thread_id: str | None = None
) -> dict:

    thread_id = thread_id or str(uuid4())
    initial_state = create_multiagent_state(
        claim_id=claim_id,
        role=role
    )

    result = multiagent_graph.invoke(
        initial_state,
        config={
            "recursion_limit": 20,
            "configurable": {"thread_id": thread_id}
        }
    )

    return {
        "thread_id": thread_id,
        "state": result
    }


def resume_human_review(
    thread_id: str,
    decision: str,
    reviewer_id: str,
    notes: str = ""
) -> dict:

    payload = {
        "decision": decision,
        "reviewer_id": reviewer_id,
        "notes": notes
    }

    return multiagent_graph.invoke(
        Command(resume=payload),
        config={
            "recursion_limit": 20,
            "configurable": {"thread_id": thread_id}
        }
    )
