import unittest

from orchestrator.tools.itinerary import build_itinerary
from orchestrator.tools.kb import KBRetrieveTool
from orchestrator.tools.lake_api import QueryLakeApiTool
from orchestrator.tools.search_url import SearchUrlBuilderTool


class FakeKnowledgeBaseClient:
    def retrieve(self, **kwargs):
        return {
            "retrievalResults": [
                {
                    "content": {"text": "Lake George has family-friendly marinas and parks."},
                    "location": {"s3Location": {"uri": "s3://lake-cms-content/cities/lake-george.json"}},
                    "score": 0.91,
                }
            ]
        }


class FakeHttpClient:
    def __init__(self, payload):
        self.payload = payload

    def get(self, url, timeout, headers=None):
        class Response:
            def __init__(self, payload):
                self._payload = payload

            def raise_for_status(self):
                return None

            def json(self):
                return self._payload

        return Response(self.payload)


class DataToolsTest(unittest.TestCase):
    def test_kb_retrieve_returns_source_identifiable_results(self) -> None:
        tool = KBRetrieveTool("kb-123", FakeKnowledgeBaseClient())

        results = tool.retrieve("family lakes", top_k=3)

        self.assertEqual(results[0]["source_uri"], "s3://lake-cms-content/cities/lake-george.json")
        self.assertEqual(results[0]["score"], 0.91)

    def test_search_url_builder_returns_url_and_summary(self) -> None:
        http = FakeHttpClient({"search_url": "https://lake.com/search?city=Austin", "query_summary": "Austin stays"})
        tool = SearchUrlBuilderTool("https://mcp.lake.com/search-url", "secret", http_client=http)

        result = tool.build("lake house near Austin", {"pets": True}, {"userID": "u1"})

        self.assertEqual(result["search_url"], "https://lake.com/search?city=Austin")

    def test_query_lake_api_normalizes_venues(self) -> None:
        http = FakeHttpClient({"venues": [{"id": 1, "name": "Cabin", "lat": 1.0, "lon": 2.0}]})
        tool = QueryLakeApiTool(http_client=http)

        result = tool.query("https://lake.com/search?city=Austin")

        self.assertEqual(result["venues"][0]["id"], "1")
        self.assertEqual(result["venues"][0]["source"], "lake_api")

    def test_build_itinerary_groups_items_and_suggests_accommodations(self) -> None:
        result = build_itinerary(
            [{"id": "a1", "name": "Marina"}, {"id": "a2", "name": "Trail"}],
            {"days": 1},
        )

        self.assertEqual(result["days"][0]["day"], 1)
        self.assertEqual(result["suggested_next_action"], "show_accommodations")


if __name__ == "__main__":
    unittest.main()
