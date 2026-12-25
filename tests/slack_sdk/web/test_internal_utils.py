import json
import unittest
from io import BytesIO
from pathlib import Path
from typing import Dict
from unittest.mock import patch

from slack_sdk.errors import SlackRequestError

from slack_sdk.models.attachments import Attachment
from slack_sdk.models.blocks import Block, DividerBlock, PlainTextObject
from slack_sdk.models.messages.chunk import MarkdownTextChunk, PlanUpdateChunk, TaskUpdateChunk
from slack_sdk.models.metadata import EntityMetadata, EventAndEntityMetadata, Metadata
from slack_sdk.web.internal_utils import (
    _build_req_args,
    _build_unexpected_body_error_message,
    _convert_params_for_logging,
    _get_url,
    _next_cursor_is_present,
    _parse_web_class_objects,
    _to_v2_file_upload_item,
)


class TestInternalUtils(unittest.TestCase):
    def setUp(self):
        pass

    def tearDown(self):
        pass

    error_html_response_body = '<!DOCTYPE html>\n<html lang="en">\n<head>\n\t<meta charset="utf-8">\n\t<title>Server Error | Slack</title>\n\t<meta name="author" content="Slack">\n\t<style></style>\n</head>\n<body>\n\t<nav class="top persistent">\n\t\t<a href="https://status.slack.com/" class="logo" data-qa="logo"></a>\n\t</nav>\n\t<div id="page">\n\t\t<div id="page_contents">\n\t\t\t<h1>\n\t\t\t\t<svg width="30px" height="27px" viewBox="0 0 60 54" class="warning_icon"><path d="" fill="#D94827"/></svg>\n\t\t\t\tServer Error\n\t\t\t</h1>\n\t\t\t<div class="card">\n\t\t\t\t<p>It seems like there’s a problem connecting to our servers, and we’re investigating the issue.</p>\n\t\t\t\t<p>Please <a href="https://status.slack.com/">check our Status page for updates</a>.</p>\n\t\t\t</div>\n\t\t</div>\n\t</div>\n\t<script type="text/javascript">\n\t\tif (window.desktop) {\n\t\t\tdocument.documentElement.className = \'desktop\';\n\t\t}\n\n\t\tvar FIVE_MINS = 5 * 60 * 1000;\n\t\tvar TEN_MINS = 10 * 60 * 1000;\n\n\t\tfunction randomBetween(min, max) {\n\t\t\treturn Math.floor(Math.random() * (max - (min + 1))) + min;\n\t\t}\n\n\t\twindow.setTimeout(function () {\n\t\t\twindow.location.reload(true);\n\t\t}, randomBetween(FIVE_MINS, TEN_MINS));\n\t</script>\n</body>\n</html>'

    def test_build_req_args_keeps_explicit_token_for_oauth_access(self):
        req_args = _build_req_args(
            api_method="oauth.v2.access",
            token="xoxb-client",
            http_verb="POST",
            files=None,
            data=None,
            default_params={},
            params={"token": "xoxb-explicit"},
            json=None,
            headers={},
            auth=None,
            ssl=None,
            proxy=None,
        )
        self.assertEqual("Bearer xoxb-explicit", req_args["headers"]["Authorization"])

    def test_build_req_args_omits_client_token_for_slash_prefixed_oauth_access(self):
        req_args = _build_req_args(
            api_method="/oauth.v2.access",
            token="xoxb-client",
            http_verb="POST",
            files=None,
            data={"client_id": "111.222", "code": "codeeeeeeeeee"},
            default_params={},
            params=None,
            json=None,
            headers={},
            auth=None,
            ssl=None,
            proxy=None,
        )
        self.assertNotIn("Authorization", req_args["headers"])

    def test_build_unexpected_body_error_message(self):
        message = _build_unexpected_body_error_message(self.error_html_response_body)
        assert message.startswith(
            """Received a response in a non-JSON format: <!DOCTYPE html><html lang="en"><head><meta charset="utf-8">"""
        )

    def test_can_parse_sequence_of_blocks(self):
        for blocks in [
            [Block(block_id="42"), Block(block_id="24")],  # list
            (Block(block_id="42"), Block(block_id="24")),  # tuple
        ]:
            kwargs = {"blocks": blocks}
            _parse_web_class_objects(kwargs)
            assert kwargs["blocks"]
            for block in kwargs["blocks"]:
                assert isinstance(block, Dict)

    def test_can_parse_sequence_of_attachments(self):
        for attachments in [
            [Attachment(text="foo"), Attachment(text="bar")],  # list
            (
                Attachment(text="foo"),
                Attachment(text="bar"),
            ),  # tuple
        ]:
            kwargs = {"attachments": attachments}
            _parse_web_class_objects(kwargs)
            assert kwargs["attachments"]
            for attachment in kwargs["attachments"]:
                assert isinstance(attachment, Dict)

    def test_can_parse_sequence_of_chunks(self):
        for chunks in [
            [
                MarkdownTextChunk(text="fiz"),
                PlanUpdateChunk(title="fuz"),
                TaskUpdateChunk(id="001", title="baz", status="complete"),
            ],  # list
            (
                MarkdownTextChunk(text="fiz"),
                PlanUpdateChunk(title="fuz"),
                TaskUpdateChunk(id="001", title="baz", status="complete"),
            ),  # tuple
        ]:
            kwargs = {"chunks": chunks}
            _parse_web_class_objects(kwargs)
            assert kwargs["chunks"]
            for chunks in kwargs["chunks"]:
                assert isinstance(chunks, Dict)

    def test_can_parse_str_blocks(self):
        input = json.dumps([Block(block_id="42").to_dict(), Block(block_id="24").to_dict()])
        kwargs = {"blocks": input}
        _parse_web_class_objects(kwargs)
        assert isinstance(kwargs["blocks"], str)
        assert input == kwargs["blocks"]

    def test_can_parse_str_attachments(self):
        input = json.dumps([Attachment(text="foo").to_dict(), Attachment(text="bar").to_dict()])
        kwargs = {"attachments": input}
        _parse_web_class_objects(kwargs)
        assert isinstance(kwargs["attachments"], str)
        assert input == kwargs["attachments"]

    def test_can_parse_str_chunks(self):
        input = json.dumps(
            [
                MarkdownTextChunk(text="fiz").to_dict(),
                PlanUpdateChunk(title="fuz").to_dict(),
                TaskUpdateChunk(id="001", title="baz", status="complete").to_dict(),
            ]
        )
        kwargs = {"chunks": input}
        _parse_web_class_objects(kwargs)
        assert isinstance(kwargs["chunks"], str)
        assert input == kwargs["chunks"]

    def test_can_parse_user_auth_blocks(self):
        kwargs = {
            "channel": "C12345",
            "ts": "1111.2222",
            "unfurls": {},
            "user_auth_blocks": [DividerBlock(), DividerBlock()],
        }
        _parse_web_class_objects(kwargs)
        assert isinstance(kwargs["user_auth_blocks"][0], dict)

    def entity_metadata(self) -> EntityMetadata:
        return EntityMetadata(
            entity_type="slack#/entities/task",
            entity_payload={"attributes": {"title": {"text": "Task"}}},
            external_ref={"id": "123"},
            url="https://example.com/123",
        )

    def test_can_parse_metadata(self):
        for metadata in [
            Metadata(event_type="task_created", event_payload={"id": "123"}),
            self.entity_metadata(),
            EventAndEntityMetadata(entities=[self.entity_metadata()]),
        ]:
            kwargs = {"metadata": metadata}
            _parse_web_class_objects(kwargs)
            assert kwargs["metadata"] == metadata.to_dict()

    def test_keeps_dict_metadata(self):
        metadata = {"event_type": "task_created", "event_payload": {"id": "123"}}
        kwargs = {"metadata": metadata}
        _parse_web_class_objects(kwargs)
        assert kwargs["metadata"] is metadata

    def test_keeps_non_metadata_objects_in_metadata(self):
        block = DividerBlock()
        kwargs = {"metadata": block}
        _parse_web_class_objects(kwargs)
        assert kwargs["metadata"] is block

    def test_keeps_unsupported_objects_in_blocks(self):
        text = PlainTextObject(text="foo")
        kwargs = {"blocks": [text]}
        _parse_web_class_objects(kwargs)
        assert kwargs["blocks"][0] is text

    def test_can_parse_any_supported_object_in_blocks(self):
        chunk = MarkdownTextChunk(text="fiz")
        kwargs = {"blocks": [chunk]}
        _parse_web_class_objects(kwargs)
        assert kwargs["blocks"] == [chunk.to_dict()]

    def test_files_upload_v2_issue_1356(self):
        content_item = _to_v2_file_upload_item({"content": "test"})
        assert content_item.get("filename") == "Uploaded file"

        filepath_item = _to_v2_file_upload_item({"file": "tests/slack_sdk/web/test_internal_utils.py"})
        assert filepath_item.get("filename") == "test_internal_utils.py"
        filepath_item = _to_v2_file_upload_item({"file": "tests/slack_sdk/web/test_internal_utils.py", "filename": "foo.py"})
        assert filepath_item.get("filename") == "foo.py"

        file_bytes = "This is a test!".encode("utf-8")
        file_bytes_item = _to_v2_file_upload_item({"file": file_bytes})
        assert file_bytes_item.get("filename") == "Uploaded file"
        file_bytes_item = _to_v2_file_upload_item({"file": file_bytes, "filename": "foo.txt"})
        assert file_bytes_item.get("filename") == "foo.txt"

        file_io = BytesIO(file_bytes)
        file_io_item = _to_v2_file_upload_item({"file": file_io})
        assert file_io_item.get("filename") == "Uploaded file"
        file_io_item = _to_v2_file_upload_item({"file": file_io, "filename": "foo.txt"})
        assert file_io_item.get("filename") == "foo.txt"

    def test_to_v2_file_upload_item_passes_through_highlight_type(self):
        item = _to_v2_file_upload_item({"content": "test", "filename": "image.png", "highlight_type": "png"})
        assert item.get("highlight_type") == "png"

        item_without = _to_v2_file_upload_item({"content": "test", "filename": "image.png"})
        assert item_without.get("highlight_type") is None

    def test_to_v2_file_upload_item_can_accept_file_as_path(self):
        filepath = "tests/slack_sdk/web/test_internal_utils.py"
        upload_item_str = _to_v2_file_upload_item({"file": filepath})
        upload_item_path = _to_v2_file_upload_item({"file": Path(filepath)})
        assert upload_item_path == upload_item_str
        assert upload_item_str.get("filename") == "test_internal_utils.py"

    def test_to_v2_file_upload_item_raises_when_file_path_exceeds_max_size(self):
        with patch("slack_sdk.web.internal_utils.MAX_V2_FILE_SIZE", 10), patch("os.path.getsize", return_value=11):
            with self.assertRaises(SlackRequestError) as ctx:
                _to_v2_file_upload_item({"file": "tests/slack_sdk/web/test_internal_utils.py"})
            self.assertIn("Maximum upload file size is 10 bytes", str(ctx.exception))
            self.assertIn("file size: 11 bytes", str(ctx.exception))

    def test_to_v2_file_upload_item_raises_when_content_exceeds_max_size(self):
        with patch("slack_sdk.web.internal_utils.MAX_V2_FILE_SIZE", 10):
            with self.assertRaises(SlackRequestError) as ctx:
                _to_v2_file_upload_item({"content": "x" * 11, "filename": "test.txt"})
            self.assertIn("Maximum upload file size is 10 bytes", str(ctx.exception))
            self.assertIn("file size: 11 bytes", str(ctx.exception))
            self.assertIn("test.txt", str(ctx.exception))

    def test_to_v2_file_upload_item_accepts_content_at_max_size(self):
        with patch("slack_sdk.web.internal_utils.MAX_V2_FILE_SIZE", 10):
            item = _to_v2_file_upload_item({"content": "x" * 10, "filename": "test.txt"})
            self.assertEqual(item["length"], 10)

    def test_next_cursor_is_present(self):
        assert _next_cursor_is_present({"next_cursor": "next-page"}) is True
        assert _next_cursor_is_present({"next_cursor": ""}) is False
        assert _next_cursor_is_present({"next_cursor": None}) is False
        assert _next_cursor_is_present({"response_metadata": {"next_cursor": "next-page"}}) is True
        assert _next_cursor_is_present({"response_metadata": {"next_cursor": ""}}) is False
        assert _next_cursor_is_present({"response_metadata": {"next_cursor": None}}) is False
        assert _next_cursor_is_present({"something_else": {"next_cursor": "next-page"}}) is False

    def test_get_url_prevent_double_slash(self):
        # Test case: Prevent double slash when both base_url and api_method include slashes
        api_url = _get_url("https://slack.com/api/", "/chat.postMessage")
        self.assertEqual(
            api_url,
            "https://slack.com/api/chat.postMessage",
            "Should correctly handle and remove double slashes between base_url and api_method",
        )

        # Test case: Handle api_method without leading slash
        api_url = _get_url("https://slack.com/api/", "chat.postMessage")
        self.assertEqual(
            api_url,
            "https://slack.com/api/chat.postMessage",
            "Should correctly handle api_method without a leading slash",
        )

    def test_convert_params_for_logging_keeps_booleans(self):
        rich_text_block = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [{"type": "text", "text": "print()", "style": {"code": True}}],
                }
            ],
        }
        converted = _convert_params_for_logging(
            {
                "blocks": [rich_text_block],
                "oauth_config": {"token_rotation_enabled": False},
                "code": "secret-code",
            }
        )
        self.assertEqual(converted["blocks"], [rich_text_block])
        self.assertEqual(converted["oauth_config"], {"token_rotation_enabled": False})
        self.assertEqual(converted["code"], "(redacted)")
