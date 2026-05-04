from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

import httpx


def canonical_json(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def build_hmac_signature(payload: dict[str, Any], secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), canonical_json(payload), hashlib.sha256).hexdigest()


class CallbackClient:
    def __init__(self, callback_url: str, hmac_secret: str, http_client: Any | None = None) -> None:
        self._callback_url = callback_url
        self._hmac_secret = hmac_secret
        self._http_client = http_client or httpx.Client()

    def send(self, payload: dict[str, Any]) -> None:
        body = canonical_json(payload)
        response = self._http_client.post(
            self._callback_url,
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Lake-Signature": build_hmac_signature(payload, self._hmac_secret),
            },
            timeout=10,
        )
        response.raise_for_status()

