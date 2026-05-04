from __future__ import annotations

from typing import Any


class KBRetrieveTool:
    def __init__(self, knowledge_base_id: str, bedrock_agent_runtime_client: Any) -> None:
        self._knowledge_base_id = knowledge_base_id
        self._client = bedrock_agent_runtime_client

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        response = self._client.retrieve(
            knowledgeBaseId=self._knowledge_base_id,
            retrievalQuery={"text": query},
            retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": top_k}},
        )
        return [self._normalize_result(item) for item in response.get("retrievalResults", [])]

    def _normalize_result(self, item: dict[str, Any]) -> dict[str, Any]:
        location = item.get("location", {})
        source_uri = (
            location.get("s3Location", {}).get("uri")
            or location.get("webLocation", {}).get("url")
            or "unknown"
        )
        return {
            "text": item.get("content", {}).get("text", ""),
            "source_uri": source_uri,
            "score": float(item.get("score", 0.0)),
            "source": "lake_kb",
        }

