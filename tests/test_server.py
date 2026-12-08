import unittest

from deskfleet_mcp.server import handle_message
from deskfleet_mcp.tools import TOOLS


class FakeClient:
    def list_bots(self):
        return {"bots": [{"runtimeId": "runtime_" + "a" * 32}]}

    def create_call(self, **kwargs):
        self.kwargs = kwargs
        return {"call": {"session": {"id": "call_" + "b" * 32}}, "callUrl": "https://example.test"}


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()

    def test_initialize_has_tools_capability(self):
        result = handle_message(self.client, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(result["result"]["serverInfo"]["name"], "deskfleet-mcp")
        self.assertIn("tools", result["result"]["capabilities"])

    def test_tools_list_is_nonempty(self):
        result = handle_message(self.client, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {tool["name"] for tool in result["result"]["tools"]}
        self.assertIn("deskfleet_create_call", names)
        self.assertEqual(len(names), len(TOOLS))

    def test_tool_call_returns_structured_content(self):
        result = handle_message(
            self.client,
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "deskfleet_list_bots", "arguments": {}},
            },
        )
        self.assertIn("bots", result["result"]["structuredContent"])

    def test_create_call_rejects_half_repository_context(self):
        result = handle_message(
            self.client,
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "deskfleet_create_call",
                    "arguments": {"title": "Review", "objective": "Check", "pullRequestUrl": "https://github.com/o/r/pull/1"},
                },
            },
        )
        self.assertTrue(result["result"]["isError"])
        self.assertEqual(result["result"]["structuredContent"]["error"]["code"], "invalid_call_repository_context")

    def test_unknown_method(self):
        result = handle_message(self.client, {"jsonrpc": "2.0", "id": 5, "method": "nope"})
        self.assertEqual(result["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
