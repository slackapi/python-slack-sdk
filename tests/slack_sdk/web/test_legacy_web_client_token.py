import asyncio
import unittest

from slack_sdk.web.legacy_client import LegacyWebClient
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server
from tests.slack_sdk.web.mock_web_api_handler import MockHandler


class TestLegacyWebClientToken(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.loop = asyncio.new_event_loop()

    def tearDown(self):
        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        self.loop.close()
        cleanup_mock_web_api_server(self)

    def test_oauth_v2_access_without_client_secret(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            with self.subTest(options=options):
                client = LegacyWebClient(
                    token="xoxb-stale-example", base_url=self.thread.server_url, loop=self.loop, **options
                )
                resp = client.oauth_v2_access(client_id="111.222", code="codeeeeeeeeee", code_verifier="secret12345")
                if asyncio.isfuture(resp):
                    resp = self.loop.run_until_complete(resp)
                self.assertIsNone(resp["error"])
                self.assertNotIn("Authorization", resp.req_args["headers"])

    def test_oauth_v2_user_access_without_client_secret(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            with self.subTest(options=options):
                client = LegacyWebClient(
                    token="xoxb-stale-example", base_url=self.thread.server_url, loop=self.loop, **options
                )
                resp = client.oauth_v2_user_access(client_id="111.222", code="codeeeeeeeeee", code_verifier="secret12345")
                if asyncio.isfuture(resp):
                    resp = self.loop.run_until_complete(resp)
                self.assertIsNone(resp["error"])
                self.assertNotIn("Authorization", resp.req_args["headers"])

    def test_oauth_with_client_secret(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            client = LegacyWebClient(token="xoxb-stale-example", base_url=self.thread.server_url, loop=self.loop, **options)
            for method in (
                client.oauth_access,
                client.oauth_v2_access,
                client.oauth_v2_user_access,
                client.openid_connect_token,
            ):
                with self.subTest(options=options, method=method.__name__):
                    resp = method(client_id="111.222", client_secret="secret", code="codeeeeeeeeee")
                    if asyncio.isfuture(resp):
                        resp = self.loop.run_until_complete(resp)
                    self.assertTrue(resp["ok"])
