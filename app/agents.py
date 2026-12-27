"""The 3 agents + human handoff. Each agent is one function:
state in -> updated state out. The graph (graph.py) decides the order.
"""
import copy

from . import mock_data
from .db import Store, DoubleBookingError
from .extraction import extract_details
from .rag import retrieve

# One store for the demo run (seeded with mock data)
store = Store()
store.seed(mock_data.TECHNICIANS, mock_data.VISITS, mock_data.WAITING_LIST)


def _log(state, line):
    return {"log": state.get("log", []) + [line]}


# ---------------------------------------------------------------- calling
def calling_agent(state):
    """'Press 1 to confirm, 2 to cancel, 3 to reschedule.'
    Saves EVERY response: confirm, cancel, reschedule, wrong key, no answer."""
    key = state.get("key_press")
    transcript = state.get("transcript", "")
    details = extract_details(transcript)

    if details["do_not_call"]:
        status = "do_not_call"
    elif key is None:
        status = "no_answer"
    elif key == "1":
        status = "confirmed"
    elif key == "2":
        status = "cancelled"
    elif key == "3":
        status = "reschedule"
    else:  # wrong key, e.g. 7 -> one retry
        retry = state.get("retry_key")
        if retry == "1":
            status = "confirmed"
        elif retry == "2":
            status = "cancelled"
        elif retry == "3":
            status = "reschedule"
        else:
            status = "invalid_key"

    store.save_call_response(state["visit_id"], status, f"key={key}")
    store.save_transcript(state["visit_id"], transcript)
    out = {"response_status": status,
           "do_not_call": status == "do_not_call",
           "retry_scheduled": status == "no_answer"}
    out.update(_log(state, f"calling: key={key} -> {status}"))
    return out


# ----------------------------------------------------------------- detail
def detail_agent(state):
    """For confirm/reschedule: extract appliance problem, landmark and
    preferred slot from Hindi/English free text into structured JSON.
    Also catches contradictions, vague slots, urgency and questions."""
    details = extract_details(state.get("transcript", ""))
    out = {"details": details, "urgent": details["urgent"],
           "contradiction": False, "clarification_needed": False}
    log = [f"detail: extracted {details}"]

    # Pressed 1 (confirm) but then says they won't be home -> contradiction
    if state.get("response_status") == "confirmed" and details["not_home"]:
        out["contradiction"] = True
        out["response_status"] = "reschedule"
        log.append("detail: contradiction (confirmed but not home) -> reschedule flow")

    # Vague slot ("after lunch, maybe") -> ask one clarifying question
    if details["slot_confidence"] == "low":
        follow = extract_details(state.get("followup_text", ""))
        if follow["slot_confidence"] == "high":
            details["preferred_slot"] = follow["preferred_slot"]
            details["slot_confidence"] = "high"
            log.append(f"detail: clarified slot -> {follow['preferred_slot']}")
        else:
            out["clarification_needed"] = True
            log.append("detail: slot still vague after clarifying question")

    # Customer question -> answer only from FAQ/price list (RAG)
    if state.get("question"):
        answer, found = retrieve(state["question"])
        out["rag_answer"] = answer
        out["rag_found"] = found
        log.append(f"rag: question={state['question']!r} found={found}")

    store.save_extracted(state["visit_id"], details)
    out.update({"log": state.get("log", []) + log})
    return out


# --------------------------------------------------------------- decision
def _build_schedule(state):
    """Tomorrow's schedule: confirmed visits first, then fill freed
    (cancelled) slots from the waiting list. Double-booking guard:
    book_slot() refuses the same technician+slot twice."""
    store.db.execute("DELETE FROM schedule")  # rebuild tomorrow's plan fresh
    store.db.commit()
    visits = copy.deepcopy(mock_data.VISITS)
    waiting = copy.deepcopy(mock_data.WAITING_LIST)
    schedule, freed = [], []

    # Apply this call's outcome to its visit
    for v in visits:
        if v["id"] == state["visit_id"]:
            if state.get("response_status") in ("confirmed", "cancelled", "reschedule"):
                v["status"] = state["response_status"]
            # Reschedule with an exact new slot = confirmed at the new slot;
            # the old slot becomes free for the waiting list.
            if v["status"] == "reschedule" and \
                    state.get("details", {}).get("slot_confidence") == "high":
                freed.append({"technician": v["technician"], "slot": v["slot"]})
                v["slot"] = state["details"]["preferred_slot"]
                v["status"] = "confirmed"

    for v in visits:
        if v["status"] == "confirmed":
            try:
                store.book_slot(v["technician"], v["slot"], v["id"])
                schedule.append({"visit": v["id"], "customer": v["customer"],
                                 "technician": v["technician"], "slot": v["slot"],
                                 "appliance": v["appliance"]})
            except DoubleBookingError:
                pass  # slot taken -> decision agent offers alternatives
        elif v["status"] in ("cancelled", "reschedule"):
            freed.append({"technician": v["technician"], "slot": v["slot"]})

    # Fill freed technician slots from the waiting list (skill must match)
    skills = {t["id"]: t["skills"] for t in mock_data.TECHNICIANS}
    still_waiting = []
    for w in waiting:
        placed = False
        for v in list(freed):
            if w["appliance"] in skills[v["technician"]] and \
                    store.is_slot_free(v["technician"], v["slot"]):
                store.book_slot(v["technician"], v["slot"], w["id"])
                schedule.append({"visit": w["id"], "customer": w["customer"],
                                 "technician": v["technician"], "slot": v["slot"],
                                 "appliance": w["appliance"], "from_waiting_list": True})
                freed.remove(v)
                placed = True
                break
        if not placed:
            still_waiting.append(w)
    return schedule, still_waiting


