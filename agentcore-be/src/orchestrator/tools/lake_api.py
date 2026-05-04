from __future__ import annotations

from typing import Any

import httpx


class QueryLakeApiTool:
    def __init__(self, http_client: Any | None = None, service_token: str | None = None) -> None:
        self._http_client = http_client or httpx.Client()
        self._service_token = service_token

    def query(self, search_url: str) -> dict[str, list[dict[str, Any]]]:
        headers = {"Authorization": f"Bearer {self._service_token}"} if self._service_token else None
        response = self._http_client.get(search_url, timeout=30, headers=headers)
        response.raise_for_status()
        payload = response.json()
        venues = payload.get("venues") or payload.get("results") or []
        return {"venues": [self._normalize_venue(venue) for venue in venues]}

    def _normalize_venue(self, venue: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(venue)
        normalized["id"] = str(venue.get("id") or venue.get("property_id") or "")
        normalized["source"] = "lake_api"
        return normalized

