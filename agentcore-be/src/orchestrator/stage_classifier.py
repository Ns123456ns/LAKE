from __future__ import annotations

from dataclasses import dataclass

from orchestrator.models import Stage


@dataclass(frozen=True)
class StageClassification:
    stage: Stage
    confidence: float
    signals: list[str]


def classify_stage(message: str, url_hint: str | None = None) -> StageClassification:
    text = f"{message} {url_hint or ''}".lower()

    if _contains_any(text, ["book", "reserve", "checkout", "availability", "ready to pay", "pdp"]):
        return StageClassification(Stage.RESERVE, 0.9, ["booking_or_property_detail_signal"])

    if _contains_any(text, ["compare", "versus", " vs ", "which one", "between these", "three"]):
        return StageClassification(Stage.COMPARE, 0.85, ["comparison_intent"])

    if _contains_any(text, ["details", "pet policy", "amenities", "budget", "dates", "sleeps", "narrow"]):
        return StageClassification(Stage.CONSIDER, 0.75, ["constraint_or_detail_signal"])

    if _contains_any(text, ["hello", "hi ", "get started", "what can you do"]):
        return StageClassification(Stage.WELCOME, 0.7, ["low_friction_start"])

    return StageClassification(Stage.DISCOVER, 0.65, ["default_discovery"])


def _contains_any(text: str, phrases: list[str]) -> bool:
    return any(phrase in text for phrase in phrases)

