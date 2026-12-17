import os
import json
import time

from pydantic import ValidationError

from langchain_google_genai import ChatGoogleGenerativeAI

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from knowledgehub.tools.registry import TOOLS, TOOL_MAP
from knowledgehub.observability.tool_logs import save_tool_log


def run_tool_agent(
    question: str,
    max_steps: int = 5,
    max_tool_calls: int = 10
):

    if not question.strip():
        raise ValueError("Question cannot be empty")

    if max_steps < 1 or max_tool_calls < 1:
        raise ValueError("Limits must be positive")

    # Initialize Gemini
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0,
        google_api_key=os.environ["GOOGLE_API_KEY"]
    )

    model = llm.bind_tools(TOOLS)

    # Conversation messages
    messages = [
        SystemMessage(content="""
You are KnowledgeHub, a synthetic Motor Claims Assistant.

Rules:
1. Call get_claim_details before discussing a specific claim.
2. Call lookup_policy_coverage for coverage questions.
3. Call calculate_repair_estimate for repair-cost questions.
4. Call search_knowledge for policy and SOP questions,
   if that tool is registered.
5. Never invent claim facts or tool results.
6. Historical claims are contextual examples, not policy rules.
7. Never approve, reject or settle claims.
8. Label all assessments preliminary.
9. Report missing evidence and tool errors accurately.
10. Use returned claim facts as inputs to subsequent tools.
11. Do not repeat unnecessary tool calls.
"""),
        HumanMessage(content=question)
    ]

    tool_logs = []
    tool_call_count = 0

    # Cache results of identical tool calls
    executed_calls = {}

    for step in range(max_steps):

        response = model.invoke(messages)

        messages.append(response)

        # Gemini has finished requesting tools
        if not response.tool_calls:

            return {
                "answer": response.content,
                "tool_logs": tool_logs,
                "steps": step + 1,
                "tool_calls": tool_call_count,
                "preliminary": True
            }

        # Enforce maximum number of tool calls
        if (
            tool_call_count + len(response.tool_calls)
            > max_tool_calls
        ):

            return {
                "answer": (
                    "Maximum tool-call limit reached. "
                    "Human review required."
                ),
                "tool_logs": tool_logs,
                "steps": step + 1,
                "tool_calls": tool_call_count,
                "preliminary": True
            }

        for call in response.tool_calls:

            name = call["name"]
            arguments = call.get("args", {})

            started = time.perf_counter()

            # Create a unique key for identical calls
            call_key = json.dumps(
                {
                    "tool": name,
                    "arguments": arguments
                },
                sort_keys=True,
                default=str
            )

            # Reuse previous result if identical call was executed
            if call_key in executed_calls:

                result = executed_calls[call_key]

                cached = True

            else:

                cached = False

                tool = TOOL_MAP.get(name)

                if tool is None:

                    result = {
                        "ok": False,
                        "error_code": "UNKNOWN_TOOL"
                    }

                else:

                    try:
                        # StructuredTool validates arguments
                        result = tool.invoke(arguments)

                    except ValidationError:

                        result = {
                            "ok": False,
                            "error_code": "INVALID_INPUT"
                        }

                    except Exception:

                        result = {
                            "ok": False,
                            "error_code": "TOOL_EXECUTION_ERROR"
                        }

                # Cache the result
                executed_calls[call_key] = result

            duration_ms = round(
                (time.perf_counter() - started) * 1000,
                2
            )

            tool_call_count += 1

            # Create execution log
            log = {
                "tool": name,
                "arguments": (
                    arguments
                    if isinstance(arguments, dict)
                    else {}
                ),
                "status": (
                    "success"
                    if result.get("ok")
                    else "error"
                ),
                "duration_ms": duration_ms,
                "error_code": result.get("error_code"),
                "cached": cached
            }

            # Persist log and retain it in the response
            save_tool_log(log)

            tool_logs.append(log)

            # Return tool result to Gemini
            messages.append(
                ToolMessage(
                    content=json.dumps(result, default=str),
                    tool_call_id=call["id"]
                )
            )

    return {
        "answer": (
            "Maximum model-step limit reached. "
            "Human review required."
        ),
        "tool_logs": tool_logs,
        "steps": max_steps,
        "tool_calls": tool_call_count,
        "preliminary": True
    }