import json
import re
import socket
import unittest
import time
import warnings
from unittest.mock import MagicMock, patch

import slack_sdk.errors as err
from slack_sdk import WebClient
from slack_sdk.models.blocks import DividerBlock, RichTextBlock
from slack_sdk.models.metadata import Metadata
from tests.slack_sdk.web.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server


class TestWebClient(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.client = WebClient(
            token="xoxb-api_test",
            base_url=self.thread.server_url,
        )

    def tearDown(self):
        cleanup_mock_web_api_server(self)

    pattern_for_language = re.compile("python/(\\S+)", re.IGNORECASE)
    pattern_for_package_identifier = re.compile("slackclient/(\\S+)")

    def test_subsequent_requests_with_a_session_succeeds(self):
        resp = self.client.api_test()
        assert resp["ok"]
        resp = self.client.api_test()
        assert resp["ok"]

    def test_api_calls_include_user_agent(self):
        self.client.token = "xoxb-api_test"
        resp = self.client.api_test()
        self.assertEqual(200, resp.status_code)

    def test_builtin_api_methods_send_json(self):
        self.client.token = "xoxb-api_test"
        resp = self.client.api_test(msg="bye")
        self.assertEqual(200, resp.status_code)
        self.assertEqual("bye", resp["args"]["msg"])

    def test_requests_can_be_paginated(self):
        self.client.token = "xoxb-users_list_pagination"
        users = []
        for page in self.client.users_list(limit=2):
            users = users + page["members"]
        self.assertTrue(len(users) == 4)

    def test_response_can_be_paginated_multiple_times(self):
        self.client.token = "xoxb-conversations_list_pagination"
        # This test suite verifies the changes in #521 work as expected
        response = self.client.conversations_list(limit=1)
        ids = []
        for page in response:
            ids.append(page["channels"][0]["id"])
        self.assertEqual(ids, ["C1", "C2", "C3"])

        # The second iteration starting with page 2
        # (page1 is already cached in `response`)
        self.client.token = "xoxb-conversations_list_pagination2"
        ids = []
        for page in response:
            ids.append(page["channels"][0]["id"])
        self.assertEqual(ids, ["C1", "C2", "C3"])

    def test_request_pagination_stops_when_next_cursor_is_missing(self):
        self.client.token = "xoxb-users_list_pagination_1"
        users = []
        for page in self.client.users_list(limit=2):
            users = users + page["members"]
        self.assertTrue(len(users) == 2)

    def test_json_can_only_be_sent_with_post_requests(self):
        with self.assertRaises(err.SlackRequestError):
            self.client.api_call("fake.method", http_verb="GET", json={})

    def test_apps_icon_set_requires_file_or_url(self):
        with self.assertRaises(err.SlackRequestError):
            self.client.apps_icon_set(app_id="A111")

    def test_slack_api_error_is_raised_on_unsuccessful_responses(self):
        self.client.token = "xoxb-api_test_false"
        with self.assertRaises(err.SlackApiError):
            self.client.api_test()
        self.client.token = "xoxb-500"
        with self.assertRaises(err.SlackApiError):
            self.client.api_test()

    def test_slack_api_rate_limiting_exception_returns_retry_after(self):
        self.client.token = "xoxb-ratelimited"
        try:
            self.client.api_test()
        except err.SlackApiError as slack_api_error:
            self.assertFalse(slack_api_error.response["ok"])
            self.assertEqual(429, slack_api_error.response.status_code)
            self.assertEqual(1, int(slack_api_error.response.headers["retry-after"]))
            self.assertEqual(1, int(slack_api_error.response.headers["Retry-After"]))

    def test_the_api_call_files_argument_creates_the_expected_data(self):
        self.client.token = "xoxb-users_setPhoto"
        resp = self.client.users_setPhoto(image="tests/slack_sdk_fixture/slack_logo.png")
        self.assertEqual(200, resp.status_code)

    def test_issue_560_bool_in_params_sync(self):
        self.client.token = "xoxb-conversations_list"
        self.client.conversations_list(exclude_archived=1)  # ok
        self.client.conversations_list(exclude_archived="true")  # ok
        self.client.conversations_list(exclude_archived=True)  # ok

    def test_admin_analytics_channels_activity(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_analytics_channels_activity()
        self.assertEqual({}, response.req_args["params"])
        for channel_ids in [["C123", "C234"], "C123,C234"]:
            response = self.client.admin_analytics_channels_activity(date="2026-09-30", channel_ids=channel_ids)
            self.assertEqual({"date": "2026-09-30", "channel_ids": "C123,C234"}, response.req_args["params"])

    def test_admin_analytics_channels_metadata(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_analytics_channels_metadata()
        self.assertEqual({}, response.req_args["params"])
        response = self.client.admin_analytics_channels_metadata(team_id="T123", privacy="all", query="launch", limit=100)
        self.assertEqual({"team_id": "T123", "privacy": "all", "query": "launch", "limit": 100}, response.req_args["params"])

    def test_admin_analytics_members_activity(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_analytics_members_activity()
        self.assertEqual({}, response.req_args["params"])
        for member_types, user_ids in [
            (["regular_members", "org_admins"], ["U111", "U222"]),
            ("regular_members,org_admins", "U111,U222"),
        ]:
            response = self.client.admin_analytics_members_activity(
                date="2026-09-30", member_types=member_types, user_ids=user_ids
            )
            self.assertEqual(
                {"date": "2026-09-30", "member_types": "regular_members,org_admins", "user_ids": "U111,U222"},
                response.req_args["params"],
            )

    def test_admin_analytics_messages_activity(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_analytics_messages_activity(channel="C0123456789")
        self.assertEqual({"channel": "C0123456789"}, response.req_args["params"])
        response = self.client.admin_analytics_messages_activity(
            channel="C0123456789",
            oldest_ts="1765000000.000000",
            latest_ts="1765600000.000000",
            limit=100,
        )
        self.assertEqual(
            {
                "channel": "C0123456789",
                "oldest_ts": "1765000000.000000",
                "latest_ts": "1765600000.000000",
                "limit": 100,
            },
            response.req_args["params"],
        )

    def test_admin_analytics_messages_metadata(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_analytics_messages_metadata(channel="C0123456789")
        self.assertEqual({"channel": "C0123456789"}, response.req_args["params"])
        response = self.client.admin_analytics_messages_metadata(
            channel="C0123456789",
            oldest_ts="1765000000.000000",
            latest_ts="1765600000.000000",
        )
        self.assertEqual(
            {
                "channel": "C0123456789",
                "oldest_ts": "1765000000.000000",
                "latest_ts": "1765600000.000000",
            },
            response.req_args["params"],
        )

    def test_admin_analytics_messages_activity(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_analytics_messages_activity(channel="C0123456789")
        self.assertEqual({"channel": "C0123456789"}, response.req_args["params"])
        response = self.client.admin_analytics_messages_activity(
            channel="C0123456789",
            oldest_ts="1765000000.000000",
            latest_ts="1765600000.000000",
            limit=100,
        )
        self.assertEqual(
            {
                "channel": "C0123456789",
                "oldest_ts": "1765000000.000000",
                "latest_ts": "1765600000.000000",
                "limit": 100,
            },
            response.req_args["params"],
        )

    def test_admin_apps_approve_scopes(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_apps_approve(app_id="A123")
        self.assertEqual({"app_id": "A123"}, response.req_args["params"])
        for bot_scopes, user_scopes in [
            (["emoji:read", "pins:read"], ["users:read"]),
            ("emoji:read,pins:read", "users:read"),
        ]:
            response = self.client.admin_apps_approve(app_id="A123", bot_scopes=bot_scopes, user_scopes=user_scopes)
            self.assertEqual(
                {"app_id": "A123", "bot_scopes": "emoji:read,pins:read", "user_scopes": "users:read"},
                response.req_args["params"],
            )

    def test_admin_apps_config_lookup_rich_link_preview_types(self):
        self.client.token = "xoxb-coverage"
        for rich_link_preview_types in [["limited_details", "no_preview"], "limited_details,no_preview"]:
            response = self.client.admin_apps_config_lookup(app_ids="A123", rich_link_preview_types=rich_link_preview_types)
            self.assertEqual(
                {"app_ids": "A123", "rich_link_preview_types": "limited_details,no_preview"},
                response.req_args["params"],
            )

    def test_admin_audit_anomaly_allow_updateItem(self):
        self.client.token = "xoxb-coverage"
        for trusted_cidr, trusted_asns in [
            (["8.8.8.8/24", "8.8.4.4/22"], [34245, 8530]),
            ('["8.8.8.8/24", "8.8.4.4/22"]', "[34245, 8530]"),
        ]:
            response = self.client.admin_audit_anomaly_allow_updateItem(trusted_cidr=trusted_cidr, trusted_asns=trusted_asns)
            self.assertEqual(
                {"trusted_cidr": '["8.8.8.8/24", "8.8.4.4/22"]', "trusted_asns": "[34245, 8530]"},
                response.req_args["params"],
            )

    def test_admin_conversations_bulkSetExcludeFromSlackAi(self):
        self.client.token = "xoxb-coverage"
        for channel_ids in [["C123", "C234"], "C123,C234"]:
            response = self.client.admin_conversations_bulkSetExcludeFromSlackAi(channel_ids=channel_ids, exclude=True)
            self.assertEqual({"exclude": "1", "channel_ids": "C123,C234"}, response.req_args["params"])

    def test_admin_conversations_search_connected_team_ids(self):
        self.client.token = "xoxb-coverage"
        for connected_team_ids in [["T123", "T234"], "T123,T234"]:
            response = self.client.admin_conversations_search(connected_team_ids=connected_team_ids)
            self.assertEqual({"connected_team_ids": "T123,T234"}, response.req_args["params"])

    def test_admin_usergroups_create(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_usergroups_create(name="Marketing Team")
        self.assertEqual({"name": "Marketing Team"}, response.req_args["params"])
        response = self.client.admin_usergroups_create(
            name="Marketing Team",
            handle="marketing-team",
            purpose="Marketing gurus, PR experts and product advocates.",
            is_visible=True,
        )
        self.assertEqual(
            {
                "name": "Marketing Team",
                "handle": "marketing-team",
                "purpose": "Marketing gurus, PR experts and product advocates.",
                "is_visible": "1",
            },
            response.req_args["params"],
        )

    def test_admin_workflows_search_step_function_ids(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_workflows_search()
        self.assertEqual({}, response.req_args["params"])
        for step_function_ids in [["Fn123", "Fn234"], "Fn123,Fn234"]:
            response = self.client.admin_workflows_search(step_function_ids=step_function_ids)
            self.assertEqual({"step_function_ids": "Fn123,Fn234"}, response.req_args["params"])

    def test_admin_usergroups_addUsers(self):
        self.client.token = "xoxb-coverage"
        for users in [["U1111AAA111", "U222BBB222"], "U1111AAA111,U222BBB222"]:
            response = self.client.admin_usergroups_addUsers(id="S0123ABC456", users=users)
            self.assertEqual({"id": "S0123ABC456", "users": "U1111AAA111,U222BBB222"}, response.req_args["params"])

    def test_admin_usergroups_create(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_usergroups_create(name="Marketing Team")
        self.assertEqual({"name": "Marketing Team"}, response.req_args["params"])
        response = self.client.admin_usergroups_create(
            name="Marketing Team",
            handle="marketing-team",
            purpose="Marketing gurus, PR experts and product advocates.",
            is_visible=True,
        )
        self.assertEqual(
            {
                "name": "Marketing Team",
                "handle": "marketing-team",
                "purpose": "Marketing gurus, PR experts and product advocates.",
                "is_visible": "1",
            },
            response.req_args["params"],
        )

    def test_admin_usergroups_fetch(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_usergroups_fetch(id="S0604QSJC")
        self.assertEqual({"id": "S0604QSJC"}, response.req_args["params"])

    def test_admin_usergroups_removeTeams(self):
        self.client.token = "xoxb-coverage"
        for team_ids in [["T12345678", "T98765432"], "T12345678,T98765432"]:
            response = self.client.admin_usergroups_removeTeams(usergroup_id="S12345678", team_ids=team_ids)
            self.assertEqual(
                {"usergroup_id": "S12345678", "team_ids": "T12345678,T98765432"},
                response.req_args["params"],
            )

    def test_admin_usergroups_removeUsers(self):
        self.client.token = "xoxb-coverage"
        for users in [["U060R4BJ4", "U060RNRCZ"], "U060R4BJ4,U060RNRCZ"]:
            response = self.client.admin_usergroups_removeUsers(id="S0604QSJC", users=users)
            self.assertEqual({"id": "S0604QSJC", "users": "U060R4BJ4,U060RNRCZ"}, response.req_args["params"])

    def test_admin_usergroups_update(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_usergroups_update(id="S0604QSJC")
        self.assertEqual({"id": "S0604QSJC"}, response.req_args["params"])
        response = self.client.admin_usergroups_update(
            id="S0604QSJC",
            name="Marketing Team",
            handle="marketing-team",
            description="Marketing gurus, PR experts and product advocates.",
            is_visible=False,
        )
        self.assertEqual(
            {
                "id": "S0604QSJC",
                "name": "Marketing Team",
                "handle": "marketing-team",
                "description": "Marketing gurus, PR experts and product advocates.",
                "is_visible": "0",
            },
            response.req_args["params"],
        )

    def test_admin_usergroups_uploadUsers(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_usergroups_uploadUsers(id="S0604QSJC", file=b"U060R4BJ4,user@example.com\n")
        self.assertEqual({"file": b"U060R4BJ4,user@example.com\n"}, response.req_args["files"])
        self.assertEqual("S0604QSJC", response.req_args["data"]["id"])
        response = self.client.admin_usergroups_uploadUsers(id="S0604QSJC")
        self.assertEqual({"id": "S0604QSJC"}, response.req_args["params"])

    def test_admin_users_access_pause(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_users_access_pause(user_ids=["W123", "W234"])
        self.assertEqual({"user_ids": "W123,W234"}, response.req_args["params"])
        response = self.client.admin_users_access_pause(user_ids="W123,W234", reason="Seasonal leave")
        self.assertEqual({"user_ids": "W123,W234", "reason": "Seasonal leave"}, response.req_args["params"])

    def test_admin_users_access_resume(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_users_access_resume(user_ids=["W123", "W234"])
        self.assertEqual({"user_ids": "W123,W234"}, response.req_args["params"])
        response = self.client.admin_users_access_resume(user_ids="W123,W234", reason="Back from leave")
        self.assertEqual({"user_ids": "W123,W234", "reason": "Back from leave"}, response.req_args["params"])

    def test_admin_users_deactivate(self):
        self.client.token = "xoxb-coverage"
        response = self.client.admin_users_deactivate(user_id="W12345678")
        self.assertEqual({"user_id": "W12345678"}, response.req_args["params"])

    def test_admin_users_session_invalidate(self):
        self.client.token = "xoxb-coverage"
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            response = self.client.admin_users_session_invalidate(session_id="12345", user_id="U12345")
        self.assertEqual([], [w for w in warning_list if "team_id" in str(w.message)])
        self.assertEqual({"session_id": "12345", "user_id": "U12345"}, response.req_args["params"])
        with self.assertWarnsRegex(UserWarning, "team_id"):
            response = self.client.admin_users_session_invalidate(session_id="12345", team_id="T12345")
        self.assertEqual({"session_id": "12345", "team_id": "T12345"}, response.req_args["params"])

    def test_apps_auth_external_delete(self):
        self.client.token = "xoxb-coverage"
        response = self.client.apps_auth_external_delete(
            app_id="A12345",
            provider_key="google_provider",
            external_token_id="Et12345ABCDE",
        )
        self.assertEqual(
            {"app_id": "A12345", "provider_key": "google_provider", "external_token_id": "Et12345ABCDE"},
            response.req_args["params"],
        )

    def test_apps_auth_external_get(self):
        self.client.token = "xoxb-coverage"
        response = self.client.apps_auth_external_get(external_token_id="Et12345ABCDE")
        self.assertEqual({"external_token_id": "Et12345ABCDE"}, response.req_args["params"])
        for force, encoded in [(True, "1"), (False, "0")]:
            response = self.client.apps_auth_external_get(external_token_id="Et12345ABCDE", force_refresh=force)
            self.assertEqual(
                {"external_token_id": "Et12345ABCDE", "force_refresh": encoded},
                response.req_args["params"],
            )

    def test_apps_collaborators_add(self):
        self.client.token = "xoxb-coverage"
        response = self.client.apps_collaborators_add(app_id="A12345", user_id="U12345")
        self.assertEqual({"app_id": "A12345", "user_id": "U12345"}, response.req_args["params"])

    def test_apps_collaborators_list(self):
        self.client.token = "xoxb-coverage"
        response = self.client.apps_collaborators_list(app_id="A12345")
        self.assertEqual({"app_id": "A12345"}, response.req_args["params"])
        response = self.client.apps_collaborators_list(app_id="A12345", limit=100)
        self.assertEqual({"app_id": "A12345", "limit": 100}, response.req_args["params"])

    def test_apps_collaborators_remove(self):
        self.client.token = "xoxb-coverage"
        response = self.client.apps_collaborators_remove(app_id="A12345", user_id="U12345")
        self.assertEqual({"app_id": "A12345", "user_id": "U12345"}, response.req_args["params"])

    def test_bookmarks_list_include_folders(self):
        self.client.token = "xoxb-coverage"
        response = self.client.bookmarks_list(channel_id="C123")
        self.assertEqual({"channel_id": "C123"}, response.req_args["params"])
        for include, encoded in [(True, "1"), (False, "0")]:
            response = self.client.bookmarks_list(channel_id="C123", include_folders=include)
            self.assertEqual(
                {"channel_id": "C123", "include_folders": encoded},
                response.req_args["params"],
            )

    def test_chat_postMessage_container_id(self):
        self.client.token = "xoxb-coverage"
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            response = self.client.chat_postMessage(channel="C123", text="hi")
        self.assertEqual([], [w for w in warning_list if "container_id" in str(w.message)])
        self.assertEqual({"channel": "C123", "text": "hi"}, response.req_args["json"])
        with self.assertWarnsRegex(UserWarning, "container_id"):
            response = self.client.chat_postMessage(channel="C123", text="hi", container_id="C456")
        self.assertEqual({"channel": "C123", "text": "hi", "container_id": "C456"}, response.req_args["json"])

    def test_files_completeUploadExternal_blocks(self):
        self.client.token = "xoxb-coverage"
        files = [{"id": "F123", "title": "report.csv"}]
        response = self.client.files_completeUploadExternal(files=files, channel_id="C123")
        self.assertNotIn("blocks", response.req_args["params"])
        blocks = [
            {"type": "rich_text", "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "hi"}]}]}
        ]
        for value in [blocks, [RichTextBlock(**blocks[0])], json.dumps(blocks)]:
            response = self.client.files_completeUploadExternal(files=files, channel_id="C123", blocks=value)
            self.assertEqual(blocks, json.loads(response.req_args["params"]["blocks"]))

    def test_files_upload_v2_channels(self):
        self.client.token = "xoxb-coverage"
        for channels in [["C123", "C456"], "C123,C456"]:
            with patch.object(self.client, "_upload_file", return_value=MagicMock(status=200)), patch.object(
                self.client, "files_completeUploadExternal"
            ) as complete:
                self.client.files_upload_v2(content="hi", channels=channels)
            self.assertEqual(channels, complete.call_args[1]["channels"])

    def test_team_info_slackbot_availability(self):
        self.client.token = "xoxb-coverage"
        response = self.client.team_info(team="T123")
        self.assertEqual({"team": "T123"}, response.req_args["params"])
        for include, encoded in [(True, "1"), (False, "0")]:
            response = self.client.team_info(team="T123", include_slackbot_availability=include)
            self.assertEqual(
                {"team": "T123", "include_slackbot_availability": encoded},
                response.req_args["params"],
            )

    def test_usergroups_additional_channels(self):
        self.client.token = "xoxb-coverage"
        response = self.client.usergroups_create(name="Marketing")
        self.assertEqual({"name": "Marketing"}, response.req_args["params"])
        for additional_channels in [["C123", "C234"], "C123,C234"]:
            response = self.client.usergroups_create(name="Marketing", additional_channels=additional_channels)
            self.assertEqual({"name": "Marketing", "additional_channels": "C123,C234"}, response.req_args["params"])
            response = self.client.usergroups_update(usergroup="S123", additional_channels=additional_channels)
            self.assertEqual({"usergroup": "S123", "additional_channels": "C123,C234"}, response.req_args["params"])
            response = self.client.usergroups_users_update(
                usergroup="S123", users="U123,U234", additional_channels=additional_channels
            )
            self.assertEqual(
                {"usergroup": "S123", "users": "U123,U234", "additional_channels": "C123,C234"},
                response.req_args["params"],
            )

    def test_issue_690_oauth_v2_access(self):
        self.client.token = "xoxb-stale-example"
        resp = self.client.oauth_v2_access(client_id="111.222", client_secret="secret", code="codeeeeeeeeee")
        self.assertIsNone(resp["error"])
        with self.assertRaises(err.SlackApiError):
            self.client.oauth_v2_access(client_id="999.999", client_secret="secret", code="codeeeeeeeeee")

    def test_oauth_v2_exchange(self):
        self.client.token = "xoxb-coverage"
        resp = self.client.oauth_v2_exchange(client_id="111.222", client_secret="secret", token="xoxb-api_test")
        self.assertIsNone(resp["error"])
        self.assertEqual("Bearer xoxb-api_test", resp.req_args["headers"]["Authorization"])

    def test_oauth_v2_access_without_client_secret(self):
        self.client.token = "xoxb-stale-example"
        resp = self.client.oauth_v2_access(client_id="111.222", code="codeeeeeeeeee", code_verifier="secret12345")
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "secret12345", "client_id": "111.222"},
            resp.req_args["params"],
        )
        self.assertNotIn("Authorization", resp.req_args["headers"])

    def test_oauth_v2_access_assertion(self):
        self.client.token = "xoxb-stale-example"
        resp = self.client.oauth_v2_access(
            client_id="111.222",
            client_secret="secret",
            grant_type="urn:ietf:params:oauth:grant-type:jwt-bearer",
            assertion="eyJhbGciOiJSUzI1NiIsInR",
        )
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": "eyJhbGciOiJSUzI1NiIsInR"},
            resp.req_args["params"],
        )

    def test_oauth_v2_user_access(self):
        self.client.token = "xoxb-stale-example"
        resp = self.client.oauth_v2_user_access(
            client_id="111.222",
            client_secret="secret",
            code="codeeeeeeeeee",
            code_verifier="secret12345",
            redirect_uri="http://example.com",
        )
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "secret12345", "redirect_uri": "http://example.com"},
            resp.req_args["params"],
        )
        resp = self.client.oauth_v2_user_access(
            client_id="111.222",
            client_secret="secret",
            grant_type="refresh_token",
            refresh_token="xoxe-1-abcdefg",
        )
        self.assertEqual({"grant_type": "refresh_token", "refresh_token": "xoxe-1-abcdefg"}, resp.req_args["params"])
        resp = self.client.oauth_v2_user_access(
            client_id="111.222",
            client_secret="secret",
            grant_type="urn:ietf:params:oauth:grant-type:jwt-bearer",
            assertion="eyJhbGciOiJSUzI1NiIsInR",
        )
        self.assertEqual(
            {"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": "eyJhbGciOiJSUzI1NiIsInR"},
            resp.req_args["params"],
        )
        with self.assertRaises(err.SlackApiError):
            self.client.oauth_v2_user_access(client_id="999.999", client_secret="secret", code="codeeeeeeeeee")

    def test_oauth_v2_user_access_without_client_secret(self):
        self.client.token = "xoxb-stale-example"
        resp = self.client.oauth_v2_user_access(client_id="111.222", code="codeeeeeeeeee", code_verifier="secret12345")
        self.assertIsNone(resp["error"])
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "secret12345", "client_id": "111.222"},
            resp.req_args["params"],
        )
        self.assertNotIn("Authorization", resp.req_args["headers"])

    def test_issue_690_oauth_access(self):
        self.client.token = ""
        resp = self.client.oauth_access(client_id="111.222", client_secret="secret", code="codeeeeeeeeee")
        self.assertIsNone(resp["error"])
        with self.assertRaises(err.SlackApiError):
            self.client.oauth_access(client_id="999.999", client_secret="secret", code="codeeeeeeeeee")

    def test_openid_connect_token_code_verifier(self):
        self.client.token = "xoxb-stale-example"
        resp = self.client.openid_connect_token(
            client_id="111.222",
            client_secret="secret",
            code="codeeeeeeeeee",
            code_verifier="dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk",
        )
        self.assertEqual(
            {"code": "codeeeeeeeeee", "code_verifier": "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"},
            resp.req_args["params"],
        )

    def test_issue_705_no_param_request_pagination(self):
        self.client.token = "xoxb-users_list_pagination"
        users = []
        for page in self.client.users_list():
            users = users + page["members"]
        self.assertTrue(len(users) == 4)

    def test_token_param(self):
        client = WebClient(base_url=self.thread.server_url)
        with self.assertRaises(err.SlackApiError):
            client.users_list()
        resp = client.users_list(token="xoxb-users_list_pagination")
        self.assertIsNone(resp["error"])
        with self.assertRaises(err.SlackApiError):
            client.users_list()

    def test_timeout_issue_712(self):
        client = WebClient(base_url=self.thread.server_url, timeout=1)
        with self.assertRaises(socket.timeout):
            client.users_list(token="xoxb-timeout")

    def test_html_response_body_issue_718(self):
        client = WebClient(base_url=self.thread.server_url)
        try:
            client.users_list(token="xoxb-html_response")
            self.fail("SlackApiError expected here")
        except err.SlackApiError as e:
            self.assertTrue(
                str(e).startswith("The request to the Slack API failed. (url: http://"),
                e,
            )

    def test_user_agent_customization_issue_769(self):
        client = WebClient(
            base_url=self.thread.server_url,
            token="xoxb-user-agent this_is test",
            user_agent_prefix="this_is",
            user_agent_suffix="test",
        )
        resp = client.api_test()
        self.assertTrue(resp["ok"])

    def test_default_team_id(self):
        client = WebClient(base_url=self.thread.server_url, team_id="T_DEFAULT")
        resp = client.users_list(token="xoxb-users_list_pagination")
        self.assertIsNone(resp["error"])

    def test_message_metadata(self):
        client = self.client
        new_message = client.chat_postMessage(
            channel="#random",
            text="message with metadata",
            metadata=Metadata(
                event_type="procurement-task",
                event_payload={
                    "id": "11111",
                    "amount": 5000,
                    "tags": ["foo", "bar", "baz"],
                },
            ),
        )
        self.assertIsNone(new_message.get("error"))

        history = client.conversations_history(
            channel=new_message.get("channel"),
            limit=1,
            include_all_metadata=True,
        )
        self.assertIsNone(history.get("error"))

        modification = client.chat_update(
            channel=new_message.get("channel"),
            ts=new_message.get("ts"),
            text="message with metadata (modified)",
            metadata=Metadata(
                event_type="procurement-task",
                event_payload={
                    "id": "11111",
                    "amount": 6000,
                },
            ),
        )
        self.assertIsNone(modification.get("error"))

        scheduled = client.chat_scheduleMessage(
            channel=new_message.get("channel"),
            post_at=int(time.time()) + 30,
            text="message with metadata (scheduled)",
            metadata=Metadata(
                event_type="procurement-task",
                event_payload={
                    "id": "11111",
                    "amount": 10,
                },
            ),
        )
        self.assertIsNone(scheduled.get("error"))

    def test_user_auth_blocks(self):
        client = self.client
        new_message = client.chat_unfurl(
            channel="C12345",
            ts="1111.2222",
            unfurls={},
            user_auth_blocks=[DividerBlock(), DividerBlock()],
        )
        self.assertIsNone(new_message.get("error"))

    def test_base_url_appends_trailing_slash_issue_15141(self):
        client = self.client
        self.assertEqual(client.base_url, f"{self.thread.server_url}/")

    def test_base_url_preserves_trailing_slash_issue_15141(self):
        client = WebClient(base_url=f"{self.thread.server_url}/")
        self.assertEqual(client.base_url, f"{self.thread.server_url}/")

    def test_bodyless_requests_send_form_urlencoded_content_type(self):
        response = {"status": 200, "headers": {}, "body": '{"ok": true}'}
        with patch.object(self.client, "_perform_urllib_http_request", return_value=response) as transport:
            self.client.api_test()
        headers = transport.call_args[1]["args"]["headers"]
        self.assertEqual("application/x-www-form-urlencoded", headers["Content-Type"])

    def test_json_requests_send_json_content_type(self):
        response = {"status": 200, "headers": {}, "body": '{"ok": true}'}
        with patch.object(self.client, "_perform_urllib_http_request", return_value=response) as transport:
            self.client.api_call("chat.postMessage", json={"channel": "C111", "text": "hi"})
        headers = transport.call_args[1]["args"]["headers"]
        self.assertEqual("application/json;charset=utf-8", headers["Content-Type"])

    def test_api_calls_parse_the_response_body_once(self):
        response = {"status": 200, "headers": {}, "body": '{"ok": true}'}
        with patch.object(self.client, "_perform_urllib_http_request_internal", return_value=response):
            with patch("slack_sdk.web.base_client.json", wraps=json) as base_client_json:
                self.client.api_test()
        self.assertEqual(1, base_client_json.loads.call_count)

    def test_pagination_parses_each_page_body_once(self):
        pages = [
            {"status": 200, "headers": {}, "body": '{"ok": true, "response_metadata": {"next_cursor": "page-2"}}'},
            {"status": 200, "headers": {}, "body": '{"ok": true}'},
        ]
        with patch.object(self.client, "_perform_urllib_http_request_internal", side_effect=pages):
            with patch("slack_sdk.web.base_client.json", wraps=json) as base_client_json:
                self.assertEqual(2, len(list(self.client.conversations_list())))
        self.assertEqual(2, base_client_json.loads.call_count)

    def test_non_json_response_body_raises_api_error(self):
        response = {"status": 200, "headers": {}, "body": "<!DOCTYPE html><html></html>"}
        with patch.object(self.client, "_perform_urllib_http_request_internal", return_value=response):
            with self.assertRaises(err.SlackApiError) as raised:
                self.client.api_test()
        self.assertTrue(raised.exception.response["error"].startswith("Received a response in a non-JSON format"))
