import re
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from knowledgehub.rag.chain import ask_knowledgehub
from knowledgehub.agents.tool_agent import run_tool_agent

from knowledgehub.workflows.multiagent_graph import (
    run_multiagent_assessment,
    resume_human_review,
    multiagent_graph
)

from knowledgehub.api.claim_status_store import (
    init_db,
    get_claim,
    reserve_claim,
    save_assessment,
    remove_failed_assessment,
    get_by_thread,
    reserve_review,
    release_review,
    save_review
)


# ============================================================
# 1. APPLICATION
# ============================================================

app = FastAPI(
    title="KnowledgeHub Lite API",
    version="1.1",
    description="Synthetic motor claims assistant with RAG, tools and human review."
)

init_db()


# ============================================================
# 2. REQUEST MODELS
# ============================================================

class KnowledgeQuery(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    source_types: list[
        Literal["policy", "sop", "historical_claim"]
    ] | None = None

    top_k: int = Field(default=5, ge=1, le=8)

    retrieval_mode: Literal["dense", "hybrid"] = "hybrid"

    session_id: str | None = None


class ToolQuery(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ReviewDecision(BaseModel):
    thread_id: str
    decision: Literal[
        "approve_for_processing",
        "request_information",
        "escalate"
    ]
    reviewer_id: str = Field(min_length=1)
    notes: str = ""


# ============================================================
# 3. HELPERS
# ============================================================

def validate_claim_id(claim_id: str):
    if not re.fullmatch(r"CLM-[0-9]+", claim_id):
        raise HTTPException(
            status_code=422,
            detail="Invalid claim ID"
        )


def format_claim_result(record, existing=True):
    return {
        "claim_id": record["claim_id"],
        "thread_id": record["thread_id"],
        "status": record["status"],
        "assessment": record["assessment"],
        "reviewer_decision": record["reviewer_decision"],
        "existing": existing,
        "preliminary": True,
        "human_review_required": (
            record["status"] == "awaiting_human_review"
        )
    }


# ============================================================
# 4. HEALTH
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "KnowledgeHub Lite"
    }


# ============================================================
# 5. RAG
# ============================================================

@app.post("/ask")
def ask(request: KnowledgeQuery):
    return ask_knowledgehub(
        question=request.question,
        source_types=request.source_types,
        top_k=request.top_k,
        retrieval_mode=request.retrieval_mode,
        session_id=request.session_id,
        role="claims_officer"
    )


# ============================================================
# 6. GEMINI FUNCTION CALLING
# ============================================================

@app.post("/tools/ask")
def tools_ask(request: ToolQuery):
    return run_tool_agent(request.question)


# ============================================================
# 7. CLAIM STATUS LOOKUP
# ============================================================

@app.get("/claims/{claim_id}/status")
def claim_status(claim_id: str):
    validate_claim_id(claim_id)

    record = get_claim(claim_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="No tracked assessment found for this claim"
        )

    return format_claim_result(record)


# ============================================================
# 8. MULTI-AGENT ASSESSMENT
# ============================================================

@app.post("/claims/{claim_id}/assess")
def assess_claim(claim_id: str):
    validate_claim_id(claim_id)

    # Check whether the claim is already tracked.
    existing = get_claim(claim_id)

    if existing:
        return format_claim_result(existing)

    # Atomically reserve this claim to prevent duplicates.
    if not reserve_claim(claim_id):
        existing = get_claim(claim_id)

        if existing:
            return format_claim_result(existing)

        raise HTTPException(
            status_code=409,
            detail="Assessment already being created"
        )

    try:
        result = run_multiagent_assessment(
            claim_id=claim_id,
            role="claims_officer"
        )

        state = result["state"]

        if state.get("errors"):
            errors = state["errors"]

            raise HTTPException(
                status_code=(
                    404
                    if "CLAIM_NOT_FOUND" in errors
                    else 503
                ),
                detail={
                    "error_code": "ASSESSMENT_FAILED",
                    "errors": errors
                }
            )

        assessment = state.get("coordinated_assessment")

        save_assessment(
            claim_id=claim_id,
            thread_id=result["thread_id"],
            assessment=assessment
        )

        return {
            "thread_id": result["thread_id"],
            "claim_id": claim_id,
            "status": "awaiting_human_review",
            "assessment": assessment,
            "reviewer_decision": None,
            "existing": False,
            "preliminary": True,
            "human_review_required": True
        }

    except Exception:
        remove_failed_assessment(claim_id)
        raise


# ============================================================
# 9. HUMAN REVIEW
# ============================================================

@app.post("/claims/review")
def review_claim(request: ReviewDecision):

    record = get_by_thread(request.thread_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Assessment thread not found in claim status database"
        )

    if not reserve_review(request.thread_id):
        raise HTTPException(
            status_code=409,
            detail="Workflow is not awaiting human review"
        )

    try:
        config = {
            "configurable": {
                "thread_id": request.thread_id
            }
        }

        snapshot = multiagent_graph.get_state(config)

        if "human_review" not in snapshot.next:
            raise HTTPException(
                status_code=409,
                detail="Workflow is not awaiting human review"
            )

        result = resume_human_review(
            thread_id=request.thread_id,
            decision=request.decision,
            reviewer_id=request.reviewer_id,
            notes=request.notes
        )

    except Exception:
        release_review(request.thread_id)
        raise

    reviewer_decision = result["reviewer_decision"]

    save_review(
        thread_id=request.thread_id,
        decision=reviewer_decision["decision"],
        reviewer_id=reviewer_decision["reviewer_id"],
        notes=reviewer_decision.get("notes", "")
    )

    return {
        "thread_id": request.thread_id,
        "status": "review_completed",
        "reviewer_decision": reviewer_decision,
        "preliminary": True
    }