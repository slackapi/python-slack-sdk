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
