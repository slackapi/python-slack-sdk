import pickle
import ssl
import unittest

from slack_sdk.errors import SlackApiError, SlackTokenRotationError
from slack_sdk.web import WebClient
from slack_sdk.web.async_client import AsyncWebClient
from slack_sdk.web.async_slack_response import AsyncSlackResponse
from slack_sdk.web.slack_response import SlackResponse

TOKEN = "xoxb-dummy"


def rate_limited_response(response_class=SlackResponse, client=None):
    return response_class(
        client=client or WebClient(token=TOKEN),
        http_verb="POST",
        api_url="https://slack.com/api/chat.postMessage",
        req_args={"headers": {"Authorization": f"Bearer {TOKEN}"}},
        data={"ok": False, "error": "ratelimited"},
        headers={"Retry-After": "30"},
        status_code=429,
    )


def round_trip(error, protocol=pickle.DEFAULT_PROTOCOL):
    return pickle.loads(pickle.dumps(error, protocol=protocol))


class TestSlackApiErrorPickling(unittest.TestCase):
    def raised_error(self, response):
        with self.assertRaises(SlackApiError) as context:
            response.validate()
        return context.exception

    def assert_same_error(self, restored, error):
        self.assertIs(type(restored), type(error))
        self.assertEqual(restored.args, error.args)
        self.assertEqual(str(restored), str(error))
        self.assertEqual(repr(restored), repr(error))
        self.assertEqual(restored.response.data, error.response.data)
        self.assertEqual(restored.response.status_code, error.response.status_code)
        self.assertEqual(restored.response.headers, error.response.headers)
        self.assertEqual(restored.response.api_url, error.response.api_url)

    def test_round_trips_on_every_protocol(self):
        error = self.raised_error(rate_limited_response())
        for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
            with self.subTest(protocol=protocol):
                self.assert_same_error(round_trip(error, protocol), error)

    def test_pickle_leaves_out_the_client_and_request_args(self):
        error = self.raised_error(rate_limited_response())

        self.assertNotIn(TOKEN.encode(), pickle.dumps(error))
        restored = round_trip(error)
        self.assertIsNone(restored.response._client)
        self.assertEqual(restored.response.req_args, {})

    def test_pickle_keeps_the_raised_error_unchanged(self):
        client = WebClient(token=TOKEN)
        error = self.raised_error(rate_limited_response(client=client))

        pickle.dumps(error)

        self.assertIs(error.response._client, client)
        self.assertIn("headers", error.response.req_args)

    def test_round_trips_with_a_custom_ssl_context(self):
        client = WebClient(token=TOKEN, ssl=ssl.create_default_context())
        error = self.raised_error(rate_limited_response(client=client))

        self.assert_same_error(round_trip(error), error)

    def test_round_trips_with_an_async_response(self):
        response = rate_limited_response(AsyncSlackResponse, AsyncWebClient(token=TOKEN))
        error = self.raised_error(response)

        self.assertNotIn(TOKEN.encode(), pickle.dumps(error))
        self.assert_same_error(round_trip(error), error)

    def test_round_trips_with_a_plain_response(self):
        error = SlackApiError("Internal server error", "<response>")

        restored = round_trip(error)

        self.assertEqual(restored.args, error.args)
        self.assertEqual(restored.response, "<response>")

    def test_token_rotation_error_round_trips(self):
        api_error = self.raised_error(rate_limited_response())

        restored = round_trip(SlackTokenRotationError(api_error))

        self.assert_same_error(restored.api_error, api_error)

    @unittest.skipUnless(hasattr(BaseException, "add_note"), "add_note needs Python 3.11+")
    def test_round_trip_keeps_notes_and_attributes(self):
        error = self.raised_error(rate_limited_response())
        error.add_note("while posting the daily summary")
        error.task_id = "abc"

        restored = round_trip(error)

        self.assertEqual(restored.__notes__, ["while posting the daily summary"])
        self.assertEqual(restored.task_id, "abc")
