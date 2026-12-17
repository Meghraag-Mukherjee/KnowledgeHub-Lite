import json
from pathlib import Path

from pydantic import ValidationError

from knowledgehub.tools.schemas import ClaimInput


ROOT = Path(__file__).resolve().parents[3]
CLAIMS_FILE = ROOT / "data/synthetic_db/claims.json"


def get_claim_details(claim_id: str) -> dict:

    try:
        data = ClaimInput(claim_id=claim_id)

    except ValidationError:
        return {
            "ok": False,
            "error_code": "INVALID_CLAIM_ID"
        }

    with open(CLAIMS_FILE, encoding="utf-8") as f:
        claims = json.load(f)

    for claim in claims:
        if claim["claim_id"] == data.claim_id:
            return {
                "ok": True,
                "claim": claim
            }

    return {
        "ok": False,
        "error_code": "CLAIM_NOT_FOUND"
    }