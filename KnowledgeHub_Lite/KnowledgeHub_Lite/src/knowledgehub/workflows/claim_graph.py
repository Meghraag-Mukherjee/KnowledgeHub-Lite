import time
from datetime import datetime, timezone

from langgraph.graph import StateGraph, START, END
#from langgraph.checkpoint.memory import InMemorySaver
import sqlite3
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from knowledgehub.workflows.state import ClaimAssessmentState

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.estimates import calculate_repair_estimate

from knowledgehub.retrieval.dense import dense_search


# --------------------------------
# Helper: execution trace
# --------------------------------

def make_trace(node, started, status):

    return {
        "node": node,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "duration_ms": round(
            (time.perf_counter() - started) * 1000,
            2
        ),
        "status": status
    }


# --------------------------------
# Node 1: Load Claim
# --------------------------------

def load_claim(state: ClaimAssessmentState):

    started = time.perf_counter()

    result = get_claim_details(state["claim_id"])

    if not result["ok"]:

        return {
            "status": "error",
            "errors": [result["error_code"]],
            "execution_trace": [
                make_trace("load_claim", started, "error")
            ]
        }

    return {
        "claim": result["claim"],
        "status": "claim_loaded",
        "execution_trace": [
            make_trace("load_claim", started, "success")
        ]
    }


# --------------------------------
# Node 2: Check Policy
# --------------------------------

def check_policy(state: ClaimAssessmentState):

    started = time.perf_counter()

    claim = state["claim"]

    result = lookup_policy_coverage(
        policy_number=claim["policy_number"],
        incident_date=claim["incident_date"],
        damage_type=claim["damage_type"]
    )

    if not result["ok"]:

        return {
            "status": "error",
            "errors": [result["error_code"]],
            "execution_trace": [
                make_trace("check_policy", started, "error")
            ]
        }

    return {
        "policy_result": result,
        "status": "policy_checked",
        "execution_trace": [
            make_trace("check_policy", started, "success")
        ]
    }


# --------------------------------
# Node 3: Retrieve Evidence
# --------------------------------

def retrieve_evidence(state: ClaimAssessmentState):

    started = time.perf_counter()

    claim = state["claim"]

    query = (
        f"Motor insurance coverage and claims procedure "
        f"for {claim['damage_type']} damage"
    )

    try:

        results = dense_search(
            query=query,
            top_k=8,
            source_types=["policy", "sop"],
            role=state["role"]
        )

    except Exception:

        return {
            "retrieved_evidence": [],
            "errors": ["EVIDENCE_RETRIEVAL_ERROR"],
            "status": "evidence_unavailable",
            "execution_trace": [
                make_trace(
                    "retrieve_evidence",
                    started,
                    "error"
                )
            ]
        }

    return {
        "retrieved_evidence": results,
        "status": "evidence_retrieved",
        "execution_trace": [
            make_trace(
                "retrieve_evidence",
                started,
                "success"
            )
        ]
    }


# --------------------------------
# Node 4: Calculate Estimate
# --------------------------------

def calculate_estimate(state: ClaimAssessmentState):

    started = time.perf_counter()

    claim = state["claim"]

    severity = claim.get("severity")

    if not severity:

        return {
            "estimate": None,
            "errors": ["MISSING_SEVERITY"],
            "status": "estimate_unavailable",
            "execution_trace": [
                make_trace(
                    "calculate_estimate",
                    started,
                    "error"
                )
            ]
        }

    result = calculate_repair_estimate(
        damage_type=claim["damage_type"],
        vehicle_type=claim["vehicle_type"],
        severity=severity
    )

    if not result["ok"]:

        return {
            "estimate": None,
            "errors": [result["error_code"]],
            "status": "estimate_unavailable",
            "execution_trace": [
                make_trace(
                    "calculate_estimate",
                    started,
                    "error"
                )
            ]
        }

    return {
        "estimate": result,
        "status": "estimate_calculated",
        "execution_trace": [
            make_trace(
                "calculate_estimate",
                started,
                "success"
            )
        ]
    }


# --------------------------------
# Node 5: Prepare Assessment
# --------------------------------

