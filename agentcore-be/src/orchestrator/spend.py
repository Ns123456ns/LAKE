from __future__ import annotations


class InMemorySpendCapStore:
    def __init__(self, default_daily_cap_usd: float) -> None:
        self._default_daily_cap_usd = default_daily_cap_usd
        self._spend_by_scope: dict[str, float] = {}

    def reserve(self, user_scope: str, estimated_cost_usd: float) -> bool:
        current = self._spend_by_scope.get(user_scope, 0.0)
        if current + estimated_cost_usd > self._default_daily_cap_usd:
            return False
        self._spend_by_scope[user_scope] = current + estimated_cost_usd
        return True

