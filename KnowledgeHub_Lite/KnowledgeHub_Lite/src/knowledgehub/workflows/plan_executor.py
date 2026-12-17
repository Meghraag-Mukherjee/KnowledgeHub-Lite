import time

from knowledgehub.workflows.planner import ClaimPlan

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.estimates import calculate_repair_estimate


def execute_claim_plan(
    plan: ClaimPlan,
    max_steps: int = 3
):

    if max_steps < 1:
        raise ValueError("max_steps must be positive")

    results = {}
    trace = []
    errors = []

    claim = None

    for index, step in enumerate(plan.steps):

        if index >= max_steps:
            errors.append("MAX_STEPS_REACHED")
            break

        started = time.perf_counter()

        action = step.action

        if action == "get_claim_details":

            result = get_claim_details(
                plan.claim_id
            )

            if result.get("ok"):
                claim = result["claim"]

        elif action == "lookup_policy_coverage":

            if claim is None:
                result = {
                    "ok": False,
                    "error_code": "CLAIM_REQUIRED"
                }

            else:
                result = lookup_policy_coverage(
                    claim["policy_number"],
                    claim["incident_date"],
                    claim["damage_type"]
                )

        elif action == "calculate_repair_estimate":

            if claim is None:
                result = {
                    "ok": False,
                    "error_code": "CLAIM_REQUIRED"
                }

            else:
                result = calculate_repair_estimate(
                    claim["damage_type"],
                    claim["vehicle_type"],
                    claim["severity"]
                )

        else:
            result = {
                "ok": False,
                "error_code": "ACTION_NOT_ALLOWED"
            }

        duration_ms = round(
            (time.perf_counter() - started) * 1000,
            2
        )

        results[action] = result

        trace.append({
            "step": index + 1,
            "action": action,
            "status": (
                "success" if result.get("ok")
                else "error"
            ),
            "duration_ms": duration_ms,
            "error_code": result.get("error_code")
        })

        if not result.get("ok"):
            errors.append(
                result.get("error_code", "UNKNOWN_ERROR")
            )
            break

    return {
        "claim_id": plan.claim_id,
        "results": results,
        "trace": trace,
        "errors": errors,
        "completed": (
            not errors
            and len(trace) == len(plan.steps)
        ),
        "preliminary": True
    }