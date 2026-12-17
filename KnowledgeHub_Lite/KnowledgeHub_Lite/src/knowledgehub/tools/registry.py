from langchain_core.tools import StructuredTool

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.estimates import calculate_repair_estimate

from knowledgehub.tools.schemas import (
    ClaimInput,
    CoverageInput,
    EstimateInput
)
from knowledgehub.rag.chain import ask_knowledgehub
def search_knowledge(question: str) -> dict:

    return ask_knowledgehub(
        question=question,
        retrieval_mode="dense",
        top_k=5
    )



TOOLS = [
    StructuredTool.from_function(
        func=get_claim_details,
        name="get_claim_details",
        description=(
            "Retrieve synthetic claim details. "
            "Call this before answering claim-specific questions."
        ),
        args_schema=ClaimInput
    ),

    StructuredTool.from_function(
        func=lookup_policy_coverage,
        name="lookup_policy_coverage",
        description=(
            "Apply deterministic Python coverage rules. "
            "Call when policy coverage is requested."
        ),
        args_schema=CoverageInput
    ),

    StructuredTool.from_function(
        func=calculate_repair_estimate,
        name="calculate_repair_estimate",
        description=(
            "Calculate an indicative repair estimate using "
            "the synthetic rate card."
        ),
        args_schema=EstimateInput
    ),
    StructuredTool.from_function(
    func=search_knowledge,
    name="search_knowledge",
    description=(
        "Search synthetic motor insurance policy documents "
        "and SOPs. Use for policy wording, evidence requirements "
        "and claims procedures. Return grounded answers with citations."
    )
)

]


TOOL_MAP = {
    tool.name: tool
    for tool in TOOLS
}