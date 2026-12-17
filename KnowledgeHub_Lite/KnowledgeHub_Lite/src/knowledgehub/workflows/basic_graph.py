from typing import TypedDict, Optional

from langgraph.graph import StateGraph, START, END

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage


# 1. Define graph state
class ClaimState(TypedDict):
    claim_id: str
    claim: Optional[dict]
    coverage: Optional[dict]
    status: str
    error: Optional[str]


# 2. Node 1: Fetch claim details
def fetch_claim(state: ClaimState):

    result = get_claim_details(state["claim_id"])

    if not result["ok"]:
        return {
            "status": "error",
            "error": result["error_code"]
        }

    return {
        "claim": result["claim"],
        "status": "claim_found"
    }


# 3. Conditional routing
def route_claim(state: ClaimState):

    if state["status"] == "error":
        return "end"

    return "coverage"


# 4. Node 2: Check policy coverage
def check_coverage(state: ClaimState):

    claim = state["claim"]

    result = lookup_policy_coverage(
        claim["policy_number"],
        claim["incident_date"],
        claim["damage_type"]
    )

    if not result["ok"]:
        return {
            "status": "error",
            "error": result["error_code"]
        }

    return {
        "coverage": result,
        "status": "coverage_checked"
    }


# 5. Node 3: Prepare preliminary summary
def prepare_summary(state: ClaimState):

    return {
        "status": "preliminary_assessment_ready"
    }


# 6. Build graph
builder = StateGraph(ClaimState)

builder.add_node("fetch_claim", fetch_claim)
builder.add_node("check_coverage", check_coverage)
builder.add_node("prepare_summary", prepare_summary)

builder.add_edge(START, "fetch_claim")

builder.add_conditional_edges(
    "fetch_claim",
    route_claim,
    {
        "coverage": "check_coverage",
        "end": END
    }
)

builder.add_conditional_edges(
    "check_coverage",
    lambda state: (
        "end" if state["status"] == "error"
        else "summary"
    ),
    {
        "end": END,
        "summary": "prepare_summary"
    }
)
builder.add_edge("prepare_summary", END)

claim_graph = builder.compile()