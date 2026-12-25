import logging
import unittest

from slack_sdk.web.legacy_client import LegacyWebClient
from tests.mock_web_api_server import cleanup_mock_web_api_server, setup_mock_web_api_server
from tests.slack_sdk.web.mock_web_api_handler import MockHandler


class TestLegacyWebClientLogger(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server(self)

    def test_debug_logs_redact_sensitive_params_and_json_body(self):
        client = LegacyWebClient(base_url=self.thread.server_url, token="xoxb-api_test")

        with self.assertLogs("slack_sdk.web.legacy_base_client", level=logging.DEBUG) as cm:
            client.api_call(
                "api.test",
                params={
                    "client_id": "12345.67890",
                    "client_secret": "super-secret-client-secret",
                    "code": "secret-authorization-code",
                    "external_token_id": "Et12345ABCDE",
                },
                json={"refresh_token": "xoxe-secret-refresh-token"},
            )

        log_line = next(line for line in cm.output if "Sending a request" in line)
        self.assertIn("12345.67890", log_line)
        self.assertIn("'external_token_id': 'Et12345ABCDE'", log_line)
        self.assertNotIn("super-secret-client-secret", log_line)
        self.assertNotIn("secret-authorization-code", log_line)
        self.assertNotIn("xoxe-secret-refresh-token", log_line)
        self.assertIn("'client_secret': '(redacted)'", log_line)
        self.assertIn("'code': '(redacted)'", log_line)
        self.assertIn("'refresh_token': '(redacted)'", log_line)

    def test_debug_logs_redact_secrets_in_responses(self):
        client = LegacyWebClient(base_url=self.thread.server_url, token="xoxb-redacted_secrets")

        with self.assertLogs("slack_sdk.web.legacy_slack_response", level=logging.DEBUG) as cm:
            client.oauth_v2_access(
                client_id="111.222",
                client_secret="token_rotation_secret",
                grant_type="refresh_token",
                refresh_token="xoxe-1-zzz",
            )
            client.api_test()
            client.apps_connections_open(app_token="xoxb-redacted_secrets")
            client.rtm_connect()
            client.rtm_start()

        response_logs = [line for line in cm.output if "Received the following response" in line]
        self.assertEqual(len(response_logs), 5)
        rotation_log, api_test_log, connections_open_log, rtm_connect_log, rtm_start_log = response_logs
        for secret in ["xoxe.xoxb-1-yyy", "xoxe-1-yyy", "xoxe.xoxp-1-xxx", "xoxe-1-xxx"]:
            self.assertNotIn(secret, rotation_log)
        self.assertIn("'token_type': 'bot'", rotation_log)
        self.assertIn("UB111", rotation_log)
        for secret in [
            "secret-webhook-path",
            "secret-client-secret",
            "secret-verification-token",
            "secret-signing-secret",
            "secret-trigger-webhook",
            "secret-listed-trigger-webhook",
        ]:
            self.assertNotIn(secret, api_test_log)
            self.assertNotIn(secret, connections_open_log)
        self.assertIn("111.222", api_test_log)
        self.assertIn("#général", api_test_log)
        self.assertIn("https://example.slack.com/services/B111", api_test_log)
        self.assertIn("Ft111", api_test_log)
        self.assertIn("Ft222", api_test_log)
        self.assertIn("secret-ticket", api_test_log)
        self.assertNotIn("secret-ticket", connections_open_log)
        self.assertNotIn("secret-ticket", rtm_connect_log)
        self.assertNotIn("secret-ticket", rtm_start_log)
