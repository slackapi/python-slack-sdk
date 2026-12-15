import logging
import unittest

from slack_sdk.http_retry.builtin_async_handlers import AsyncRateLimitErrorRetryHandler, AsyncServerErrorRetryHandler
from slack_sdk.webhook.async_client import AsyncWebhookClient
from tests.helpers import async_test
from tests.slack_sdk.webhook.mock_web_api_server import MockHandler
from tests.mock_web_api_server import (
    assert_received_request_count_async,
    cleanup_mock_web_api_server_async,
    setup_mock_web_api_server_async,
)
from ..my_retry_handler import MyRetryHandler
from ..rate_limited_retry_handler import RateLimitedRetryHandler
from ..error_recording_retry_handler import ErrorRecordingRetryHandler, error_statuses


class TestAsyncWebhook_HttpRetries(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server_async(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server_async(self)

    @async_test
    async def test_send(self):
        retry_handler = MyRetryHandler(max_retry_count=2)
        client = AsyncWebhookClient(
            f"{self.thread.server_url}/remote_disconnected",
            retry_handlers=[retry_handler],
        )
        try:
            await client.send(text="hello!")
            self.fail("An exception is expected")
        except Exception as _:
            pass

        self.assertEqual(2, retry_handler.call_count)

    @async_test
    async def test_ratelimited(self):
        client = AsyncWebhookClient(
            f"{self.thread.server_url}/ratelimited",
            retry_handlers=[AsyncRateLimitErrorRetryHandler()],
        )
        response = await client.send(text="hello!")
        # Just running retries; no assertions for call count so far
        self.assertEqual(429, response.status_code)

    @async_test
    async def test_server_error(self):
        client = AsyncWebhookClient(
            f"{self.thread.server_url}/error",
            retry_handlers=[AsyncServerErrorRetryHandler(max_retry_count=1)],
        )

        response = await client.send(text="hello!")
        self.assertEqual(500, response.status_code)
        await assert_received_request_count_async(self, "/error", 2)

    @async_test
    async def test_server_error_passes_the_status_error_to_handlers(self):
        retry_handler = ErrorRecordingRetryHandler()
        client = AsyncWebhookClient(
            f"{self.thread.server_url}/error",
            retry_handlers=[retry_handler],
        )

        await client.send(text="hello!")

        self.assertEqual([500], error_statuses(retry_handler.can_retry_errors))
        self.assertEqual([500], error_statuses(retry_handler.prepare_errors))

    @async_test
    async def test_ratelimited_returns_the_last_response_when_retries_run_out(self):
        retry_handler = RateLimitedRetryHandler(max_retry_count=100)
        client = AsyncWebhookClient(
            f"{self.thread.server_url}/ratelimited",
            retry_handlers=[retry_handler],
        )

        response = await client.send(text="hello!")

        self.assertEqual(429, response.status_code)
        self.assertEqual(100, retry_handler.retry_count)

    @async_test
    async def test_logs_redact_the_url_path(self):
        logger = logging.getLogger("test-async-webhook-redact-url")
        logger.setLevel(logging.DEBUG)
        client = AsyncWebhookClient(
            f"{self.thread.server_url}/remote_disconnected",
            retry_handlers=[MyRetryHandler(max_retry_count=1)],
            logger=logger,
        )
        with self.assertLogs(logger, level=logging.DEBUG) as cm:
            with self.assertRaises(Exception):
                await client.send(text="hello!")

        redacted_url = f"{self.thread.server_url}/(redacted)"
        self.assertTrue(any(f"Sending a request - url: {redacted_url}," in line for line in cm.output))
        self.assertTrue(any(f"Going to retry the same request: POST {redacted_url}" in line for line in cm.output))
        self.assertFalse(any("remote_disconnected" in line for line in cm.output))
