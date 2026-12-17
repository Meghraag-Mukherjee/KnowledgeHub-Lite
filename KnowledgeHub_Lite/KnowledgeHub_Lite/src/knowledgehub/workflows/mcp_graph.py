from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from knowledgehub.mcp.adapter import call_knowledgehub_tool


class MCPState(TypedDict):
    claim_id: str
    claim_result: dict | None


async def fetch_claim_mcp(state: MCPState):

    result = await call_knowledgehub_tool(
        "get_claim_details",
        {"claim_id": state["claim_id"]}
    )

    return {"claim_result": result}


builder = StateGraph(MCPState)

builder.add_node("fetch_claim_mcp", fetch_claim_mcp)

builder.add_edge(START, "fetch_claim_mcp")
builder.add_edge("fetch_claim_mcp", END)

mcp_graph = builder.compile()