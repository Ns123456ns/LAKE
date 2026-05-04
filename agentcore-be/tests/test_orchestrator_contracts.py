import unittest

from orchestrator.cache.semantic import build_cache_key, cosine_similarity, deserialize_vector, serialize_vector
from orchestrator.config import OrchestratorSettings
from orchestrator.idempotency import InMemoryIdempotencyStore
from orchestrator.models import ConciergeRequest, ResponseEnvelope, Stage
from orchestrator.persona import infer_persona_label, user_scope_for
from orchestrator.stage_classifier import classify_stage
from orchestrator.tools.registry import tools_for_stage


class OrchestratorContractsTest(unittest.TestCase):
    def test_settings_require_dynamodb_tables(self) -> None:
        with self.assertRaises(ValueError):
            OrchestratorSettings.from_env({})

        settings = OrchestratorSettings.from_env(
            {
                "SEMANTIC_CACHE_TABLE": "concierge-cache-ai-dev",
                "SESSIONS_TABLE": "concierge-sessions-ai-dev",
                "USER_CACHE_TABLE": "concierge-user-cache-ai-dev",
                "IDEMPOTENCY_TABLE": "concierge-idempotency-ai-dev",
                "ENVIRONMENT": "dev",
                "AWS_REGION": "us-east-1",
            }
        )

        self.assertEqual(settings.semantic_cache_table, "concierge-cache-ai-dev")
        self.assertEqual(settings.idempotency_table, "concierge-idempotency-ai-dev")

    def test_request_validation_rejects_missing_fields_and_too_long_message(self) -> None:
        with self.assertRaises(ValueError):
            ConciergeRequest.from_payload({"searchID": "s1"})

        with self.assertRaises(ValueError):
            ConciergeRequest.from_payload(
                {
                    "searchID": "s1",
                    "sessionID": "sess",
                    "message": "x" * 2001,
                    "userContext": {},
                }
            )

    def test_response_validation_enforces_compare_and_reserve_rules(self) -> None:
        with self.assertRaises(ValueError):
            ResponseEnvelope.validate_payload(
                {
                    "searchID": "s1",
                    "stage": "Compare",
                    "persona": "Unknown",
                    "narrative": "Here are two options.",
                    "cards": {"comparison": {"candidates": [{"id": "1"}, {"id": "2"}]}},
                    "next_best_action": "open_pdp",
                    "grounding_citations": [{"claim": "sleeps 8", "source": "MCP:1", "tool": "get_property_details"}],
                    "tool_trace": [],
                    "cache_hit": False,
                }
            )

        with self.assertRaises(ValueError):
            ResponseEnvelope.validate_payload(
                {
                    "searchID": "s1",
                    "stage": "Reserve",
                    "persona": "Unknown",
                    "narrative": "These two are ready.",
                    "cards": {"venues": [{"id": "1"}, {"id": "2"}]},
                    "next_best_action": "book_property",
                    "grounding_citations": [{"claim": "available", "source": "MCP:1", "tool": "get_property_details"}],
                    "tool_trace": [],
                    "cache_hit": False,
                }
            )

    def test_semantic_cache_uses_bucket_key_and_vector_serialization(self) -> None:
        key_a = build_cache_key("user:123", Stage.DISCOVER)
        key_b = build_cache_key("user:123", Stage.COMPARE)

        self.assertNotEqual(key_a, key_b)
        self.assertEqual(deserialize_vector(serialize_vector([1.0, 0.0])), [1.0, 0.0])
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0)

    def test_idempotency_blocks_duplicate_search_id(self) -> None:
        store = InMemoryIdempotencyStore()
        first = store.start("search-1", ttl_seconds=3600)
        second = store.start("search-1", ttl_seconds=3600)

        self.assertTrue(first.started)
        self.assertFalse(second.started)
        self.assertEqual(second.status, "pending")

    def test_stage_classifier_and_tool_gating_follow_playbook(self) -> None:
        self.assertEqual(classify_stage("Can you compare these three cabins?").stage, Stage.COMPARE)
        self.assertEqual(classify_stage("I am ready to book this one").stage, Stage.RESERVE)
        self.assertEqual(classify_stage("Where should we go for a family lake weekend?").stage, Stage.DISCOVER)

        reserve_tools = {tool.name for tool in tools_for_stage(Stage.RESERVE)}
        discover_tools = {tool.name for tool in tools_for_stage(Stage.DISCOVER)}

        self.assertIn("book_property", reserve_tools)
        self.assertNotIn("kb_retrieve", reserve_tools)
        self.assertIn("kb_retrieve", discover_tools)

    def test_persona_scope_and_inference_are_stable(self) -> None:
        self.assertEqual(user_scope_for(user_id="u1", session_id="s1"), "user:u1")
        self.assertEqual(user_scope_for(user_id=None, session_id="s1"), "anon:s1")
        self.assertEqual(infer_persona_label("We need a pet friendly cabin with trails"), "Pet-Friendly")
        self.assertEqual(infer_persona_label("A quiet anniversary weekend"), "Romantic Getaway")


if __name__ == "__main__":
    unittest.main()
