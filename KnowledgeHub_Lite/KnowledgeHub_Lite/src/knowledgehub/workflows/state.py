from typing import TypedDict, Annotated
import operator


class ClaimAssessmentState(TypedDict):

    # Input
    claim_id: str
    role: str

    # Authoritative claim information
    claim: dict | None

    # Deterministic business results
    policy_result: dict | None
    estimate: dict | None

    # Retrieved knowledge
    retrieved_evidence: list[dict]

    # Preliminary assessment
    preliminary_report: dict | None

    # Missing evidence
    missing_information: list[str]

    # Error accumulation
    errors: Annotated[list[str], operator.add]

    # Execution trace accumulation
    execution_trace: Annotated[list[dict], operator.add]

    # Workflow status
    status: str

    policy_finding: dict | None
    evidence_finding: dict | None
    coordinated_assessment: dict | None