from __future__ import annotations

import json
from typing import Any


class AgentCoreClient:
    def __init__(self, runtime_arn: str, runtime_client: Any) -> None:
        self._runtime_arn = runtime_arn
        self._runtime_client = runtime_client

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self._runtime_client.invoke_agent_runtime(
            agentRuntimeArn=self._runtime_arn,
            payload=json.dumps(payload).encode("utf-8"),
        )
        return extract_agentcore_response(response)


def extract_agentcore_response(response: dict[str, Any]) -> dict[str, Any]:
    if isinstance(response.get("result"), dict):
        return dict(response["result"])

    body = response.get("response", {}).get("body")
    if hasattr(body, "read"):
        body = body.read()
    if isinstance(body, bytes):
        body = body.decode("utf-8")
    if isinstance(body, str):
        parsed = json.loads(body)
        result = parsed.get("result", parsed)
        if isinstance(result, dict):
            return result

    raise ValueError("AgentCore response did not contain a JSON object result")

