from __future__ import annotations

import time
from typing import Any

from orchestrator.idempotency import IdempotencyResult


class DynamoCacheTable:
    def __init__(self, table: Any) -> None:
        self._table = table

    def query(self, cache_key: str, limit: int = 200) -> list[dict[str, Any]]:
        response = self._table.query(
            KeyConditionExpression="cache_key = :cache_key",
            ExpressionAttributeValues={":cache_key": cache_key},
            ScanIndexForward=False,
            Limit=limit,
        )
        return list(response.get("Items", []))

    def put(self, item: dict[str, Any]) -> None:
        self._table.put_item(Item=item)


class DynamoIdempotencyStore:
    def __init__(self, table: Any) -> None:
        self._table = table
        self._statuses: dict[str, dict[str, Any]] = {}

    def start(self, search_id: str, ttl_seconds: int) -> IdempotencyResult:
        existing = self._statuses.get(search_id)
        if existing:
            return IdempotencyResult(
                started=False,
                status=str(existing["status"]),
                response_ref=existing.get("response_ref"),
            )

        item = {
            "search_id": search_id,
            "status": "pending",
            "created_at": int(time.time() * 1000),
            "ttl": int(time.time()) + ttl_seconds,
        }
        try:
            self._table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(search_id)",
            )
        except Exception:
            return IdempotencyResult(started=False, status="pending")

        self._statuses[search_id] = item
        return IdempotencyResult(started=True, status="pending")

    def complete(self, search_id: str, response_ref: dict[str, Any]) -> None:
        self._statuses[search_id] = {"status": "complete", "response_ref": response_ref}
        self._table.update_item(
            Key={"search_id": search_id},
            UpdateExpression="SET #status = :status, response_ref = :response_ref",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": "complete", ":response_ref": response_ref},
        )

    def error(self, search_id: str) -> None:
        self._statuses[search_id] = {"status": "error"}
        self._table.update_item(
            Key={"search_id": search_id},
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": "error"},
        )


class DynamoSessionStore:
    def __init__(self, table: Any) -> None:
        self._table = table

    def put(self, session_id: str, user_id: str, stage: str, last_message: str, ttl_seconds: int = 86400) -> None:
        now_ms = int(time.time() * 1000)
        self._table.put_item(
            Item={
                "session_id": session_id,
                "user_id": user_id,
                "stage": stage,
                "last_message": last_message,
                "created_at": now_ms,
                "updated_at": now_ms,
                "ttl": int(time.time()) + ttl_seconds,
            }
        )


class DynamoUserCacheStore:
    def __init__(self, table: Any) -> None:
        self._table = table

    def put_persona(
        self,
        user_scope: str,
        persona: str,
        confidence: float,
        stage_history: list[str],
        ttl_seconds: int = 30 * 86400,
    ) -> None:
        now_ms = int(time.time() * 1000)
        self._table.put_item(
            Item={
                "user_id": user_scope,
                "persona": persona,
                "persona_confidence": confidence,
                "stage_history": stage_history,
                "created_at": now_ms,
                "updated_at": now_ms,
                "ttl": int(time.time()) + ttl_seconds,
            }
        )

