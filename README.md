# Voice AI Agent — Shramii AI/ML Internship Assignment

**By: Kowshika I R**

A text-simulated voice agent for a home-appliance repair service.
Tomorrow has **10 visits, 3 technicians, 4 people on a waiting list**.
Three agents connected as a **LangGraph** confirm / cancel / reschedule
visits, extract details from Hindi/English speech, answer questions
from an FAQ + price list (RAG), build tomorrow's technician schedule,
fill freed slots from the waiting list, and hand unclear or urgent
cases to a human — with a one-line reason for every decision.

## Setup

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py              # demo: 3 simulated calls + schedule
.venv/bin/python tests/test_cases.py  # 8 assignment test cases (+ double-booking guard)
```

No API key is needed: extraction is rule-based and RAG retrieval is
local (keyword TF-IDF-style scoring), so the whole demo runs offline.
If `OPENAI_API_KEY` is set, `app/extraction.py:extract_with_llm()`
shows the LangChain structured-output version with the same JSON shape.

### Databases (optional, production mode)

```bash
docker compose up -d   # PostgreSQL on 5432, MongoDB on 27017
export DATABASE_URL=postgresql://shramii:shramii@localhost:5432/shramii
export MONGO_URL=mongodb://localhost:27017
```

Without Docker, the app automatically falls back to **SQLite +
in-memory collections** with the same table/collection names, so
everything still runs (documented in `app/db.py`).

### LangSmith tracing (optional)

```bash
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY=<your key>     # never commit the key
export LANGCHAIN_PROJECT=shramii-voice-agent
```

With a key set, every graph run is traced in LangSmith. Without a
key, tracing is simply off and the app runs normally.

## Why PostgreSQL vs MongoDB?

| PostgreSQL (structured, must be consistent) | MongoDB (flexible documents) |
|---|---|
| customers, visits, technicians | call transcripts |
| waiting list, call responses | extracted JSON (shape varies by language/appliance) |
| schedule — with `UNIQUE(technician_id, slot)` | decision logs (reason + step-by-step log) |

The schedule needs a hard guarantee that **the same technician slot
can never be booked twice**, even if two agents run at the same
moment. A relational unique constraint gives that guarantee at the
database level. Transcripts and extracted JSON have no fixed shape
(Hindi/English, different appliances, missing fields), so a document
store fits them better and keeps the relational tables clean.

## Project layout

```
app/state.py       shared notebook passed between agents
app/mock_data.py   10 visits, 3 technicians, 4 waiting
app/agents.py      calling / detail / decision / human agents
app/graph.py       LangGraph wiring + conditional routing
app/extraction.py  Hindi/English free text -> structured JSON
app/rag.py         FAQ + price-list retrieval (unknown -> human)
app/db.py          Postgres/Mongo design + SQLite/in-memory fallback
data/              faq.md, price_list.md, samples.jsonl (10 samples)
db/                schema.sql (Postgres), mongo_schema.js
docs/              flow_diagram.md, integration_design.md
tests/             the 8 assignment test cases
results/           test_results.md (generated)
EXPLAIN.md         simple walkthrough for the 20-minute review
```

## Test results

All 8 assignment cases pass, plus a double-booking-guard check
(9/9). See `results/test_results.md` after running the tests.
