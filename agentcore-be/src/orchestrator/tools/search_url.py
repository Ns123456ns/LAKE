from __future__ import annotations

from typing import Any

import httpx


class SearchUrlBuilderTool:
    def __init__(self, endpoint_url: str, api_key: str, http_client: Any | None = None) -> None:
        self._endpoint_url = endpoint_url
        self._api_key = api_key
        self._http_client = http_client or httpx.Client()

    def build(self, intent: str, filters: dict[str, Any], user_context: dict[str, Any]) -> dict[str, str]:
        response = self._http_client.get(
            self._endpoint_url,
            timeout=30,
            headers={"Authorization": f"Bearer {self._api_key}"},
        )
        response.raise_for_status()
        payload = response.json()
        return {
            "search_url": str(payload.get("search_url") or payload.get("url") or ""),
            "query_summary": str(payload.get("query_summary") or intent),
        }

