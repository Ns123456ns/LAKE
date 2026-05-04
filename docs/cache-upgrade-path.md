# Semantic Cache Upgrade Path

The MVP uses DynamoDB plus Titan Embed v2 and in-code cosine similarity. This matches the current data stack:

- Table: `concierge-cache-ai-{env}`
- Partition key: `cache_key`
- Sort key: `created_at`
- Vector storage: JSON string in `query_vector`

## When To Upgrade

Consider MemoryDB vector search or Aurora pgvector when any of these become true:

- More than 10,000 active cached queries per `userScope + stage` bucket.
- Cache lookup p95 exceeds 100 ms.
- Candidate query size regularly exceeds 200 items.
- Product needs global cross-user semantic reuse.

## Migration Approach

Keep the `SemanticCache` interface stable. Replace only the `CacheTable` implementation.

1. Dual-write DynamoDB and the new vector store.
2. Compare hit rates and latency for one release.
3. Switch reads to the new vector store.
4. Keep DynamoDB TTL cache for rollback.
5. Remove DynamoDB vector storage after behavioral parity is verified.

