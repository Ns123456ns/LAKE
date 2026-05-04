import unittest

from orchestrator.observability import FunnelMetrics, MetricSink
from orchestrator.reliability import CircuitBreaker, retry
from orchestrator.spend import InMemorySpendCapStore


class HardeningTest(unittest.TestCase):
    def test_retry_retries_until_success(self) -> None:
        attempts = {"count": 0}

        def flaky():
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise ValueError("temporary")
            return "ok"

        self.assertEqual(retry(flaky, attempts=3), "ok")
        self.assertEqual(attempts["count"], 3)

    def test_circuit_breaker_opens_after_failures(self) -> None:
        breaker = CircuitBreaker(max_failures=2)
        breaker.record_failure()
        breaker.record_failure()

        with self.assertRaises(RuntimeError):
            breaker.before_call()

    def test_spend_cap_blocks_after_limit(self) -> None:
        store = InMemorySpendCapStore(default_daily_cap_usd=1.0)

        self.assertTrue(store.reserve("user:u1", 0.6))
        self.assertFalse(store.reserve("user:u1", 0.5))

    def test_funnel_metrics_emit_next_best_action(self) -> None:
        sink = MetricSink()
        FunnelMetrics(sink).emit_next_best_action("open_pdp", {"from": "Discover", "to": "Consider"})

        self.assertEqual(sink.events[0]["metric"], "PdpOpenSignaled")


if __name__ == "__main__":
    unittest.main()
