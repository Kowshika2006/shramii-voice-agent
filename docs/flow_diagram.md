# Flow Diagram

```mermaid
flowchart TD
    START([Simulated call starts]) --> CALL[Calling agent<br/>Press 1 confirm / 2 cancel / 3 reschedule<br/>Save every response]
    CALL -->|invalid key twice| HUMAN[Human handoff<br/>with one-line reason]
    CALL -->|no answer / cancel / do-not-call| DEC[Decision agent]
    CALL -->|confirm / reschedule| DET[Detail agent<br/>Hindi/English text to JSON<br/>appliance, problem, landmark, slot]
    DET -->|urgent: burning smell| HUMAN
    DET -->|question not in FAQ - RAG unknown| HUMAN
    DET -->|slot still vague after clarifying| HUMAN
    DET -->|details clear| DEC
    DEC --> SCHED[Build tomorrow schedule<br/>fill freed slots from waiting list<br/>double-booking guard]
    SCHED --> END([Decision + one-line reason<br/>saved to decision log])
    HUMAN --> END
```

**Reading it in one line:** Calling agent collects the answer →
Detail agent understands it → Decision agent plans tomorrow →
anything unclear, urgent or unknown goes to a human.