def prepare_assessment(state: ClaimAssessmentState):

    started = time.perf_counter()

    claim = state["claim"]

    policy = state.get("policy_result") or {}

    evidence = state.get("retrieved_evidence") or []

    estimate = state.get("estimate")

    missing = list(
        claim.get("evidence_missing") or []
    )

    if not evidence:
        missing.append("supporting_policy_or_sop_evidence")

    if estimate is None:
        missing.append("indicative_repair_estimate")

    missing = list(dict.fromkeys(missing))

    citations = []

    for doc in evidence:

        metadata = doc["metadata"]

        citations.append({
            "chunk_id": doc["chunk_id"],
            "document_id": metadata.get("document_id"),
            "source_type": metadata.get("source_type"),
            "page": metadata.get("page"),
            "section": metadata.get("section")
        })

    report = {
        "claim_id": state["claim_id"],

        "summary": (
            f"Preliminary assessment for "
            f"{state['claim_id']} involving "
            f"{claim['damage_type']} damage."
        ),

        "policy_result": policy.get("coverage_result"),

        "policy_active_on_date": policy.get(
            "policy_active_on_date"
        ),

        "citations": citations,

        "missing_evidence": missing,

        "estimate": estimate,
        "claim_status": claim.get("claim_status"),

        "uncertainty": (
            "Assessment is preliminary. "
            "Coverage and repair amounts require "
            "human review."
        ),

        "preliminary": True
    }

    return {
        "preliminary_report": report,
        "missing_information": missing,
        "status": "assessment_prepared",
        "execution_trace": [
            make_trace(
                "prepare_assessment",
                started,
                "success"
            )
        ]
    }


# --------------------------------
# Node 6: Route Assessment
# --------------------------------

def route_assessment(state: ClaimAssessmentState):

    started = time.perf_counter()

    policy = state.get("policy_result") or {}

    missing = state.get("missing_information") or []

    errors = state.get("errors") or []

    if errors:
        status = "needs_review"

    elif not policy.get("policy_active_on_date", False):
        status = "needs_review"

    elif missing:
        status = "needs_information"

    elif policy.get("coverage_result") != "covered":
        status = "needs_review"

    else:
        status = "ready_for_human_review"

    return {
        "status": status,
        "execution_trace": [
            make_trace(
                "route_assessment",
                started,
                "success"
            )
        ]
    }


# --------------------------------
# Conditional routing
# --------------------------------

def route_after_claim(state):

    if state["status"] == "error":
        return "end"

    return "continue"


def route_after_policy(state):

    if state["status"] == "error":
        return "end"

    return "continue"


# --------------------------------
# Build LangGraph
# --------------------------------

builder = StateGraph(ClaimAssessmentState)

builder.add_node("load_claim", load_claim)
builder.add_node("check_policy", check_policy)
builder.add_node("retrieve_evidence", retrieve_evidence)
builder.add_node("calculate_estimate", calculate_estimate)
builder.add_node("prepare_assessment", prepare_assessment)
builder.add_node("route_assessment", route_assessment)

builder.add_edge(START, "load_claim")

builder.add_conditional_edges(
    "load_claim",
    route_after_claim,
    {
        "continue": "check_policy",
        "end": END
    }
)

builder.add_conditional_edges(
    "check_policy",
    route_after_policy,
    {
        "continue": "retrieve_evidence",
        "end": END
    }
)

builder.add_edge(
    "retrieve_evidence",
    "calculate_estimate"
)

builder.add_edge(
    "calculate_estimate",
    "prepare_assessment"
)

builder.add_edge(
    "prepare_assessment",
    "route_assessment"
)

builder.add_edge(
    "route_assessment",
    END
)


# --------------------------------
# Checkpointing
# --------------------------------

ROOT = Path(__file__).resolve().parents[3]

CHECKPOINT_FILE = (
    ROOT / "data" / "processed" / "claim_checkpoints.sqlite"
)

CHECKPOINT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

connection = sqlite3.connect(
    str(CHECKPOINT_FILE),
    check_same_thread=False
)

checkpointer = SqliteSaver(connection)

claim_assessment_graph = builder.compile(
    checkpointer=checkpointer
)