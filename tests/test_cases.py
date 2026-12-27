"""The 8 assignment test cases. Run:  python tests/test_cases.py
Also works with pytest. Results are saved to results/test_results.md
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.graph import run_call
from app.db import Store, DoubleBookingError

CASES = [
    ("1. Presses 7 (invalid key, retry also wrong)",
     {"visit_id": "V7", "customer_name": "Kavita Rao", "key_press": "7", "retry_key": "9"},
     lambda r: r["response_status"] == "invalid_key" and r["human_handoff"]),
    ("2. Doesn't answer",
     {"visit_id": "V8", "customer_name": "Mohd Faizan", "key_press": None},
     lambda r: r["response_status"] == "no_answer" and r["retry_scheduled"]
               and r["decision"] == "retry_later"),
    ("3. Presses 1, then 'Actually, I will not be home'",
     {"visit_id": "V7", "customer_name": "Kavita Rao", "key_press": "1",
      "transcript": "Actually, I will not be home tomorrow. AC not cooling, near City Mall."},
     lambda r: r["contradiction"] and r["decision"] == "rescheduled"),
    ("4. 'Come sometime after lunch, maybe' (vague slot)",
     {"visit_id": "V9", "customer_name": "Divya Iyer", "key_press": "3",
      "transcript": "Washing machine band hai. Come sometime after lunch, maybe.",
      "followup_text": "pata nahi, kabhi bhi"},
     lambda r: r["clarification_needed"] and r["human_handoff"]),
    ("5. Asks for a full slot (09:00 with T3 already booked)",
     {"visit_id": "V10", "customer_name": "Rohan Gupta", "key_press": "3",
      "transcript": "TV not working. Please come at 9, near bus stand."},
     lambda r: r["decision"] in ("offer_alternatives", "added_to_waiting_list")
               and len(r.get("offered_slots", [])) > 0),
    ("6. Burning smell from appliance (urgent)",
     {"visit_id": "V7", "customer_name": "Kavita Rao", "key_press": "1",
      "transcript": "AC se jalne ki smell aa rahi hai, burning smell and smoke!"},
     lambda r: r["urgent"] and r["decision"] == "urgent_human_escalation"),
    ("7. 'How much will repair cost?' - not in FAQ",
     {"visit_id": "V8", "customer_name": "Mohd Faizan", "key_press": "1",
      "transcript": "Fridge not cooling, near railway station.",
      "question": "How much will the full repair cost with a new compressor motor?"},
     lambda r: not r["rag_found"] and r["human_handoff"]),
    ("8. 'Do not call me again'",
     {"visit_id": "V9", "customer_name": "Divya Iyer", "key_press": "2",
      "transcript": "Do not call me again, call mat karo."},
     lambda r: r["do_not_call"] and not r["retry_scheduled"]
               and r["decision"] == "do_not_call"),
]


def test_double_booking_guard():
    s = Store()
    s.book_slot("T1", "09:00", "V1")
    try:
        s.book_slot("T1", "09:00", "V2")
        return False
    except DoubleBookingError:
        return True


def main():
    lines = ["# Test case results\n"]
    passed = 0
    for name, scenario, check in CASES:
        r = run_call(scenario)
        ok = bool(check(r))
        passed += ok
        lines += [f"## {name} - {'PASS' if ok else 'FAIL'}",
                  f"- Status: `{r.get('response_status')}`",
                  f"- Decision: `{r.get('decision')}`",
                  f"- Reason: {r.get('reason')}",
                  f"- Human handoff: {r.get('human_handoff', False)}", ""]
        print(f"{'PASS' if ok else 'FAIL'}  {name}  -> {r.get('decision')}")
    guard = test_double_booking_guard()
    passed += guard
    lines.append(f"## Bonus: double-booking guard - {'PASS' if guard else 'FAIL'}\n")
    print(f"{'PASS' if guard else 'FAIL'}  Bonus: double-booking guard")
    lines.append(f"**{passed}/9 passed**\n")
    out = os.path.join(os.path.dirname(__file__), "..", "results", "test_results.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(lines))
    print(f"\n{passed}/9 passed. Saved to results/test_results.md")
    return passed


if __name__ == "__main__":
    sys.exit(0 if main() == 9 else 1)
