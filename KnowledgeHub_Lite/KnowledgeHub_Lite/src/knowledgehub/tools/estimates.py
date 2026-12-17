import json
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP

from pydantic import ValidationError

from knowledgehub.tools.schemas import EstimateInput


ROOT = Path(__file__).resolve().parents[3]
RATE_CARD_FILE = ROOT / "data/synthetic_db/rate_card.json"


def calculate_repair_estimate(
    damage_type: str,
    vehicle_type: str,
    severity: str
) -> dict:

    try:
        data = EstimateInput(
            damage_type=damage_type,
            vehicle_type=vehicle_type,
            severity=severity
        )

    except ValidationError:
        return {
            "ok": False,
            "error_code": "INVALID_INPUT"
        }

    with open(RATE_CARD_FILE, encoding="utf-8") as f:
        rate_card = json.load(f)

    damage = rate_card["damage_types"].get(data.damage_type)

    if damage is None:
        return {
            "ok": False,
            "error_code": "RATE_NOT_FOUND"
        }

    D = lambda value: Decimal(str(value))

    multiplier = D(
        rate_card["severity_multiplier"][data.severity]
    )

    labour_rate = D(
        rate_card["labour_rate_per_hour"][data.vehicle_type]
    )

    labour_hours = D(damage["labour_hours"])

    line_items = []

    parts_total = Decimal("0")

    for name, price in damage["parts"].items():

        amount = D(price) * multiplier

        parts_total += amount

        line_items.append({
            "item": name,
            "amount": float(amount)
        })

    labour = labour_hours * labour_rate * multiplier

    subtotal = parts_total + labour

    tax = subtotal * D(rate_card["tax_rate"])

    total = subtotal + tax

    money = lambda value: float(
        value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )

    return {
        "ok": True,
        "damage_type": data.damage_type,
        "vehicle_type": data.vehicle_type,
        "severity": data.severity,
        "rate_card_id": rate_card["rate_card_id"],
        "line_items": line_items,
        "parts": money(parts_total),
        "labour": money(labour),
        "tax": money(tax),
        "total": money(total),
        "currency": rate_card["currency"],
        "assumptions": [
            "Synthetic rate-card calculation",
            "Severity multiplier applied to parts and labour",
            "Indicative estimate only",
            "Human review required"
        ]
    }