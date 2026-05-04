from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MetricSink:
    events: list[dict[str, Any]] = field(default_factory=list)

    def emit(self, metric: str, dimensions: dict[str, Any] | None = None) -> None:
        self.events.append({"metric": metric, "dimensions": dimensions or {}})


class FunnelMetrics:
    def __init__(self, sink: MetricSink) -> None:
        self._sink = sink

    def emit_next_best_action(self, next_best_action: str, dimensions: dict[str, Any] | None = None) -> None:
        mapping = {
            "open_pdp": "PdpOpenSignaled",
            "show_comparison": "ComparisonShown",
            "check_availability": "AvailabilityCheckSignaled",
            "book_property": "BookingHandoff",
        }
        self._sink.emit(mapping.get(next_best_action, "NextBestAction"), dimensions)

