import asyncio
import unittest
import warnings

from slack_sdk.web.legacy_client import LegacyWebClient
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server
from tests.slack_sdk.web.mock_web_api_handler import MockHandler


class TestLegacyWebClientAdmin(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.loop = asyncio.new_event_loop()

    def tearDown(self):
        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        self.loop.close()
        cleanup_mock_web_api_server(self)

    def test_admin_users_session_invalidate(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            with self.subTest(options=options):
                client = LegacyWebClient(token="xoxb-coverage", base_url=self.thread.server_url, loop=self.loop, **options)
                with warnings.catch_warnings(record=True) as warning_list:
                    warnings.simplefilter("always")
                    resp = client.admin_users_session_invalidate(session_id="12345", user_id="U12345")
                    if asyncio.isfuture(resp):
                        resp = self.loop.run_until_complete(resp)
                self.assertEqual([], [w for w in warning_list if "team_id" in str(w.message)])
                self.assertEqual({"session_id": "12345", "user_id": "U12345"}, resp.req_args["params"])
                with self.assertWarnsRegex(UserWarning, "team_id"):
                    resp = client.admin_users_session_invalidate(session_id="12345", team_id="T12345")
                if asyncio.isfuture(resp):
                    resp = self.loop.run_until_complete(resp)
                self.assertEqual({"session_id": "12345", "team_id": "T12345"}, resp.req_args["params"])
