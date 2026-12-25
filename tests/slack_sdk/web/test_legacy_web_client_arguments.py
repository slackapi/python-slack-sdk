import asyncio
import unittest
import warnings

from slack_sdk.web.legacy_client import LegacyWebClient
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server
from tests.slack_sdk.web.mock_web_api_handler import MockHandler


class TestLegacyWebClientArguments(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.loop = asyncio.new_event_loop()

    def tearDown(self):
        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        self.loop.close()
        cleanup_mock_web_api_server(self)

    def test_chat_postMessage_container_id(self):
        for options in ({}, {"use_sync_aiohttp": True}, {"run_async": True}):
            with self.subTest(options=options):
                client = LegacyWebClient(token="xoxb-coverage", base_url=self.thread.server_url, loop=self.loop, **options)
                with warnings.catch_warnings(record=True) as warning_list:
                    warnings.simplefilter("always")
                    resp = client.chat_postMessage(channel="C123", text="hi")
                    if asyncio.isfuture(resp):
                        resp = self.loop.run_until_complete(resp)
                self.assertEqual([], [w for w in warning_list if "container_id" in str(w.message)])
                self.assertEqual({"channel": "C123", "text": "hi"}, resp.req_args["json"])
                with self.assertWarnsRegex(UserWarning, "container_id"):
                    resp = client.chat_postMessage(channel="C123", text="hi", container_id="C456")
                if asyncio.isfuture(resp):
                    resp = self.loop.run_until_complete(resp)
                self.assertEqual({"channel": "C123", "text": "hi", "container_id": "C456"}, resp.req_args["json"])
