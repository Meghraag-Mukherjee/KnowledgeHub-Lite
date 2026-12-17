from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field, model_validator

ROOT = Path(__file__).resolve().parents[3]
DB_FILE = ROOT / "data" / "processed" / "reviews.sqlite"


class ReviewDecisionInput(BaseModel):
    decision: Literal["approve", "override", "request_more_information"]
    reviewer_id: str = Field(min_length=1)
    reason: str = ""
    new_recommendation: str | None = None

    @model_validator(mode="after")
    def validate_decision(self):
        if self.decision == "override":
            if not self.reason.strip():
                raise ValueError("Override requires a reason")
            if not self.new_recommendation or not self.new_recommendation.strip():
                raise ValueError("Override requires a new recommendation")

        if self.decision == "request_more_information":
            if not self.reason.strip():
                raise ValueError("Missing information must be described")

        return self


def get_connection() -> sqlite3.Connection:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_reviews() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                review_id TEXT PRIMARY KEY,
                claim_id TEXT NOT NULL,
                thread_id TEXT NOT NULL,
                original_recommendation TEXT NOT NULL,
                current_status TEXT NOT NULL,
                rationale TEXT NOT NULL,
                evidence_references TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        columns = [
            row[1] for row in conn.execute("PRAGMA table_info(reviews)").fetchall()
        ]
        if "idempotency_key" not in columns:
            conn.execute("ALTER TABLE reviews ADD COLUMN idempotency_key TEXT")
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_reviews_idempotency_key
            ON reviews(idempotency_key)
            """
        )



def initialize_decisions() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_decisions (
                decision_id TEXT PRIMARY KEY,
                review_id TEXT NOT NULL,
                reviewer_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL,
                new_recommendation TEXT,
                old_status TEXT NOT NULL,
                new_status TEXT NOT NULL,
                decided_at TEXT NOT NULL
            )
        """)


def create_review_request(
    claim_id: str,
    recommendation: str,
    rationale: str,
    evidence_references: list | dict,
    thread_id: str,
    idempotency_key=None
) -> dict:
    initialize_reviews()

    if idempotency_key is not None:
        if not isinstance(idempotency_key, str):
            return {
                "ok": False,
                "error_code": "INVALID_IDEMPOTENCY_KEY"
            }

        idempotency_key = idempotency_key.strip()

        if not idempotency_key:
            return {
                "ok": False,
                "error_code": "INVALID_IDEMPOTENCY_KEY"
            }

    review_id = f"REV-{uuid4().hex[:12]}"

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        if idempotency_key:

            existing = conn.execute(
                """
                SELECT review_id, claim_id
                FROM reviews
                WHERE idempotency_key = ?
                """,
                (idempotency_key,)
            ).fetchone()

            if existing:

                if existing["claim_id"] != claim_id:
                    return {
                        "ok": False,
                        "error_code": "IDEMPOTENCY_KEY_CONFLICT"
                    }

                return get_review_request(
                    existing["review_id"]
                )["review"]

        conn.execute(
            """
            INSERT INTO reviews (
                review_id,
                claim_id,
                thread_id,
                original_recommendation,
                current_status,
                rationale,
                evidence_references,
                created_at,
                idempotency_key
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                review_id,
                claim_id,
                thread_id,
                recommendation,
                "pending_review",
                rationale,
                json.dumps(evidence_references),
                timestamp,
                idempotency_key
            )
        )

    return {
        "review_id": review_id,
        "claim_id": claim_id,
        "thread_id": thread_id,
        "original_recommendation": recommendation,
        "current_status": "pending_review",
        "rationale": rationale,
        "evidence_references": evidence_references,
        "created_at": timestamp,
        "idempotency_key": idempotency_key
    }

def get_review_request(review_id: str) -> dict:
    initialize_reviews()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM reviews
            WHERE review_id = ?
            """,
            (review_id,),
        ).fetchone()

    if row is None:
        return {"ok": False, "error_code": "REVIEW_NOT_FOUND"}

    result = dict(row)
    result["evidence_references"] = json.loads(result["evidence_references"])
    return {"ok": True, "review": result}


def record_review_decision(
    review_id: str,
    decision: str,
    reviewer_id: str,
    reason: str = "",
    new_recommendation: str | None = None,
) -> dict:
    try:
        data = ReviewDecisionInput(
            decision=decision,
            reviewer_id=reviewer_id,
            reason=reason,
            new_recommendation=new_recommendation,
        )
    except Exception as e:
        return {
            "ok": False,
            "error_code": "INVALID_REVIEW_DECISION",
            "message": str(e),
        }

    initialize_reviews()
    initialize_decisions()

    review_result = get_review_request(review_id)
    if not review_result["ok"]:
        return review_result

    review = review_result["review"]
    if review["current_status"] != "pending_review":
        return {"ok": False, "error_code": "REVIEW_ALREADY_DECIDED"}

    status_mapping = {
        "approve": "approved_for_progression",
        "override": "recommendation_overridden",
        "request_more_information": "needs_information",
    }

    new_status = status_mapping[data.decision]
    decision_id = f"DEC-{uuid4().hex[:12]}"
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO review_decisions (
                decision_id,
                review_id,
                reviewer_id,
                decision,
                reason,
                new_recommendation,
                old_status,
                new_status,
                decided_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                decision_id,
                review_id,
                data.reviewer_id,
                data.decision,
                data.reason,
                data.new_recommendation,
                review["current_status"],
                new_status,
                timestamp,
            ),
        )

        conn.execute(
            """
            UPDATE reviews
            SET current_status = ?
            WHERE review_id = ?
            """,
            (new_status, review_id),
        )

    return {
        "ok": True,
        "decision_id": decision_id,
        "review_id": review_id,
        "reviewer_id": data.reviewer_id,
        "decision": data.decision,
        "reason": data.reason,
        "original_recommendation": review["original_recommendation"],
        "new_recommendation": data.new_recommendation,
        "old_status": review["current_status"],
        "new_status": new_status,
        "decided_at": timestamp,
    }
