from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar


T = TypeVar("T")


def retry(operation: Callable[[], T], attempts: int = 3, delay_seconds: float = 0.0) -> T:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return operation()
        except Exception as exc:
            last_error = exc
            if attempt < attempts - 1 and delay_seconds > 0:
                time.sleep(delay_seconds)
    raise last_error or RuntimeError("retry failed without an exception")


class CircuitBreaker:
    def __init__(self, max_failures: int = 5) -> None:
        self._max_failures = max_failures
        self._failures = 0
        self._open = False

    def before_call(self) -> None:
        if self._open:
            raise RuntimeError("circuit breaker is open")

    def record_success(self) -> None:
        self._failures = 0
        self._open = False

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self._max_failures:
            self._open = True

