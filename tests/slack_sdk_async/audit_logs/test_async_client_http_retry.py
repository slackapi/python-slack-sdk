import json
import unittest

from slack_sdk.audit_logs.async_client import AsyncAuditLogsClient
from slack_sdk.http_retry.builtin_async_handlers import AsyncRateLimitErrorRetryHandler, AsyncServerErrorRetryHandler
from tests.helpers import async_test
from tests.slack_sdk.audit_logs.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import (
    assert_received_request_count_async,
    cleanup_mock_web_api_server_async,
    setup_mock_web_api_server_async,
)
from ..my_retry_handler import MyRetryHandler
from ..rate_limited_retry_handler import RateLimitedRetryHandler
from ..error_recording_retry_handler import ErrorRecordingRetryHandler, error_statuses


class TestAsyncAuditLogsClient_HttpRetries(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server_async(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server_async(self)

    @async_test
    async def test_http_retries(self):
        retry_handler = MyRetryHandler(max_retry_count=2)
        client = AsyncAuditLogsClient(
            token="xoxp-remote_disconnected",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[retry_handler],
        )
        try:
            await client.actions()
            self.fail("An exception is expected")
        except Exception as _:
            pass

        self.assertEqual(2, retry_handler.call_count)

    @async_test
    async def test_ratelimited(self):
        client = AsyncAuditLogsClient(
            token="xoxp-ratelimited",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[AsyncRateLimitErrorRetryHandler()],
        )

        response = await client.actions()
        # Just running retries; no assertions for call count so far
        self.assertEqual(429, response.status_code)

    @async_test
    async def test_server_error(self):
        client = AsyncAuditLogsClient(
            token="xoxp-",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[AsyncServerErrorRetryHandler(max_retry_count=1)],
        )

        response = await client.api_call(path="error")
        self.assertEqual(500, response.status_code)
        await assert_received_request_count_async(self, "/error", 2)

    @async_test
    async def test_server_error_passes_the_status_error_to_handlers(self):
        retry_handler = ErrorRecordingRetryHandler()
        client = AsyncAuditLogsClient(
            token="xoxp-",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[retry_handler],
        )

        await client.api_call(path="error")

        self.assertEqual([500], error_statuses(retry_handler.can_retry_errors))
        self.assertEqual([500], error_statuses(retry_handler.prepare_errors))

    @async_test
    async def test_ratelimited_returns_the_last_response_when_retries_run_out(self):
        retry_handler = RateLimitedRetryHandler(max_retry_count=100)
        client = AsyncAuditLogsClient(
            token="xoxp-ratelimited",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[retry_handler],
        )

        response = await client.actions()

        self.assertEqual(429, response.status_code)
        self.assertEqual(100, retry_handler.retry_count)

    @async_test
    async def test_ratelimited_retries_a_malformed_body_without_parsing_it(self):
        client = AsyncAuditLogsClient(
            token="xoxp-ratelimited_malformed",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[RateLimitedRetryHandler(max_retry_count=2)],
        )

        with self.assertRaises(json.JSONDecodeError):
            await client.actions()

        await assert_received_request_count_async(self, "/actions", 3)
