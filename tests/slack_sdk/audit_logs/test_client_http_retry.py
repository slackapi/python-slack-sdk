import unittest

from slack_sdk.audit_logs import AuditLogsClient
from slack_sdk.http_retry import RateLimitErrorRetryHandler
from tests.slack_sdk.audit_logs.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server
from ..my_retry_handler import MyRetryHandler


class TestAuditLogsClient_HttpRetries(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server(self)

    def test_retries(self):
        retry_handler = MyRetryHandler(max_retry_count=2)
        client = AuditLogsClient(
            token="xoxp-remote_disconnected",
            base_url=f"{self.thread.server_url}/",
            retry_handlers=[retry_handler],
        )
        try:
            client.actions()
            self.fail("An exception is expected")
        except Exception as _:
            pass

        self.assertEqual(2, retry_handler.call_count)

    def test_ratelimited(self):
        client = AuditLogsClient(
            token="xoxp-ratelimited",
            base_url=f"{self.thread.server_url}/",
        )
        client.retry_handlers.append(RateLimitErrorRetryHandler())

        response = client.actions()
        # Just running retries; no assertions for call count so far
        self.assertEqual(429, response.status_code)
