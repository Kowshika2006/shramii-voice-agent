"""Shared state that flows through the LangGraph.

Think of State as one notebook page passed from agent to agent.
Each agent reads it, writes its part, and passes it on.
"""
from typing import TypedDict, Optional


class State(TypedDict, total=False):
    # Input (one simulated call)
    visit_id: str
    customer_name: str
    key_press: Optional[str]        # "1" confirm, "2" cancel, "3" reschedule, other, None=no answer
    retry_key: Optional[str]        # second attempt after an invalid key
    transcript: str                 # what the customer said (Hindi or English, free text)
    followup_text: str              # answer to our clarifying question, if any
    question: str                   # a question the customer asks us (answered via RAG)

    # Calling agent output
    response_status: str            # confirmed / cancelled / reschedule / invalid_key / no_answer / do_not_call
    retry_scheduled: bool
    do_not_call: bool

    # Detail agent output (structured JSON)
    details: dict                   # appliance, problem, landmark, preferred_slot, confidence...
    contradiction: bool
    urgent: bool
    clarification_needed: bool

    # RAG output
    rag_answer: Optional[str]
    rag_found: bool

    # Decision agent output
    decision: str
    reason: str                     # one-line reason for the decision
    human_handoff: bool
    offered_slots: list
    schedule: list                  # tomorrow's technician schedule
    waiting_list_after: list

    # Every step appends one line here (saved to MongoDB decision_logs)
    log: list
