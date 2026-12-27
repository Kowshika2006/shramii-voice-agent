# Test case results

## 1. Presses 7 (invalid key, retry also wrong) - PASS
- Status: `invalid_key`
- Decision: `human_handoff_invalid_key`
- Reason: Invalid key pressed twice: saved as invalid_key, routed to human queue.
- Human handoff: True

## 2. Doesn't answer - PASS
- Status: `no_answer`
- Decision: `retry_later`
- Reason: No answer: slot provisionally held, one retry scheduled, slot not freed.
- Human handoff: False

## 3. Presses 1, then 'Actually, I will not be home' - PASS
- Status: `reschedule`
- Decision: `rescheduled`
- Reason: Confirmed then said not home: moved to reschedule, new slot asked.
- Human handoff: False

## 4. 'Come sometime after lunch, maybe' (vague slot) - PASS
- Status: `reschedule`
- Decision: `human_handoff_vague_slot`
- Reason: Slot still vague after clarifying question: human will call to fix exact time.
- Human handoff: True

## 5. Asks for a full slot (09:00 with T3 already booked) - PASS
- Status: `reschedule`
- Decision: `offer_alternatives`
- Reason: Requested slot 09:00 is full: offered nearest free slots ['13:00', '17:00'].
- Human handoff: False

## 6. Burning smell from appliance (urgent) - PASS
- Status: `confirmed`
- Decision: `urgent_human_escalation`
- Reason: Burning smell reported: told customer to switch off/unplug if safe, immediate human escalation, priority visit.
- Human handoff: True

## 7. 'How much will repair cost?' - not in FAQ - PASS
- Status: `confirmed`
- Decision: `human_handoff_unknown_answer`
- Reason: Question not in FAQ/price list: said 'I don't have that information', human handoff. No price invented.
- Human handoff: True

## 8. 'Do not call me again' - PASS
- Status: `do_not_call`
- Decision: `do_not_call`
- Reason: Customer withdrew consent: all retries stopped, do_not_call marked.
- Human handoff: False

## Bonus: double-booking guard - PASS

**9/9 passed**
