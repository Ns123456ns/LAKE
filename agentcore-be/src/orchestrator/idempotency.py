from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IdempotencyResult:
    started: bool
    status: str
    response_ref: dict[str, Any] | None = None


class InMemoryIdempotencyStore:
    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}

    def start(self, search_id: str, ttl_seconds: int) -> IdempotencyResult:
        existing = self._items.get(search_id)
        if existing:
            return IdempotencyResult(
                started=False,
                status=str(existing["status"]),
                response_ref=existing.get("response_ref"),
            )

        self._items[search_id] = {
            "search_id": search_id,
            "status": "pending",
            "created_at": int(time.time() * 1000),
            "ttl": int(time.time()) + ttl_seconds,
        }
        return IdempotencyResult(started=True, status="pending")

    def complete(self, search_id: str, response_ref: dict[str, Any]) -> None:
        if search_id not in self._items:
            raise ValueError("Cannot complete unknown search_id")
        self._items[search_id]["status"] = "complete"
        self._items[search_id]["response_ref"] = response_ref

    def error(self, search_id: str) -> None:
        if search_id in self._items:
            self._items[search_id]["status"] = "error"

