from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from orchestrator.idempotency import InMemoryIdempotencyStore
from orchestrator.models import ConciergeRequest, ResponseEnvelope
from orchestrator.persona import infer_persona_label, user_scope_for
from orchestrator.stage_classifier import classify_stage


class AgentClient(Protocol):
    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        ...


class CallbackClient(Protocol):
    def send(self, payload: dict[str, Any]) -> None:
        ...


@dataclass
class OrchestratorDependencies:
    agent_client: AgentClient
    callback_client: CallbackClient
    idempotency_store: InMemoryIdempotencyStore


class Orchestrator:
    def __init__(self, dependencies: OrchestratorDependencies) -> None:
        self._dependencies = dependencies

    def handle_search(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = ConciergeRequest.from_payload(payload)
        idempotency = self._dependencies.idempotency_store.start(request.search_id, ttl_seconds=3600)
        if not idempotency.started:
            return {"statusCode": 202, "searchID": request.search_id, "duplicate": True}

        try:
            response = self._run_pipeline(request)
            self._dependencies.callback_client.send(response)
            response_ref = {
                "searchID": request.search_id,
                "cache_key": response.get("cache_ref", {}).get("cache_key"),
                "created_at": response.get("cache_ref", {}).get("created_at"),
            }
            self._dependencies.idempotency_store.complete(request.search_id, response_ref)
            return {"statusCode": 202, "searchID": request.search_id, "duplicate": False}
        except Exception:
            self._dependencies.idempotency_store.error(request.search_id)
            raise

    def _run_pipeline(self, request: ConciergeRequest) -> dict[str, Any]:
        user_id = request.user_context.get("userID") or request.user_context.get("user_id")
        user_scope = user_scope_for(user_id=user_id, session_id=request.session_id)
        stage = classify_stage(request.message, request.stage_hint).stage
        persona = infer_persona_label(request.message)

        agent_payload = {
            "searchID": request.search_id,
            "message": request.message,
            "sessionID": request.session_id,
            "userScope": user_scope,
            "stage": stage.value,
            "persona": persona,
            "userContext": request.user_context,
        }
        raw_response = self._dependencies.agent_client.invoke(agent_payload)
        envelope = ResponseEnvelope.validate_payload(raw_response)
        return {
            "searchID": envelope.search_id,
            "stage": envelope.stage.value,
            "persona": envelope.persona,
            "narrative": envelope.narrative,
            "cards": envelope.cards,
            "next_best_action": envelope.next_best_action,
            "grounding_citations": [
                {"claim": item.claim, "source": item.source, "tool": item.tool}
                for item in envelope.grounding_citations
            ],
            "tool_trace": envelope.tool_trace,
            "cache_hit": envelope.cache_hit,
        }

