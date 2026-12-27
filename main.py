"""Demo: run a few simulated calls and print tomorrow's schedule.
Run:  python main.py
"""
from app.graph import run_call

DEMOS = [
    {"visit_id": "V7", "customer_name": "Kavita Rao", "key_press": "1",
     "transcript": "AC not cooling, ghar City Mall ke paas hai, 1 baje theek hai.",
     "question": "Is there a warranty?"},
    {"visit_id": "V8", "customer_name": "Mohd Faizan", "key_press": "2",
     "transcript": "Cancel kar do, kal ghar par nahi hoon."},
    {"visit_id": "V9", "customer_name": "Divya Iyer", "key_press": "3",
     "transcript": "Washing machine se paani leak ho raha hai. Shaam ko 5 baje aao, near bus stand."},
]

if __name__ == "__main__":
    for scenario in DEMOS:
        r = run_call(scenario)
        print(f"\n=== {scenario['customer_name']} ({scenario['visit_id']}) ===")
        for line in r["log"]:
            print(" ", line)
        if r.get("rag_answer"):
            print("  RAG answer:", r["rag_answer"])
        print("  Decision:", r["decision"], "-", r["reason"])
    print("\n=== Tomorrow's schedule (last run) ===")
    for s in r.get("schedule", []):
        tag = " (from waiting list)" if s.get("from_waiting_list") else ""
        print(f"  {s['slot']}  {s['technician']}  {s['customer']} - {s['appliance']}{tag}")
    print("Still waiting:", [w["customer"] for w in r.get("waiting_list_after", [])])