def decision_agent(state):
    """Build the schedule, offer alternatives, or hand over to a human.
    Always writes a one-line reason."""
    status = state.get("response_status")
    schedule, waiting_after = _build_schedule(state)
    out = {"schedule": schedule, "waiting_list_after": waiting_after,
           "human_handoff": False, "offered_slots": []}

    if status == "no_answer":
        out["decision"] = "retry_later"
        out["reason"] = "No answer: slot provisionally held, one retry scheduled, slot not freed."
    elif status == "do_not_call":
        out["decision"] = "do_not_call"
        out["reason"] = "Customer withdrew consent: all retries stopped, do_not_call marked."
    elif status == "cancelled":
        out["decision"] = "cancelled_slot_freed"
        out["reason"] = "Visit cancelled: freed slot offered to the waiting list."
    elif state.get("contradiction"):
        out["decision"] = "rescheduled"
        out["reason"] = "Confirmed then said not home: moved to reschedule, new slot asked."
    elif status == "reschedule" or status == "confirmed":
        wanted = state.get("details", {}).get("preferred_slot")
        taken = {(s["technician"], s["slot"]) for s in schedule}
        visit = next((v for v in mock_data.VISITS if v["id"] == state["visit_id"]), {})
        tech = visit.get("technician")
        if wanted and (tech, wanted) in taken and \
                not any(s["visit"] == state["visit_id"] and s["slot"] == wanted
                        for s in schedule):
            free = [s for s in mock_data.SLOTS if (tech, s) not in taken]
            out["offered_slots"] = free[:2]
            out["decision"] = "offer_alternatives" if free else "added_to_waiting_list"
            out["reason"] = (f"Requested slot {wanted} is full: "
                             + (f"offered nearest free slots {free[:2]}." if free
                                else "no free slot, added to waiting list."))
        else:
            out["decision"] = "scheduled"
            out["reason"] = "Visit confirmed and placed in tomorrow's technician schedule."
    else:
        out["decision"] = "human_handoff"
        out["human_handoff"] = True
        out["reason"] = f"Unclear case ({status}): sent to human queue."

    store.save_decision_log(state["visit_id"], out["decision"], out["reason"],
                            state.get("log", []))
    out.update(_log(state, f"decision: {out['decision']} - {out['reason']}"))
    return out


# ------------------------------------------------------------------ human
def human_handoff(state):
    """Unclear / urgent / unknown cases go to a human, with a reason."""
    if state.get("urgent"):
        decision = "urgent_human_escalation"
        reason = ("Burning smell reported: told customer to switch off/unplug if safe, "
                  "immediate human escalation, priority visit.")
    elif state.get("question") and not state.get("rag_found", True):
        decision = "human_handoff_unknown_answer"
        reason = "Question not in FAQ/price list: said 'I don't have that information', human handoff. No price invented."
    elif state.get("response_status") == "invalid_key":
        decision = "human_handoff_invalid_key"
        reason = "Invalid key pressed twice: saved as invalid_key, routed to human queue."
    elif state.get("clarification_needed"):
        decision = "human_handoff_vague_slot"
        reason = "Slot still vague after clarifying question: human will call to fix exact time."
    else:
        decision = "human_handoff"
        reason = "Unclear case sent to human queue."
    store.save_decision_log(state["visit_id"], decision, reason, state.get("log", []))
    out = {"decision": decision, "reason": reason, "human_handoff": True}
    out.update(_log(state, f"human: {decision} - {reason}"))
    return out
