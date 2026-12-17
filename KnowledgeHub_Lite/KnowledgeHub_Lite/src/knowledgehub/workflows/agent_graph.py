import os
from typing import Annotated, TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    SystemMessage
)

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from knowledgehub.tools.registry import TOOLS


# 1. Define state
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# 2. Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0,
    google_api_key=os.environ["GOOGLE_API_KEY"]
)

model = llm.bind_tools(TOOLS)


# 3. Agent node
def agent_node(state: AgentState):

    response = model.invoke(state["messages"])

    return {
        "messages": [response]
    }


# 4. Tool execution node
tool_node = ToolNode(TOOLS)


# 5. Build graph
builder = StateGraph(AgentState)

builder.add_node("agent", agent_node)
builder.add_node("tools", tool_node)

builder.add_edge(START, "agent")

builder.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "tools",
        "__end__": END
    }
)

builder.add_edge("tools", "agent")


# 6. Compile graph
agent_graph = builder.compile()