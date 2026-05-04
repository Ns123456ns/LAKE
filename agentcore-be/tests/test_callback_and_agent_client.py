import json
import unittest

from orchestrator.agent_client import AgentCoreClient, extract_agentcore_response
from orchestrator.callback import CallbackClient, build_hmac_signature


class FakeHttpClient:
    def __init__(self):
        self.requests = []

    def post(self, url, content, headers, timeout):
        self.requests.append({"url": url, "content": content, "headers": headers, "timeout": timeout})

        class Response:
            def raise_for_status(self):
                return None

        return Response()


class FakeAgentCoreRuntime:
    def invoke_agent_runtime(self, **kwargs):
        return {"response": {"body": json.dumps({"result": {"ok": True}})}}


class CallbackAndAgentClientTest(unittest.TestCase):
    def test_callback_signs_canonical_json_body(self) -> None:
        signature = build_hmac_signature({"b": 2, "a": 1}, "secret")
        self.assertEqual(signature, build_hmac_signature({"a": 1, "b": 2}, "secret"))

    def test_callback_client_posts_signed_payload(self) -> None:
        http = FakeHttpClient()
        client = CallbackClient("https://callback.example.com", "secret", http_client=http)

        client.send({"searchID": "s1", "stage": "Discover"})

        self.assertEqual(http.requests[0]["url"], "https://callback.example.com")
        self.assertIn("X-Lake-Signature", http.requests[0]["headers"])
        self.assertEqual(http.requests[0]["headers"]["Content-Type"], "application/json")

    def test_agentcore_client_extracts_json_body(self) -> None:
        runtime = FakeAgentCoreRuntime()
        client = AgentCoreClient(runtime_arn="arn:runtime", runtime_client=runtime)

        response = client.invoke({"prompt": "hello"})

        self.assertEqual(response, {"ok": True})

    def test_extract_agentcore_response_accepts_direct_result(self) -> None:
        self.assertEqual(extract_agentcore_response({"result": {"ok": True}}), {"ok": True})


if __name__ == "__main__":
    unittest.main()
