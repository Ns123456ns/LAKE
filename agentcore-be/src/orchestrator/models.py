from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Stage(str, Enum):
    WELCOME = "Welcome"
    DISCOVER = "Discover"
    CONSIDER = "Consider"
    COMPARE = "Compare"
    RESERVE = "Reserve"


class Persona(str, Enum):
    OUTDOOR_ADVENTURE = "Outdoor Adventure"
    PET_FRIENDLY = "Pet-Friendly"
    ROMANTIC_GETAWAY = "Romantic Getaway"
    FAMILY_REUNION = "Family Reunion"
    MULTIGENERATIONAL = "Multigenerational"
    UNKNOWN = "Unknown"


@dataclass(frozen=True)
class ConciergeRequest:
    search_id: str
    message: str
    session_id: str
    user_context: dict[str, Any] = field(default_factory=dict)
    stage_hint: str | None = None

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "ConciergeRequest":
        search_id = str(payload.get("searchID") or payload.get("search_id") or "").strip()
        session_id = str(payload.get("sessionID") or payload.get("session_id") or "").strip()
        message = str(payload.get("message") or payload.get("searchText") or "").strip()
        user_context = payload.get("userContext") or payload.get("user_context") or {}
        stage_hint = payload.get("stage_hint") or payload.get("stageHint")

        if not search_id:
            raise ValueError("searchID is required")
        if not session_id:
            raise ValueError("sessionID is required")
        if not message:
            raise ValueError("message is required")
        if len(message) > 2000:
            raise ValueError("message must be 2000 characters or fewer")
        if not isinstance(user_context, dict):
            raise ValueError("userContext must be an object")

        return cls(
            search_id=search_id,
            message=message,
            session_id=session_id,
            user_context=user_context,
            stage_hint=str(stage_hint) if stage_hint else None,
        )


@dataclass(frozen=True)
class GroundingCitation:
    claim: str
    source: str
    tool: str

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "GroundingCitation":
        claim = str(payload.get("claim") or "").strip()
        source = str(payload.get("source") or "").strip()
        tool = str(payload.get("tool") or "").strip()
        if not claim or not source or not tool:
            raise ValueError("grounding citations require claim, source, and tool")
        return cls(claim=claim, source=source, tool=tool)


@dataclass(frozen=True)
class ResponseEnvelope:
    search_id: str
    stage: Stage
    persona: str
    narrative: str
    cards: dict[str, Any]
    next_best_action: str
    grounding_citations: list[GroundingCitation]
    tool_trace: list[dict[str, Any]]
    cache_hit: bool

    @classmethod
    def validate_payload(cls, payload: dict[str, Any]) -> "ResponseEnvelope":
        search_id = str(payload.get("searchID") or payload.get("search_id") or "").strip()
        narrative = str(payload.get("narrative") or "").strip()
        next_best_action = str(payload.get("next_best_action") or "").strip()
        cards = payload.get("cards") or {}
        tool_trace = payload.get("tool_trace") or []

        if not search_id:
            raise ValueError("searchID is required")
        if not narrative:
            raise ValueError("narrative is required")
        if not isinstance(cards, dict):
            raise ValueError("cards must be an object")
        if not isinstance(tool_trace, list):
            raise ValueError("tool_trace must be a list")

        try:
            stage = Stage(str(payload.get("stage")))
        except ValueError as exc:
            raise ValueError("stage must be one of the playbook stages") from exc

        citations = [
            GroundingCitation.from_payload(item)
            for item in payload.get("grounding_citations", [])
        ]

        if stage is not Stage.WELCOME and not citations:
            raise ValueError("grounding_citations are required for factual responses")

        _validate_stage_cards(stage, cards)

        return cls(
            search_id=search_id,
            stage=stage,
            persona=str(payload.get("persona") or Persona.UNKNOWN.value),
            narrative=narrative,
            cards=cards,
            next_best_action=next_best_action,
            grounding_citations=citations,
            tool_trace=tool_trace,
            cache_hit=bool(payload.get("cache_hit", False)),
        )


def _validate_stage_cards(stage: Stage, cards: dict[str, Any]) -> None:
    if stage is Stage.COMPARE:
        comparison = cards.get("comparison") or {}
        candidates = comparison.get("candidates") or []
        if len(candidates) != 3:
            raise ValueError("Compare responses must include exactly 3 candidates")

    if stage is Stage.RESERVE:
        venues = cards.get("venues") or []
        if len(venues) != 1:
            raise ValueError("Reserve responses must focus on exactly 1 venue")

