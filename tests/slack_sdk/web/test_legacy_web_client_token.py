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

    def test_oauth_v2_user_access_without_client_secret(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            for token in (None, "xoxb-api_test"):
                client = LegacyWebClient(token=token, base_url=self.thread.server_url, loop=self.loop, **options)
                for params in (
                    {"code": "codeeeeeeeeee", "code_verifier": "secret12345"},
                    {"grant_type": "refresh_token", "refresh_token": "xoxe-1-abcdefg"},
                ):
                    with self.subTest(options=options, token=token, params=params):
                        resp = client.oauth_v2_user_access(client_id="111.222", **params)
                        if asyncio.isfuture(resp):
                            resp = self.loop.run_until_complete(resp)
                        self.assertIsNone(resp["error"])
                        body = resp.req_args.get("data") or resp.req_args.get("params")
                        self.assertEqual({"client_id": "111.222", **params}, body)
                        self.assertNotIn("Authorization", resp.req_args["headers"])
                        self.assertEqual(token, client.token)

    def test_api_call_without_client_token_preserves_explicit_auth(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            client = LegacyWebClient(token="xoxb-api_test", base_url=self.thread.server_url, loop=self.loop, **options)
            for request in (
                {"params": {"token": "xoxb-api_test"}},
                {"json": {"token": "xoxb-api_test"}},
                {"headers": {"Authorization": "Bearer xoxb-api_test"}},
            ):
                with self.subTest(options=options, request=request):
                    resp = client.api_call("api.test", include_client_token=False, **request)
                    if asyncio.isfuture(resp):
                        resp = self.loop.run_until_complete(resp)
                    self.assertTrue(resp["ok"])
                    self.assertEqual("Bearer xoxb-api_test", resp.req_args["headers"]["Authorization"])
            for method in (client.oauth_v2_access, client.oauth_v2_user_access):
                resp = method(client_id="111.222", client_secret="secret", code="codeeeeeeeeee")
                if asyncio.isfuture(resp):
                    resp = self.loop.run_until_complete(resp)
                self.assertTrue(resp["ok"])
                self.assertEqual("xoxb-api_test", client.token)
            resp = client.api_test()
            if asyncio.isfuture(resp):
                resp = self.loop.run_until_complete(resp)
            self.assertTrue(resp["ok"])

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
                body = resp.req_args.get("data") or resp.req_args.get("params")
                self.assertEqual({"client_id": "111.222", "code": "codeeeeeeeeee", "code_verifier": "secret12345"}, body)
                self.assertNotIn("Authorization", resp.req_args["headers"])
                self.assertEqual("xoxb-stale-example", client.token)
