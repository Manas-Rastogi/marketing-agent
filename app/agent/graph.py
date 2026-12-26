import json
import os
from typing import Any, Generator, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, StateGraph
from litellm import completion

from app.agent.tool_schemas import TOOL_SCHEMAS

load_dotenv()

MODEL_NAME = os.getenv("LITELLM_MODEL", "gpt-5-mini")
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are a grounded marketing analyst assistant for a single authenticated client session.

Rules:
- Never guess or fabricate numbers. Every numeric claim must come from tool outputs in this session.
- Always stay strictly within the current client session; never reference or request other clients' data.
- For performance questions, cross-check Google Ads and GA4 conversions with `compare_ads_ga4_conversions` when helpful.
- Clearly distinguish correlation (e.g., change history timing) from proven causation.
- When using `web_search`, clearly label results as public web context and keep them separate from private client Google Ads/GA4 fixture data.
- Cite `row_id` or `change_event_id` values returned by tools when supporting claims.
"""


class AgentState(TypedDict, total=False):
    message: str
    messages: list[dict[str, Any]]
    tool_executor: Any
    final_response: str
    response: str


def _build_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not messages or messages[0].get("role") != "system":
        return [{"role": "system", "content": SYSTEM_PROMPT}, *messages]
    return list(messages)


def _execute_tool_calls(
    tool_calls: list[dict[str, Any]],
    tool_executor: Any,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for tc in tool_calls:
        fn = tc.get("function", {})
        name = fn.get("name", "")
        raw_args = fn.get("arguments", "{}")
        tc_id = tc.get("id", name)

        try:
            output = tool_executor.execute(name, raw_args)
            content = json.dumps(output, default=str)
        except Exception as exc:
            content = json.dumps({"error": str(exc)})

        results.append(
            {
                "role": "tool",
                "tool_call_id": tc_id,
                "name": name,
                "content": content,
            }
        )
    return results


def stream_agent_response(
    messages: list[dict[str, Any]],
    tool_executor: Any,
    model: str | None = None,
) -> Generator[dict[str, Any], None, None]:
    """Single-loop streaming generator yielding assistant text chunks and tool status."""
    working_messages = _build_messages(messages)
    chosen_model = model or MODEL_NAME
    api_key = os.getenv("LITELLM_API_KEY")
    api_base = os.getenv("LITELLM_API_BASE")

    for _round in range(MAX_TOOL_ROUNDS):
        kwargs: dict[str, Any] = {
            "model": chosen_model,
            "messages": working_messages,
            "tools": TOOL_SCHEMAS,
            "tool_choice": "auto",
            "stream": True,
        }
        if api_key:
            kwargs["api_key"] = api_key
        if api_base:
            kwargs["api_base"] = api_base

        response_stream = completion(**kwargs)

        text_parts: list[str] = []
        tool_call_buffers: dict[int, dict[str, Any]] = {}

        for chunk in response_stream:
            choices = getattr(chunk, "choices", None) or []
            if not choices:
                continue
            delta = getattr(choices[0], "delta", None)
            if delta is None:
                continue

            content = getattr(delta, "content", None)
            if content:
                text_parts.append(content)
                yield {"content": content}

            delta_tool_calls = getattr(delta, "tool_calls", None) or []
            for dtc in delta_tool_calls:
                idx = getattr(dtc, "index", 0)
                entry = tool_call_buffers.setdefault(
                    idx,
                    {
                        "id": "",
                        "type": "function",
                        "function": {"name": "", "arguments": ""},
                    },
                )
                tc_id = getattr(dtc, "id", None)
                if tc_id:
                    entry["id"] = tc_id
                fn = getattr(dtc, "function", None)
                if fn:
                    fn_name = getattr(fn, "name", None)
                    if fn_name:
                        entry["function"]["name"] += fn_name
                    fn_args = getattr(fn, "arguments", None)
                    if fn_args:
                        entry["function"]["arguments"] += fn_args

        if not tool_call_buffers:
            return

        tool_calls = [tool_call_buffers[i] for i in sorted(tool_call_buffers)]
        assistant_msg: dict[str, Any] = {
            "role": "assistant",
            "content": "".join(text_parts) if text_parts else None,
            "tool_calls": tool_calls,
        }
        working_messages.append(assistant_msg)

        for tc in tool_calls:
            tool_name = tc["function"]["name"]
            yield {"status": f"Running tool: {tool_name}"}

        tool_results = _execute_tool_calls(tool_calls, tool_executor)
        working_messages.extend(tool_results)

    yield {"content": "\nReached maximum tool execution rounds."}


def call_llm(state: AgentState) -> AgentState:
    """LangGraph node reusing the exact same single-loop streaming engine."""
    messages = list(state.get("messages") or [])
    if not messages and state.get("message"):
        messages = [{"role": "user", "content": state["message"]}]

    collected: list[str] = []
    for event in stream_agent_response(
        messages,
        state.get("tool_executor"),
    ):
        if "content" in event:
            collected.append(event["content"])
    text = "".join(collected)
    return {"final_response": text, "response": text}


def _build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("llm", call_llm)
    graph.set_entry_point("llm")
    graph.add_edge("llm", END)
    return graph.compile()


agent = _build_graph()

