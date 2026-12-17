import json
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DB_PATH = PROJECT_ROOT / "data" / "claim_status.sqlite"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        DB_PATH,
        timeout=30
    )
    conn.row_factory = sqlite3.Row

    return conn


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS claim_assessments (
                claim_id TEXT PRIMARY KEY,
                thread_id TEXT UNIQUE,
                status TEXT NOT NULL,
                assessment_json TEXT,
                decision TEXT,
                reviewer_id TEXT,
                notes TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def get_claim(claim_id):
    with connect() as conn:
        row = conn.execute(
            """
            SELECT * FROM claim_assessments
            WHERE claim_id = ?
            """,
            (claim_id,)
        ).fetchone()

    if row is None:
        return None

    result = dict(row)
    result["assessment"] = (
        json.loads(result["assessment_json"])
        if result["assessment_json"]
        else None
    )
    del result["assessment_json"]

    result["reviewer_decision"] = (
        {
            "decision": result["decision"],
            "reviewer_id": result["reviewer_id"],
            "notes": result["notes"]
        }
        if result["decision"]
        else None
    )

    return result


def reserve_claim(claim_id):
    try:
        with connect() as conn:
            conn.execute(
                """
                INSERT INTO claim_assessments (
                    claim_id, status
                )
                VALUES (?, 'processing')
                """,
                (claim_id,)
            )
        return True

    except sqlite3.IntegrityError:
        return False


def save_assessment(claim_id, thread_id, assessment):
    with connect() as conn:
        conn.execute(
            """
            UPDATE claim_assessments
            SET thread_id = ?,
                assessment_json = ?,
                status = 'awaiting_human_review',
                updated_at = CURRENT_TIMESTAMP
            WHERE claim_id = ?
              AND status = 'processing'
            """,
            (
                thread_id,
                json.dumps(assessment, default=str),
                claim_id
            )
        )


def remove_failed_assessment(claim_id):
    with connect() as conn:
        conn.execute(
            """
            DELETE FROM claim_assessments
            WHERE claim_id = ?
              AND status = 'processing'
            """,
            (claim_id,)
        )


def get_by_thread(thread_id):
    with connect() as conn:
        row = conn.execute(
            """
            SELECT claim_id, status
            FROM claim_assessments
            WHERE thread_id = ?
            """,
            (thread_id,)
        ).fetchone()

    return dict(row) if row else None


def reserve_review(thread_id):
    with connect() as conn:
        cursor = conn.execute(
            """
            UPDATE claim_assessments
            SET status = 'reviewing',
                updated_at = CURRENT_TIMESTAMP
            WHERE thread_id = ?
              AND status = 'awaiting_human_review'
            """,
            (thread_id,)
        )

        return cursor.rowcount == 1


def release_review(thread_id):
    with connect() as conn:
        conn.execute(
            """
            UPDATE claim_assessments
            SET status = 'awaiting_human_review',
                updated_at = CURRENT_TIMESTAMP
            WHERE thread_id = ?
              AND status = 'reviewing'
            """,
            (thread_id,)
        )


def save_review(thread_id, decision, reviewer_id, notes):
    with connect() as conn:
        conn.execute(
            """
            UPDATE claim_assessments
            SET status = 'review_completed',
                decision = ?,
                reviewer_id = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE thread_id = ?
              AND status = 'reviewing'
            """,
            (
                decision,
                reviewer_id,
                notes,
                thread_id
            )
        )