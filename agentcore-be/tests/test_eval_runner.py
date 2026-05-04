import unittest

from eval.runner import score_item


class EvalRunnerTest(unittest.TestCase):
    def test_score_item_requires_grounding_and_required_substrings(self) -> None:
        item = {"must_contain": ["lake"], "forbidden_venue_ids": ["bad-id"]}
        response = {
            "narrative": "A lake trip works well here.",
            "grounding_citations": [{"claim": "lake", "source": "KB:1", "tool": "kb_retrieve"}],
            "cards": {"venues": [{"id": "good-id"}]},
        }

        self.assertTrue(score_item(item, response)["passed"])

    def test_score_item_fails_hallucinated_venue_id(self) -> None:
        item = {"must_contain": [], "forbidden_venue_ids": ["bad-id"]}
        response = {
            "narrative": "Here is a stay.",
            "grounding_citations": [{"claim": "stay", "source": "MCP:1", "tool": "search_properties"}],
            "cards": {"venues": [{"id": "bad-id"}]},
        }

        self.assertFalse(score_item(item, response)["passed"])


if __name__ == "__main__":
    unittest.main()
