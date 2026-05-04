from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass
from typing import Any, Protocol

from orchestrator.models import Stage


SEARCH_TTL_SECONDS = 60 * 60
ITINERARY_TTL_SECONDS = 24 * 60 * 60


class Embedder(Protocol):
    def embed(self, text: str) -> list[float]:
        ...


class CacheTable(Protocol):
    def query(self, cache_key: str, limit: int = 200) -> list[dict[str, Any]]:
        ...

    def put(self, item: dict[str, Any]) -> None:
        ...


@dataclass(frozen=True)
class CacheHit:
    cache_key: str
    created_at: int
    response: dict[str, Any]
    similarity: float


def build_cache_key(user_scope: str, stage: Stage) -> str:
    digest = hashlib.sha256(f"{user_scope}:{stage.value}".encode("utf-8")).hexdigest()
    return digest[:32]


def serialize_vector(vector: list[float]) -> str:
    return json.dumps(vector, separators=(",", ":"))


def deserialize_vector(value: str) -> list[float]:
    parsed = json.loads(value)
    if not isinstance(parsed, list):
        raise ValueError("query_vector must decode to a list")
    return [float(item) for item in parsed]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0

    dot = sum(left * right for left, right in zip(a, b))
    norm_a = math.sqrt(sum(item * item for item in a))
    norm_b = math.sqrt(sum(item * item for item in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class SemanticCache:
    def __init__(self, table: CacheTable, embedder: Embedder, threshold: float = 0.92) -> None:
        self._table = table
        self._embedder = embedder
        self._threshold = threshold

    def lookup(self, query: str, user_scope: str, stage: Stage) -> CacheHit | None:
        query_vector = self._embedder.embed(query)
        cache_key = build_cache_key(user_scope, stage)
        candidates = self._table.query(cache_key, limit=200)

        best: CacheHit | None = None
        for candidate in candidates:
            similarity = cosine_similarity(
                query_vector,
                deserialize_vector(str(candidate.get("query_vector", "[]"))),
            )
            if similarity < self._threshold:
                continue

            hit = CacheHit(
                cache_key=cache_key,
                created_at=int(candidate["created_at"]),
                response=dict(candidate["response"]),
                similarity=similarity,
            )
            if best is None or hit.similarity > best.similarity:
                best = hit

        return best

    def put(
        self,
        query: str,
        response: dict[str, Any],
        user_scope: str,
        stage: Stage,
        persona: str,
        ttl_seconds: int = SEARCH_TTL_SECONDS,
    ) -> tuple[str, int]:
        vector = self._embedder.embed(query)
        created_at = int(time.time() * 1000)
        self._table.put(
            {
                "cache_key": build_cache_key(user_scope, stage),
                "created_at": created_at,
                "query_vector": serialize_vector(vector),
                "response": response,
                "stage": stage.value,
                "persona": persona,
                "ttl": int(time.time()) + ttl_seconds,
            }
        )
        return build_cache_key(user_scope, stage), created_at


class DeterministicEmbedder:
    """Small local embedder for tests and offline development."""

    def embed(self, text: str) -> list[float]:
        words = text.lower().split()
        return [
            float(len(words)),
            float(sum(len(word) for word in words)),
            float(sum(ord(char) for char in text) % 997),
        ]


class InMemoryCacheTable:
    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def query(self, cache_key: str, limit: int = 200) -> list[dict[str, Any]]:
        matches = [item for item in self.items if item["cache_key"] == cache_key]
        return sorted(matches, key=lambda item: int(item["created_at"]), reverse=True)[:limit]

    def put(self, item: dict[str, Any]) -> None:
        self.items.append(item)

