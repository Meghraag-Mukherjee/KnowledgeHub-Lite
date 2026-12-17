import json
from pathlib import Path
from datetime import date

from pydantic import ValidationError

from knowledgehub.tools.schemas import CoverageInput


ROOT = Path(__file__).resolve().parents[3]
POLICIES_FILE = ROOT / "data/synthetic_db/policies.json"


OWN_DAMAGE_TYPES = {
    "front_bumper",
    "rear_bumper",
    "windscreen",
    "rear_door",
    "side_mirror",
    "front_fender"
}


def lookup_policy_coverage(
    policy_number: str,
    incident_date: str,
    damage_type: str
) -> dict:

    try:
        data = CoverageInput(
            policy_number=policy_number,
            incident_date=incident_date,
            damage_type=damage_type
        )

    except ValidationError:
        return {
            "ok": False,
            "error_code": "INVALID_INPUT"
        }

    with open(POLICIES_FILE, encoding="utf-8") as f:
        policies = json.load(f)

    policy = next(
        (
            p for p in policies
            if p["policy_number"] == data.policy_number
        ),
        None
    )

    if policy is None:
        return {
            "ok": False,
            "error_code": "POLICY_NOT_FOUND"
        }

    start = date.fromisoformat(policy["effective_date"])
    end = date.fromisoformat(policy["expiry_date"])

    cancellation = policy.get("cancelled_effective_date")

    active = start <= data.incident_date <= end

    if cancellation:
        active = active and (
            data.incident_date < date.fromisoformat(cancellation)
        )

    if not active:
        result = "not_covered"
        rule_id = "RULE_INACTIVE_POLICY"
        explanation = "Policy was not active on the incident date."

    elif (
        policy["policy_type"] == "third_party_only"
        and damage_type in OWN_DAMAGE_TYPES
    ):
        result = "not_covered"
        rule_id = "RULE_THIRD_PARTY_OWN_DAMAGE"
        explanation = "Third-party-only insurance excludes own-vehicle damage."

    elif damage_type == "engine_failure":
        result = "needs_review"
        rule_id = "RULE_ENGINE_FAILURE_REVIEW"
        explanation = "The cause of engine failure requires investigation."

    elif damage_type in {"theft", "fire_damage"}:
        result = "needs_review"
        rule_id = "RULE_SPECIAL_EVIDENCE"
        explanation = "Additional evidence is required for this damage type."

    elif (
        policy["policy_type"] == "comprehensive"
        and damage_type in OWN_DAMAGE_TYPES
    ):
        result = "covered"
        rule_id = "RULE_COMPREHENSIVE_DAMAGE"
        explanation = "The reported damage type is potentially covered, subject to policy conditions and exclusions."

    else:
        result = "needs_review"
        rule_id = "RULE_UNKNOWN_DAMAGE"
        explanation = "Coverage cannot be determined automatically."

    return {
        "ok": True,
        "policy_number": policy_number,
        "policy_active_on_date": active,
        "coverage_result": result,
        "policy_period": {
            "start": policy["effective_date"],
            "end": policy["expiry_date"]
        },
        "applicable_clause_ids": [policy["document_id"]],
        "exclusions_checked": [
            "Policy period",
            "Cancellation",
            "Policy type",
            "Damage type"
        ],
        "rule_ids": [rule_id],
        "explanation": explanation,
        "preliminary": True
    }