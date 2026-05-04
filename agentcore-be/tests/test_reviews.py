import unittest

from orchestrator.tools.reviews import ReviewsTool, summarize_reviews


class FakeMcpClient:
    def call_tool(self, name, arguments):
        return {
            "structuredContent": {
                "reviews": [
                    {"id": "r1", "rating": 5, "text": "The cabin was clean and the dock was great."},
                    {"id": "r2", "rating": 4, "text": "Kids loved the kayaks and the kitchen was well stocked."},
                ]
            }
        }


class ReviewsTest(unittest.TestCase):
    def test_reviews_tool_normalizes_live_mcp_reviews(self) -> None:
        tool = ReviewsTool(FakeMcpClient())

        result = tool.fetch("p1")

        self.assertEqual(result["reviews"][0]["id"], "r1")
        self.assertEqual(result["reviews"][0]["source"], "mcp_reviews")

    def test_review_summary_cites_existing_review_ids(self) -> None:
        summary = summarize_reviews(
            [
                {"id": "r1", "rating": 5, "text": "Very clean cabin with great amenities."},
                {"id": "r2", "rating": 4, "text": "Wonderful guest experience for kids."},
            ]
        )

        self.assertIn("cleanliness", summary["highlights"])
        self.assertEqual(summary["highlights"]["cleanliness"][0]["source_review_id"], "r1")
        self.assertAlmostEqual(summary["overall_rating"], 4.5)


if __name__ == "__main__":
    unittest.main()
