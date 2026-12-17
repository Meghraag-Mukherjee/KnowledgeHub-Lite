from datetime import date


ROLE_ACCESS = {
    "claims_officer": ["shared", "claims_officer"],
    "claims_reviewer": [
        "shared",
        "claims_officer",
        "claims_reviewer"
    ]
}

SOURCE_TYPES = {
    "policy",
    "sop",
    "historical_claim"
}


def build_filters(
    role="claims_officer",
    source_types=None,
    effective_date=None
):

    if role not in ROLE_ACCESS:
        raise ValueError("Invalid role")

    conditions = [
        {
            "access_level": {
                "$in": ROLE_ACCESS[role]
            }
        }
    ]

    if source_types:
        if not set(source_types).issubset(SOURCE_TYPES):
            raise ValueError("Invalid source type")

        conditions.append({
            "source_type": {
                "$in": source_types
            }
        })

    if effective_date:
        date.fromisoformat(effective_date)

        

    if len(conditions) == 1:
     return conditions[0]

    return {"$and": conditions}


def can_access(metadata, role="claims_officer"):

    if role not in ROLE_ACCESS:
        return False

    return metadata.get("access_level") in ROLE_ACCESS[role]