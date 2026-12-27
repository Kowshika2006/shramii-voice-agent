# Integration Design (1 page) — Plugging Into a Booking Platform

**Goal:** the Voice AI Agent works as a service beside the existing
booking platform. The platform stays the source of truth for bookings;
the agent only confirms, reschedules, and proposes schedule changes.

## APIs (agent exposes)

| Endpoint | Purpose |
|---|---|
| `POST /calls/confirm` | Start a confirmation call for a visit_id |
| `POST /calls/webhook` | Telephony provider sends key press + transcript here |
| `GET /schedule/tomorrow` | Tomorrow's technician schedule built by the decision agent |
| `GET /handoffs` | Cases waiting for a human, each with its one-line reason |

## APIs (agent consumes from booking platform)

| Endpoint | Purpose |
|---|---|
| `GET /visits?date=tomorrow` | The 10 visits, technicians, waiting list |
| `PATCH /visits/{id}` | Update status: confirmed / cancelled / rescheduled |
| `POST /waiting-list/{id}/promote` | Move a waiting customer into a freed slot |

## Webhooks & events

- **Inbound:** telephony webhook (key press, speech transcript, call
  ended/no-answer) → calling agent. Signature-verified, idempotent
  by `call_id` so a repeated webhook never double-books.
- **Outbound:** `visit.confirmed`, `visit.cancelled`,
  `visit.rescheduled`, `handoff.created`, `urgent.escalated` events
  to the platform + a human-ops queue (urgent = immediate alert).

## Database tables

PostgreSQL: `technicians`, `customers` (incl. `do_not_call`),
`visits`, `waiting_list`, `call_responses`,
`schedule` with `UNIQUE(technician_id, slot)` as the double-booking
guard. MongoDB: `transcripts`, `extracted_json`, `decision_logs`.

## Failure handling

- **No answer:** save `no_answer`, schedule one retry, slot held
  provisionally — never freed on a single missed call.
- **Invalid key:** one retry, then human queue; response still saved.
- **Unknown question (RAG miss):** say "I don't have that
  information", hand to human. Never invent a price.
- **Urgent (burning smell/smoke):** safety message first
  (switch off/unplug if safe), immediate human escalation.
- **Platform API down:** decisions are queued in `decision_logs`
  and replayed with idempotency keys; no booking is lost or doubled.
- **Do-not-call:** consent withdrawal stops all retries at once and
  is checked before every outbound call.
- **Tracing:** every run is traced in LangSmith (env-var keys only),
  so any wrong decision can be replayed step by step.
