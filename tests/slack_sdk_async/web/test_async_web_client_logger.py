import asyncio
import logging
import unittest

from slack_sdk.web.async_client import AsyncWebClient
from slack_sdk.web import async_base_client
from tests.helpers import create_copy
from tests.slack_sdk.web.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server_async, cleanup_mock_web_api_server_async


class TestAsyncWebClientLogger(unittest.TestCase):
    test_logger: logging.Logger

    def setUp(self):
        self.test_logger = logging.getLogger("test-logger")
        setup_mock_web_api_server_async(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server_async(self)

    def test_logger_property_returns_default_logger(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        self.assertEqual(client.logger.name, async_base_client.__name__)

    def test_logger_property_returns_custom_logger(self):
        client = AsyncWebClient(
            base_url=self.thread.server_url,
            token="xoxb-api_test",
            logger=self.test_logger,
        )
        self.assertEqual(client.logger, self.test_logger)

    def test_logger_property_has_no_setter(self):
        client = AsyncWebClient(
            base_url=self.thread.server_url,
            token="xoxb-api_test",
        )
        with self.assertRaises(AttributeError):
            client.logger = self.test_logger

    def test_ensure_async_web_client_with_logger_is_copyable(self):
        client = AsyncWebClient(
            base_url=self.thread.server_url,
            token="xoxb-api_test",
            logger=self.test_logger,
        )
        client_copy = create_copy(client)
        self.assertEqual(client.logger, self.test_logger)
        self.assertEqual(client_copy.logger, self.test_logger)

    def test_debug_logs_redact_sensitive_params_and_json_body(self):
        debug_logger = logging.getLogger("test-debug-redact-async")
        debug_logger.setLevel(logging.DEBUG)
        client = AsyncWebClient(
            base_url=self.thread.server_url,
            token="xoxb-api_test",
            logger=debug_logger,
        )

        async def run():
            await client.api_call(
                "api.test",
                params={
                    "client_id": "12345.67890",
                    "client_secret": "super-secret-client-secret",
                    "code": "secret-authorization-code",
                    "external_token_id": "Et12345ABCDE",
                    "token": "xoxb-api_test",
                },
                json={
                    "refresh_token": "xoxe-secret-refresh-token",
                    "assertion": "eyJhbGciOiJSUzI1NiJ9.secret-jwt",
                    "code_verifier": "secret-pkce-verifier",
                    "nested": {"token": "xoxp-secret-nested-token"},
                },
            )

        with self.assertLogs(debug_logger, level=logging.DEBUG) as cm:
            asyncio.run(run())

        request_logs = [line for line in cm.output if "Sending a request" in line]
        self.assertTrue(request_logs)
        log_line = request_logs[0]
        self.assertIn("12345.67890", log_line)
        self.assertIn("'external_token_id': 'Et12345ABCDE'", log_line)
        self.assertNotIn("super-secret-client-secret", log_line)
        self.assertNotIn("secret-authorization-code", log_line)
        self.assertNotIn("xoxb-api_test", log_line)
        self.assertNotIn("xoxp-secret-nested-token", log_line)
        self.assertNotIn("xoxe-secret-refresh-token", log_line)
        self.assertNotIn("eyJhbGciOiJSUzI1NiJ9.secret-jwt", log_line)
        self.assertNotIn("secret-pkce-verifier", log_line)
        self.assertIn("'client_secret': '(redacted)'", log_line)
        self.assertIn("'token': '(redacted)'", log_line)
        self.assertIn("'refresh_token': '(redacted)'", log_line)
        self.assertIn("'assertion': '(redacted)'", log_line)
        self.assertIn("'code_verifier': '(redacted)'", log_line)

    def test_debug_logs_redact_secrets_in_responses(self):
        debug_logger = logging.getLogger("test-debug-redact-response-async")
        debug_logger.setLevel(logging.DEBUG)
        client = AsyncWebClient(
            base_url=self.thread.server_url,
            token="xoxb-redacted_secrets",
            logger=debug_logger,
        )

        async def run():
            await client.oauth_v2_access(
                client_id="111.222",
                client_secret="token_rotation_secret",
                grant_type="refresh_token",
                refresh_token="xoxe-1-zzz",
            )
            await client.api_test()
            await client.apps_connections_open(app_token="xoxb-redacted_secrets")
            await client.rtm_connect()
            await client.rtm_start()

        with self.assertLogs(debug_logger, level=logging.DEBUG) as cm:
            asyncio.run(run())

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
