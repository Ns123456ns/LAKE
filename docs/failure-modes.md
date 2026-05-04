# Lake AI Concierge Failure Modes

## MCP Unavailable

Detection: tool call error, timeout, or circuit breaker open.

Impact: property search, property details, reviews, or booking links may be unavailable.

Mitigation: return a grounded retry message and avoid inventing property data.

## Bedrock Throttled

Detection: Bedrock throttling exception or p99 latency alarm.

Impact: stage classification, embeddings, or agent response may fail.

Mitigation: retry with backoff, then return a graceful service message.

## Semantic Cache Lookup Fails

Detection: DynamoDB query or vector parsing error.

Impact: higher latency and cost; user can still receive live answer.

Mitigation: log the cache error and continue to the agent path.

## Callback To Lake BE Fails

Detection: non-2xx callback response or network timeout.

Impact: answer may not reach the chat UI.

Mitigation: retry callback and retain idempotency state for replay.

## Model Output Invalid

Detection: response envelope validation failure.

Impact: unsafe or unrenderable response blocked before callback.

Mitigation: retry reformulation up to the configured budget, then return a graceful error envelope.

## Spend Cap Exceeded

Detection: per-user daily cost reservation fails.

Impact: expensive model calls are skipped for that user scope.

Mitigation: return a polite message and emit `SpendCapBlocked`.

