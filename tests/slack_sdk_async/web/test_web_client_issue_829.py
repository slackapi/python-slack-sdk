import unittest

import slack_sdk.errors as err
from slack_sdk.web.async_client import AsyncWebClient
from tests.helpers import async_test
from tests.slack_sdk.web.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server_async, cleanup_mock_web_api_server_async


class TestWebClient_Issue_829(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server_async(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server_async(self)

    @async_test
    async def test_html_response_body_issue_829_async(self):
        client = AsyncWebClient(base_url=self.thread.server_url)
        try:
            await client.users_list(token="xoxb-error_html_response")
            self.fail("SlackApiError expected here")
        except err.SlackApiError as e:
            self.assertEqual(
                f"The request to the Slack API failed. (url: {self.thread.server_url}/users.list, status: 503)\n"
                "The server responded with: {}",
                str(e),
            )
