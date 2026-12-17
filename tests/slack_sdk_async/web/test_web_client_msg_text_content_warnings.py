import unittest
import warnings

from slack_sdk.web.async_client import AsyncWebClient
from tests.helpers import async_test
from tests.slack_sdk.web.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server_async, cleanup_mock_web_api_server_async


class TestWebClientMessageTextContentWarnings(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server_async(self, MockHandler)

    def tearDown(self):
        cleanup_mock_web_api_server_async(self)

    def assert_no_message_content_warnings(self, warning_list):
        # catch_warnings(record=True) records warnings from every thread, so leftovers from earlier
        # tests (e.g. lingering threads or garbage collection) can land here. Only assert on our own warnings.
        content_warnings = [
            (w.category.__name__, str(w.message), f"{w.filename}:{w.lineno}")
            for w in warning_list
            if issubclass(w.category, UserWarning) and "argument is missing in the request payload" in str(w.message)
        ]
        self.assertEqual(content_warnings, [])

    @async_test
    async def test_missing_text_warning_chat_postMessage(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`text` argument is missing"):
            resp = await client.chat_postMessage(channel="C111", blocks=[])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_text_warning_chat_postEphemeral(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`text` argument is missing"):
            resp = await client.chat_postEphemeral(channel="C111", user="U111", blocks=[])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_text_warning_chat_scheduleMessage(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`text` argument is missing"):
            resp = await client.chat_scheduleMessage(channel="C111", post_at="299876400", text="", blocks=[])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_text_warning_chat_update(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`text` argument is missing"):
            resp = await client.chat_update(channel="C111", ts="111.222", blocks=[])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_fallback_warning_chat_postMessage(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`fallback` argument is missing"):
            resp = await client.chat_postMessage(channel="C111", blocks=[], attachments=[{"text": "hi"}])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_fallback_warning_chat_postEphemeral(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`fallback` argument is missing"):
            resp = await client.chat_postEphemeral(channel="C111", user="U111", blocks=[], attachments=[{"text": "hi"}])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_fallback_warning_chat_scheduleMessage(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`text` argument is missing"):
            resp = await client.chat_scheduleMessage(
                channel="C111",
                post_at="299876400",
                text="",
                blocks=[],
                attachments=[{"text": "hi"}],
            )
        self.assertIsNone(resp["error"])

    @async_test
    async def test_missing_fallback_warning_chat_update(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with self.assertWarnsRegex(UserWarning, "`text` argument is missing"):
            resp = await client.chat_update(channel="C111", ts="111.222", blocks=[], attachments=[{"text": "hi"}])
        self.assertIsNone(resp["error"])

    @async_test
    async def test_no_warning_when_markdown_text_is_provided_chat_postMessage(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            resp = await client.chat_postMessage(channel="C111", markdown_text="# hello")

        self.assert_no_message_content_warnings(warning_list)
        self.assertIsNone(resp["error"])

    @async_test
    async def test_no_warning_when_markdown_text_is_provided_chat_postEphemeral(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            resp = await client.chat_postEphemeral(channel="C111", user="U111", markdown_text="# hello")

        self.assert_no_message_content_warnings(warning_list)
        self.assertIsNone(resp["error"])

    @async_test
    async def test_no_warning_when_markdown_text_is_provided_chat_scheduleMessage(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            resp = await client.chat_scheduleMessage(channel="C111", post_at="299876400", markdown_text="# hello")

        self.assert_no_message_content_warnings(warning_list)
        self.assertIsNone(resp["error"])

    @async_test
    async def test_no_warning_when_markdown_text_is_provided_chat_update(self):
        client = AsyncWebClient(base_url=self.thread.server_url, token="xoxb-api_test")
        with warnings.catch_warnings(record=True) as warning_list:
            warnings.simplefilter("always")
            resp = await client.chat_update(channel="C111", ts="111.222", markdown_text="# hello")

        self.assert_no_message_content_warnings(warning_list)
        self.assertIsNone(resp["error"])
