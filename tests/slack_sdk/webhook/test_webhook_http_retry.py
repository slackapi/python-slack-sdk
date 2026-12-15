import logging
import unittest

from slack_sdk.http_retry import RateLimitErrorRetryHandler
from slack_sdk.webhook import WebhookClient
from tests.slack_sdk.webhook.mock_web_api_server import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server
from ..my_retry_handler import MyRetryHandler


class TestWebhook_HttpRetries(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server(self)

    def test_send(self):
        retry_handler = MyRetryHandler(max_retry_count=2)
        client = WebhookClient(
            f"{self.thread.server_url}/remote_disconnected",
            retry_handlers=[retry_handler],
        )
        try:
            client.send(text="hello!")
            self.fail("An exception is expected")
        except Exception as _:
            pass

        self.assertEqual(2, retry_handler.call_count)

    def test_ratelimited(self):
        client = WebhookClient(f"{self.thread.server_url}/ratelimited")
        client.retry_handlers.append(RateLimitErrorRetryHandler())
        response = client.send(text="hello!")
        # Just running retries; no assertions for call count so far
        self.assertEqual(429, response.status_code)

    def test_logs_redact_the_url_path(self):
        logger = logging.getLogger("test-webhook-redact-url")
        logger.setLevel(logging.DEBUG)
        client = WebhookClient(
            f"{self.thread.server_url}/remote_disconnected",
            retry_handlers=[MyRetryHandler(max_retry_count=1)],
            logger=logger,
        )
        with self.assertLogs(logger, level=logging.DEBUG) as cm:
            with self.assertRaises(Exception):
                client.send(text="hello!")

        redacted_url = f"{self.thread.server_url}/(redacted)"
        self.assertTrue(any(f"Sending a request - url: {redacted_url}," in line for line in cm.output))
        self.assertTrue(any(f"Going to retry the same request: POST {redacted_url}" in line for line in cm.output))
        self.assertFalse(any("remote_disconnected" in line for line in cm.output))

    def test_logs_redact_the_url_path_on_ratelimited_retries(self):
        logger = logging.getLogger("test-webhook-redact-url-ratelimited")
        logger.setLevel(logging.DEBUG)
        client = WebhookClient(
            f"{self.thread.server_url}/ratelimited",
            retry_handlers=[RateLimitErrorRetryHandler()],
            logger=logger,
        )
        with self.assertLogs(logger, level=logging.DEBUG) as cm:
            response = client.send(text="hello!")

        self.assertEqual(429, response.status_code)
        redacted_url = f"{self.thread.server_url}/(redacted)"
        retry_found = f"A retry handler found: RateLimitErrorRetryHandler for POST {redacted_url}"
        self.assertTrue(any(retry_found in line for line in cm.output))
        self.assertTrue(any(f"Going to retry the same request: POST {redacted_url}" in line for line in cm.output))
        self.assertFalse(any("/ratelimited" in line for line in cm.output))

    def test_logs_redact_the_url_path_in_errors(self):
        logger = logging.getLogger("test-webhook-redact-url-errors")
        logger.setLevel(logging.DEBUG)
        client = WebhookClient(f"{self.thread.server_url}/services/T000/B000/secret path", logger=logger)
        with self.assertLogs(logger, level=logging.DEBUG) as cm:
            with self.assertRaises(Exception):
                client.send(text="hello!")

        self.assertTrue(any("Failed to send a request to Slack API server" in line for line in cm.output))
        self.assertFalse(any("secret path" in line for line in cm.output))
