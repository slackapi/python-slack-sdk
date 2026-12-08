import os
import unittest

from slack_sdk.web import WebClient
from tests.slack_sdk.web.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server


class TestWebClientRtmStartDeprecation(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.skip_deprecation = os.environ.pop("SLACKCLIENT_SKIP_DEPRECATION", None)

    def tearDown(self):
        if self.skip_deprecation is not None:
            os.environ["SLACKCLIENT_SKIP_DEPRECATION"] = self.skip_deprecation
        cleanup_mock_web_api_server(self)

    def test_rtm_start_deprecation(self):
        client = WebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "rtm.start is deprecated. Please use rtm.connect instead."):
            client.rtm_start()
