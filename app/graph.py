"""LangGraph wiring: nodes = agents, edges = who runs next.

    START -> calling -> detail -> decision -> END
                  |         |
                  |         +----> human -> END   (urgent / unknown / vague)
                  +--------------> human / decision (invalid, no answer...)
"""
import os

# LangSmith tracing: set these env vars to turn tracing ON.
#   LANGCHAIN_TRACING_V2=true
#   LANGCHAIN_API_KEY=<your key>        (never commit the key)
#   LANGCHAIN_PROJECT=shramii-voice-agent
# With no key set, the app runs normally with tracing off.
if os.getenv("LANGCHAIN_API_KEY"):
    os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
    os.environ.setdefault("LANGCHAIN_PROJECT", "shramii-voice-agent")

from langgraph.graph import StateGraph, START, END

from .state import State
from .agents import calling_agent, detail_agent, decision_agent, human_handoff


def after_calling(state):
    status = state.get("response_status")
    if status == "invalid_key":
        return "human"
    if status in ("no_answer", "cancelled", "do_not_call"):
        return "decision"
    return "detail"  # confirmed / reschedule need details


def after_detail(state):
    if state.get("urgent"):
        return "human"
    if state.get("question") and not state.get("rag_found", True):
        return "human"
    if state.get("clarification_needed"):
        return "human"
    return "decision"


def build_graph():
    g = StateGraph(State)
    g.add_node("calling", calling_agent)
    g.add_node("detail", detail_agent)
    g.add_node("decision", decision_agent)
    g.add_node("human", human_handoff)
    g.add_edge(START, "calling")
    g.add_conditional_edges("calling", after_calling,
                            {"detail": "detail", "decision": "decision", "human": "human"})
    g.add_conditional_edges("detail", after_detail,
                            {"decision": "decision", "human": "human"})
    g.add_edge("decision", END)
    g.add_edge("human", END)
    return g.compile()


def run_call(scenario: dict) -> dict:
    """Run one simulated call through the whole graph."""
    state = {"transcript": "", "log": [], **scenario}
    return build_graph().invoke(state)
