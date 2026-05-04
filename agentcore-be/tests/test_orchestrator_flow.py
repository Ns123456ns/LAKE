import unittest

from orchestrator.handler import Orchestrator, OrchestratorDependencies
from orchestrator.idempotency import InMemoryIdempotencyStore


class FakeAgentClient:
    def invoke(self, payload):
        return {
            "searchID": payload["searchID"],
            "stage": payload["stage"],
            "persona": payload["persona"],
            "narrative": "I found three grounded options for your trip.",
            "cards": {
                "comparison": {
                    "candidates": [
                        {"id": "p1", "name": "Lake House 1"},
                        {"id": "p2", "name": "Lake House 2"},
                        {"id": "p3", "name": "Lake House 3"},
                    ]
                }
            },
            "next_best_action": "open_pdp",
            "grounding_citations": [
                {"claim": "Lake House 1 is available", "source": "MCP:property_id=p1", "tool": "search_properties"}
            ],
            "tool_trace": [{"tool": "search_properties", "status": "ok"}],
            "cache_hit": False,
        }


class FakeCallbackClient:
    def __init__(self):
        self.payloads = []

    def send(self, payload):
        self.payloads.append(payload)


class OrchestratorFlowTest(unittest.TestCase):
    def test_handle_search_validates_invokes_agent_and_sends_callback(self) -> None:
        callback = FakeCallbackClient()
        orchestrator = Orchestrator(
            OrchestratorDependencies(
                agent_client=FakeAgentClient(),
                callback_client=callback,
                idempotency_store=InMemoryIdempotencyStore(),
            )
        )

        result = orchestrator.handle_search(
            {
                "searchID": "s1",
                "sessionID": "sess1",
                "message": "Compare three pet friendly cabins",
                "userContext": {"userID": "u1"},
            }
        )

        self.assertEqual(result["statusCode"], 202)
        self.assertEqual(len(callback.payloads), 1)
        self.assertEqual(callback.payloads[0]["searchID"], "s1")
        self.assertEqual(callback.payloads[0]["stage"], "Compare")

    def test_handle_search_deduplicates_duplicate_search_id(self) -> None:
        callback = FakeCallbackClient()
        store = InMemoryIdempotencyStore()
        orchestrator = Orchestrator(
            OrchestratorDependencies(
                agent_client=FakeAgentClient(),
                callback_client=callback,
                idempotency_store=store,
            )
        )
        payload = {
            "searchID": "s1",
            "sessionID": "sess1",
            "message": "Compare three cabins",
            "userContext": {"userID": "u1"},
        }

        first = orchestrator.handle_search(payload)
        second = orchestrator.handle_search(payload)

        self.assertEqual(first["statusCode"], 202)
        self.assertEqual(second["statusCode"], 202)
        self.assertTrue(second["duplicate"])
        self.assertEqual(len(callback.payloads), 1)


if __name__ == "__main__":
    unittest.main()
