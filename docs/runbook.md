# Lake AI Concierge Runbook

## Trace A Request

Use `searchID` as the primary correlation key. A healthy request should show:

1. Accepted request.
2. Idempotency start.
3. Stage/persona decision.
4. Cache lookup.
5. Tool and model calls.
6. Response validation.
7. Callback to Lake BE.

## Common Operator Actions

- High latency: check Bedrock, MCP, and callback subsegments.
- High cache miss rate: review cache threshold and query bucket behavior.
- Invalid model output: inspect response-envelope validation logs and recent prompt changes.
- Booking handoff drop: compare `PdpOpenSignaled`, `AvailabilityCheckSignaled`, and `BookingHandoff`.

## Prompt Updates

Prompt changes must include:

- Reason for change.
- Affected stage/persona.
- Eval run before and after.
- PM approval for playbook behavior changes.

