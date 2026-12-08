import json
import unittest

from deskfleet_mcp.client import (
    ClientConfig,
    ConfigError,
    DeskfleetClient,
    DeskfleetError,
    base_url_from_env,
)


TOKEN = "dot_oat_" + "a" * 16 + "_" + "b" * 64
CALL_ID = "call_" + "c" * 32
SHA = "d" * 40


class ClientTests(unittest.TestCase):
    def client(self, captured, response=None):
        def transport(method, url, headers, body, timeout):
            captured.append((method, url, headers, json.loads(body) if body else None))
            return 200, json.dumps(response or {"call": {"session": {"id": CALL_ID}}})

        return DeskfleetClient(ClientConfig("https://app.deskfleet.dev", TOKEN), transport=transport)

    def test_config_requires_custom_base_opt_in(self):
        with self.assertRaises(ConfigError):
            base_url_from_env({"DESKFLEET_API_BASE": "https://example.test"})
        self.assertEqual(
            base_url_from_env(
                {"DESKFLEET_API_BASE": "https://example.test", "DESKFLEET_ALLOW_CUSTOM_BASE": "1"}
            ),
            "https://example.test",
        )

    def test_config_rejects_non_https_and_bad_token(self):
        with self.assertRaises(ConfigError):
            base_url_from_env({"DESKFLEET_API_BASE": "http://example.test"})
        with self.assertRaises(ConfigError):
            ClientConfig.from_env({"DESKFLEET_TOKEN": "not-a-token"})

    def test_create_unbound_call(self):
        captured = []
        client = self.client(captured)
        result = client.create_call(title="Review", objective="Check it", authorization={"mode": "owner_away"})
        self.assertEqual(result["callUrl"], f"https://app.deskfleet.dev/?view=calls&type=call&id={CALL_ID}")
        method, url, headers, body = captured[0]
        self.assertEqual(method, "POST")
        self.assertEqual(url, "https://app.deskfleet.dev/api/automation/calls")
        self.assertEqual(headers["Authorization"], f"Bearer {TOKEN}")
        self.assertNotIn("repositoryContext", body)

    def test_create_exact_commit_call(self):
        captured = []
        client = self.client(captured)
        client.create_call(
            title="Review",
            objective="Check it",
            repository_context={"pullRequestUrl": "https://github.com/o/r/pull/1", "expectedHeadSha": SHA},
        )
        body = captured[0][3]
        self.assertEqual(body["repositoryContext"]["expectedHeadSha"], SHA)

    def test_rejects_partial_repository_context(self):
        captured = []
        client = self.client(captured)
        with self.assertRaises(DeskfleetError):
            client.create_call(
                title="Review",
                objective="Check it",
                repository_context={"pullRequestUrl": "https://github.com/o/r/pull/1"},
            )

    def test_api_error_is_structured(self):
        captured = []

        def transport(method, url, headers, body, timeout):
            captured.append(method)
            return 403, json.dumps({"error": {"code": "call_forbidden", "message": "Not allowed"}})

        client = DeskfleetClient(ClientConfig("https://app.deskfleet.dev", TOKEN), transport=transport)
        with self.assertRaises(DeskfleetError) as raised:
            client.list_bots()
        self.assertEqual(raised.exception.status, 403)
        self.assertEqual(raised.exception.code, "call_forbidden")


if __name__ == "__main__":
    unittest.main()
