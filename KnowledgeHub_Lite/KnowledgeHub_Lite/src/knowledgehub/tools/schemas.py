from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class ClaimInput(BaseModel):
    claim_id: str = Field(pattern=r"^CLM-[0-9]+$")


class CoverageInput(BaseModel):
    policy_number: str = Field(pattern=r"^POLICY-[0-9]+$")
    incident_date: date
    damage_type: str = Field(min_length=1)


class EstimateInput(BaseModel):
    damage_type: str = Field(min_length=1)
    vehicle_type: Literal["hatchback", "sedan", "SUV"]
    severity: Literal["minor", "moderate", "major"]