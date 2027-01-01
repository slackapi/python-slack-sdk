import re
import unittest
import warnings
from unittest.mock import patch

import slack_sdk.errors as err
from slack_sdk.models.blocks import DividerBlock
from slack_sdk.web.async_client import AsyncWebClient
from tests.helpers import async_test
from tests.slack_sdk.web.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server_async, cleanup_mock_web_api_server_async


class TestAsyncWebClient(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server_async(self, MockHandler)
        self.client = AsyncWebClient(
            token="xoxp-1234",
            base_url=self.thread.server_url,
        )

    def tearDown(self):
        cleanup_mock_web_api_server_async(self)

    pattern_for_language = re.compile("python/(\\S+)", re.IGNORECASE)
    pattern_for_package_identifier = re.compile("slackclient/(\\S+)")

    @async_test
    async def test_api_calls_return_a_future(self):
        self.client.token = "xoxb-api_test"
        resp = await self.client.api_test()
        self.assertEqual(200, resp.status_code)
        self.assertTrue(resp["ok"])

    @async_test
    async def test_requests_can_be_paginated(self):
        self.client.token = "xoxb-users_list_pagination"
        users = []
        async for page in await self.client.users_list(limit=2):
            users = users + page["members"]
        self.assertTrue(len(users) == 4)

    @async_test
    async def test_request_pagination_stops_when_next_cursor_is_missing(self):
        self.client.token = "xoxb-users_list_pagination_1"
        users = []
        async for page in await self.client.users_list(limit=2):
            users = users + page["members"]
        self.assertTrue(len(users) == 2)

    @async_test
    async def test_json_requests_can_be_paginated(self):
        self.client.token = "xoxb-users_list_pagination"
        response = await self.client.slackLists_items_list(list_id="F123", limit=2)
        members = []
        async for page in response:
            members.append(page["members"])
            if len(members) == 3:
                break  # a repeated first page would loop forever
        self.assertEqual(members, [["Bob", "cat"], ["Kevin", "dog"]])
        self.assertEqual(response.req_args["json"], {"list_id": "F123", "limit": 2, "cursor": 1})

    @async_test
    async def test_json_can_only_be_sent_with_post_requests(self):
        with self.assertRaises(err.SlackRequestError):
            await self.client.api_call("fake.method", http_verb="GET", json={})

    @async_test
    async def test_apps_icon_set_requires_file_or_url(self):
        with self.assertRaises(err.SlackRequestError):
            await self.client.apps_icon_set(app_id="A111")

    @async_test
    async def test_slack_api_error_is_raised_on_unsuccessful_responses(self):
        self.client.token = "xoxb-api_test_false"
        with self.assertRaises(err.SlackApiError):
            await self.client.api_test()
        self.client.token = "xoxb-500"
        with self.assertRaises(err.SlackApiError):
            await self.client.api_test()

    @async_test
    async def test_slack_api_rate_limiting_exception_returns_retry_after(self):
        self.client.token = "xoxb-ratelimited"
        try:
            await self.client.api_test()
        except err.SlackApiError as slack_api_error:
            self.assertFalse(slack_api_error.response["ok"])
            self.assertEqual(429, slack_api_error.response.status_code)
            self.assertEqual(1, int(slack_api_error.response.headers["retry-after"]))
            self.assertEqual(1, int(slack_api_error.response.headers["Retry-After"]))

    @async_test
    async def test_the_api_call_files_argument_creates_the_expected_data(self):
        self.client.token = "xoxb-users_setPhoto"
        resp = await self.client.users_setPhoto(image="tests/slack_sdk_fixture/slack_logo.png")
        self.assertEqual(200, resp.status_code)

    @async_test
    async def test_issue_560_bool_in_params_sync(self):
        self.client.token = "xoxb-conversations_list"
        await self.client.conversations_list(exclude_archived=1)  # ok
        await self.client.conversations_list(exclude_archived="true")  # ok
        await self.client.conversations_list(exclude_archived=True)  # ok

    @async_test
    async def test_admin_users_session_invalidate(self):
        self.client.token = "xoxb-coverage"
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            response = await self.client.admin_users_session_invalidate(session_id="12345", user_id="U12345")
        self.assertEqual([], [w for w in warning_list if "team_id" in str(w.message)])
        self.assertEqual({"session_id": "12345", "user_id": "U12345"}, response.req_args["params"])
        with self.assertWarnsRegex(UserWarning, "team_id"):
            response = await self.client.admin_users_session_invalidate(session_id="12345", team_id="T12345")
        self.assertEqual({"session_id": "12345", "team_id": "T12345"}, response.req_args["params"])

    @async_test
    async def test_chat_postMessage_container_id(self):
        self.client.token = "xoxb-coverage"
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            response = await self.client.chat_postMessage(channel="C123", text="hi")
        self.assertEqual([], [w for w in warning_list if "container_id" in str(w.message)])
        self.assertEqual({"channel": "C123", "text": "hi"}, response.req_args["json"])
        with self.assertWarnsRegex(UserWarning, "container_id"):
            response = await self.client.chat_postMessage(channel="C123", text="hi", container_id="C456")
        self.assertEqual({"channel": "C123", "text": "hi", "container_id": "C456"}, response.req_args["json"])

    @async_test
    async def test_issue_690_oauth_v2_access_async(self):
        self.client.token = "xoxb-stale-example"
        resp = await self.client.oauth_v2_access(
            client_id="111.222",
            client_secret="secret",
            code="codeeeeeeeeee",
        )
        self.assertIsNone(resp["error"])
        with self.assertRaises(err.SlackApiError):
            await self.client.oauth_v2_access(
                client_id="999.999",
                client_secret="secret",
                code="codeeeeeeeeee",
            )

    @async_test
    async def test_oauth_v2_access_without_client_secret_async(self):
        self.client.token = "xoxb-stale-example"
        resp = await self.client.oauth_v2_access(client_id="111.222", code="codeeeeeeeeee", code_verifier="secret12345")
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "secret12345", "client_id": "111.222"},
            resp.req_args["data"],
        )
        self.assertNotIn("Authorization", resp.req_args["headers"])

    @async_test
    async def test_oauth_v2_user_access_async(self):
        self.client.token = "xoxb-stale-example"
        resp = await self.client.oauth_v2_user_access(
            client_id="111.222",
            client_secret="secret",
            code="codeeeeeeeeee",
            code_verifier="secret12345",
            redirect_uri="http://example.com",
        )
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "secret12345", "redirect_uri": "http://example.com"},
            resp.req_args["data"],
        )
        with self.assertRaises(err.SlackApiError):
            await self.client.oauth_v2_user_access(
                client_id="999.999",
                client_secret="secret",
                code="codeeeeeeeeee",
            )

    @async_test
    async def test_oauth_v2_exchange_async_sends_secrets_in_the_body(self):
        self.client.token = "xoxb-coverage"
        resp = await self.client.oauth_v2_exchange(client_id="111.222", client_secret="secret", token="xoxb-api_test")
        self.assertEqual({"client_id": "111.222", "client_secret": "secret"}, resp.req_args["data"])
        self.assertFalse(resp.req_args["params"])
        self.assertEqual("Bearer xoxb-api_test", resp.req_args["headers"]["Authorization"])

    @async_test
    async def test_oauth_v2_short_token_rotation_async_sends_secrets_in_the_body(self):
        self.client.token = "xoxb-coverage"
        begin = await self.client.oauth_v2_beginShortTokenRotation(
            client_id="111.222",
            client_secret="secret",
            token="xoxb-api_test",
        )
        self.assertEqual({"client_id": "111.222", "client_secret": "secret"}, begin.req_args["data"])
        self.assertFalse(begin.req_args["params"])
        self.assertEqual("Bearer xoxb-api_test", begin.req_args["headers"]["Authorization"])
        complete = await self.client.oauth_v2_completeShortTokenRotation(
            client_id="111.222",
            client_secret="secret",
            new_token="xoxp-new",
            token="xoxb-api_test",
        )
        self.assertEqual(
            {"client_id": "111.222", "client_secret": "secret", "new_token": "xoxp-new"},
            complete.req_args["data"],
        )
        self.assertFalse(complete.req_args["params"])
        self.assertEqual("Bearer xoxb-api_test", complete.req_args["headers"]["Authorization"])

    @async_test
    async def test_oauth_v2_user_access_without_client_secret_async(self):
        self.client.token = "xoxb-stale-example"
        resp = await self.client.oauth_v2_user_access(client_id="111.222", code="codeeeeeeeeee", code_verifier="secret12345")
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "secret12345", "client_id": "111.222"},
            resp.req_args["data"],
        )
        self.assertNotIn("Authorization", resp.req_args["headers"])

    @async_test
    async def test_issue_690_oauth_access_async(self):
        self.client.token = ""
        resp = await self.client.oauth_access(client_id="111.222", client_secret="secret", code="codeeeeeeeeee")
        self.assertIsNone(resp["error"])
        with self.assertRaises(err.SlackApiError):
            await self.client.oauth_access(client_id="999.999", client_secret="secret", code="codeeeeeeeeee")

    @async_test
    async def test_token_param_async(self):
        with self.assertRaises(err.SlackApiError):
            await self.client.users_list()
        resp = await self.client.users_list(token="xoxb-users_list_pagination")
        self.assertIsNone(resp["error"])
        with self.assertRaises(err.SlackApiError):
            await self.client.users_list()

    @async_test
    async def test_timeout_issue_712_async(self):
        client = AsyncWebClient(
            token="xoxp-1234",
            base_url=self.thread.server_url,
            timeout=1,
        )
        with self.assertRaises(Exception):
            await client.users_list(token="xoxb-timeout")

    @async_test
    async def test_html_response_body_issue_718_async(self):
        try:
            await self.client.users_list(token="xoxb-html_response")
            self.fail("SlackApiError expected here")
        except err.SlackApiError as e:
            self.assertEqual(
                f"The request to the Slack API failed. (url: {self.thread.server_url}/users.list, status: 404)\n"
                "The server responded with: {}",
                str(e),
            )

    @async_test
    async def test_user_agent_customization_issue_769_async(self):
        client = AsyncWebClient(
            base_url=self.thread.server_url,
            token="xoxb-user-agent this_is test",
            user_agent_prefix="this_is",
            user_agent_suffix="test",
        )
        resp = await client.api_test()
        self.assertTrue(resp["ok"])

    @async_test
    async def test_default_team_id(self):
        client = AsyncWebClient(base_url=self.thread.server_url, team_id="T_DEFAULT")
        resp = await client.users_list(token="xoxb-users_list_pagination")
        self.assertIsNone(resp["error"])

    @async_test
    async def test_user_auth_blocks(self):
        self.client.token = "xoxb-api_test"
        client = self.client
        new_message = await client.chat_unfurl(
            channel="C12345",
            ts="1111.2222",
            unfurls={},
            user_auth_blocks=[DividerBlock(), DividerBlock()],
        )
        self.assertIsNone(new_message.get("error"))

    @async_test
    async def test_upload_file_reports_the_response_body(self):
        async def fake_request(**kwargs):
            return {"status_code": 500, "data": "upload failed", "headers": {}}

        with patch("slack_sdk.web.async_base_client._request_with_session", new=fake_request):
            result = await self.client._upload_file(
                url="https://files.slack.com/upload/v1/abc",
                data=b"hello",
                logger=self.client._logger,
                timeout=30,
                proxy=None,
                ssl=None,
            )
        self.assertEqual(500, result.status)
        self.assertEqual("upload failed", result.body)
