import re
import unittest
from unittest import mock
from typing import List

from slack_sdk.errors import SlackObjectFormationError
from slack_sdk.models.blocks import (
    ActionCellObject,
    ActionsBlock,
    AlertBlock,
    AuthProviderBlock,
    Block,
    ButtonElement,
    CallBlock,
    CardBlock,
    CarouselBlock,
    ContainerBlock,
    ContextActionsBlock,
    ContextBlock,
    DataTableBlock,
    DataVisualizationAxisConfig,
    DataVisualizationBlock,
    DataVisualizationChart,
    DataVisualizationDataPoint,
    DataVisualizationSegment,
    DataVisualizationSeries,
    DividerBlock,
    FileBlock,
    HeaderBlock,
    ImageBlock,
    ImageElement,
    InputBlock,
    LayoutBlock,
    LayoutItem,
    LayoutRow,
    LinkButtonElement,
    MarkdownBlock,
    MarkdownTextObject,
    Option,
    OverflowMenuElement,
    PlainTextObject,
    PlanBlock,
    QuestionBlock,
    QuestionBlockAnswer,
    QuestionBlockOption,
    QuestionBlockQuestion,
    RawNumberObject,
    RawTextObject,
    RichTextBlock,
    RichTextElementParts,
    RichTextListElement,
    RichTextPreformattedElement,
    RichTextQuoteElement,
    RichTextSectionElement,
    SectionBlock,
    SlackIconObject,
    StaticSelectElement,
    TableBlock,
    TableBlockColumnSettings,
    TaskCardBlock,
    VideoBlock,
)
from slack_sdk.models.blocks.basic_components import FeedbackButtonObject, SlackFile
from slack_sdk.models.blocks.block_elements import FeedbackButtonsElement, IconButtonElement

from . import STRING_3001_CHARS

# https://docs.slack.dev/reference/block-kit/blocks


class BlockTests(unittest.TestCase):
    def test_parse(self):
        input = {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "A message *with some bold text* and _some italicized text_.",
            },
            "unexpected_field": "test",
            "unexpected_fields": [1, 2, 3],
            "unexpected_object": {"something": "wrong"},
        }
        block = Block.parse(input)
        self.assertIsNotNone(block)

        self.assertDictEqual(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "A message *with some bold text* and _some italicized text_.",
                },
            },
            block.to_dict(),
        )

    def test_eq(self):
        self.assertEqual(Block(), Block())
        self.assertEqual(Block(type="test"), Block(type="test"))
        self.assertNotEqual(Block(type="test"), Block(type="another test"))


# ----------------------------------------------
# Section
# ----------------------------------------------


class SectionBlockTests(unittest.TestCase):
    maxDiff = None

    def test_document_1(self):
        input = {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "A message *with some bold text* and _some italicized text_.",
            },
        }
        self.assertDictEqual(input, SectionBlock(**input).to_dict())

    def test_document_2(self):
        input = {
            "type": "section",
            "text": {
                "text": "A message *with some bold text* and _some italicized text_.",
                "type": "mrkdwn",
            },
            "fields": [
                {"type": "mrkdwn", "text": "High"},
                {"type": "plain_text", "emoji": True, "text": "String"},
            ],
        }
        self.assertDictEqual(input, SectionBlock(**input).to_dict())

    def test_document_3(self):
        input = {
            "type": "section",
            "text": {
                "text": "*Sally* has requested you set the deadline for the Nano launch project",
                "type": "mrkdwn",
            },
            "accessory": {
                "type": "datepicker",
                "action_id": "datepicker123",
                "initial_date": "1990-04-28",
                "placeholder": {"type": "plain_text", "text": "Select a date"},
            },
        }
        self.assertDictEqual(input, SectionBlock(**input).to_dict())

    def test_parse(self):
        input = {
            "type": "section",
            "text": {
                "type": "plain_text",
                "text": "This is a plain text section block.",
                "emoji": True,
            },
        }
        self.assertDictEqual(input, SectionBlock(**input).to_dict())

    def test_parse_2(self):
        input = {
            "type": "section",
            "text": {
                "type": "plain_text",
                "text": "This is a plain text section block.",
                "emoji": True,
            },
            "expand": True,
        }
        self.assertDictEqual(input, SectionBlock(**input).to_dict())

    def test_json(self):
        self.assertDictEqual(
            {
                "text": {"text": "some text", "type": "mrkdwn"},
                "block_id": "a_block",
                "type": "section",
            },
            SectionBlock(text="some text", block_id="a_block").to_dict(),
        )

        self.assertDictEqual(
            {
                "text": {"text": "some text", "type": "mrkdwn"},
                "fields": [
                    {"text": "field0", "type": "mrkdwn"},
                    {"text": "field1", "type": "mrkdwn"},
                    {"text": "field2", "type": "mrkdwn"},
                    {"text": "field3", "type": "mrkdwn"},
                    {"text": "field4", "type": "mrkdwn"},
                ],
                "type": "section",
            },
            SectionBlock(text="some text", fields=[f"field{i}" for i in range(5)]).to_dict(),
        )

        button = LinkButtonElement(text="Click me!", url="https://example.com")
        self.assertDictEqual(
            {
                "type": "section",
                "text": {"text": "some text", "type": "mrkdwn"},
                "accessory": button.to_dict(),
            },
            SectionBlock(text="some text", accessory=button).to_dict(),
        )

    def test_text_or_fields_populated(self):
        with self.assertRaises(SlackObjectFormationError):
            SectionBlock().to_dict()

    def test_fields_length(self):
        with self.assertRaises(SlackObjectFormationError):
            SectionBlock(fields=[f"field{i}" for i in range(11)]).to_dict()

    def test_issue_628(self):
        elem = SectionBlock(text="1234567890" * 300)
        elem.to_dict()  # no exception
        with self.assertRaises(SlackObjectFormationError):
            elem = SectionBlock(text="1234567890" * 300 + "a")
            elem.to_dict()

    @classmethod
    def build_slack_block(cls, msg1, msg2, data):
        blocks = [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*{msg1}*:\n{msg2}"},
            },
            {"type": "section", "fields": []},
        ]
        names = list(set(data.keys()) - set("user_comments"))
        fields = [{"type": "mrkdwn", "text": f"*{name}*:\n{data[name]}"} for name in names]
        blocks[1]["fields"] = fields
        return blocks

    @classmethod
    def build_slack_block_native(cls, msg1, msg2, data):
        blocks: List[SectionBlock] = [
            SectionBlock(text=MarkdownTextObject.parse(f"*{msg1}*:\n{msg2}")),
            SectionBlock(fields=[]),
        ]
        names: List[str] = list(set(data.keys()) - set("user_comments"))
        fields = [MarkdownTextObject.parse(f"*{name}*:\n{data[name]}") for name in names]
        blocks[1].fields = fields
        return list(b.to_dict() for b in blocks)

    def test_issue_500(self):
        data = {
            "first": "1",
            "second": "2",
            "third": "3",
            "user_comments": {"first", "other"},
        }
        expected = self.build_slack_block("category", "tech", data)
        actual = self.build_slack_block_native("category", "tech", data)
        self.assertDictEqual({"blocks": expected}, {"blocks": actual})


# ----------------------------------------------
# Divider
# ----------------------------------------------


class DividerBlockTests(unittest.TestCase):
    def test_document(self):
        input = {"type": "divider"}
        self.assertDictEqual(input, DividerBlock(**input).to_dict())

    def test_json(self):
        self.assertDictEqual({"type": "divider"}, DividerBlock().to_dict())
        self.assertDictEqual({"type": "divider"}, DividerBlock(**{"type": "divider"}).to_dict())

    def test_json_with_block_id(self):
        self.assertDictEqual(
            {"type": "divider", "block_id": "foo"},
            DividerBlock(block_id="foo").to_dict(),
        )
        self.assertDictEqual(
            {"type": "divider", "block_id": "foo"},
            DividerBlock(**{"type": "divider", "block_id": "foo"}).to_dict(),
        )


# ----------------------------------------------
# Image
# ----------------------------------------------


class ImageBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "image",
            "title": {
                "type": "plain_text",
                "text": "Please enjoy this photo of a kitten",
            },
            "block_id": "image4",
            "image_url": "http://placekitten.com/500/500",
            "alt_text": "An incredibly cute kitten.",
        }
        self.assertDictEqual(input, ImageBlock(**input).to_dict())

    def test_issue_1369_title_type(self):
        self.assertEqual(
            "plain_text",
            ImageBlock(
                image_url="https://example.com/",
                alt_text="example",
                title="example",
            ).title.type,
        )

        self.assertEqual(
            "plain_text",
            ImageBlock(
                image_url="https://example.com/",
                alt_text="example",
                title={
                    "type": "plain_text",
                    "text": "Please enjoy this photo of a kitten",
                },
            ).title.type,
        )

        self.assertEqual(
            "plain_text",
            ImageBlock(
                image_url="https://example.com/",
                alt_text="example",
                title=PlainTextObject(text="example"),
            ).title.type,
        )

        with self.assertRaises(SlackObjectFormationError):
            self.assertEqual(
                "plain_text",
                ImageBlock(
                    image_url="https://example.com/",
                    alt_text="example",
                    title={
                        "type": "mrkdwn",
                        "text": "Please enjoy this photo of a kitten",
                    },
                ).title.type,
            )

            with self.assertRaises(SlackObjectFormationError):
                self.assertEqual(
                    "plain_text",
                    ImageBlock(
                        image_url="https://example.com/",
                        alt_text="example",
                        title=MarkdownTextObject(text="example"),
                    ).title.type,
                )

    def test_json(self):
        self.assertDictEqual(
            {
                "image_url": "https://example.com",
                "alt_text": "not really an image",
                "type": "image",
            },
            ImageBlock(image_url="https://example.com", alt_text="not really an image").to_dict(),
        )

    def test_image_url_length(self):
        with self.assertRaises(SlackObjectFormationError):
            ImageBlock(image_url=STRING_3001_CHARS, alt_text="text").to_dict()

    def test_alt_text_length(self):
        with self.assertRaises(SlackObjectFormationError):
            ImageBlock(image_url="https://example.com", alt_text=STRING_3001_CHARS).to_dict()

    def test_title_length(self):
        with self.assertRaises(SlackObjectFormationError):
            ImageBlock(image_url="https://example.com", alt_text="text", title=STRING_3001_CHARS).to_dict()

    def test_slack_file(self):
        self.assertDictEqual(
            {
                "slack_file": {"url": "https://example.com"},
                "alt_text": "not really an image",
                "type": "image",
            },
            ImageBlock(slack_file=SlackFile(url="https://example.com"), alt_text="not really an image").to_dict(),
        )
        self.assertDictEqual(
            {
                "slack_file": {"id": "F11111"},
                "alt_text": "not really an image",
                "type": "image",
            },
            ImageBlock(slack_file=SlackFile(id="F11111"), alt_text="not really an image").to_dict(),
        )
        self.assertDictEqual(
            {
                "slack_file": {"url": "https://example.com"},
                "alt_text": "not really an image",
                "type": "image",
            },
            ImageBlock(slack_file={"url": "https://example.com"}, alt_text="not really an image").to_dict(),
        )
        self.assertDictEqual(
            {
                "slack_file": {"id": "F11111"},
                "alt_text": "not really an image",
                "type": "image",
            },
            ImageBlock(slack_file={"id": "F11111"}, alt_text="not really an image").to_dict(),
        )


# ----------------------------------------------
# Actions
# ----------------------------------------------


class ActionsBlockTests(unittest.TestCase):
    def test_document_1(self):
        input = {
            "type": "actions",
            "block_id": "actions1",
            "elements": [
                {
                    "type": "static_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Which witch is the witchiest witch?",
                    },
                    "action_id": "select_2",
                    "options": [
                        {
                            "text": {"type": "plain_text", "text": "Matilda"},
                            "value": "matilda",
                        },
                        {
                            "text": {"type": "plain_text", "text": "Glinda"},
                            "value": "glinda",
                        },
                        {
                            "text": {"type": "plain_text", "text": "Granny Weatherwax"},
                            "value": "grannyWeatherwax",
                        },
                        {
                            "text": {"type": "plain_text", "text": "Hermione"},
                            "value": "hermione",
                        },
                    ],
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Cancel"},
                    "value": "cancel",
                    "action_id": "button_1",
                },
            ],
        }
        self.assertDictEqual(input, ActionsBlock(**input).to_dict())

    def test_document_2(self):
        input = {
            "type": "actions",
            "block_id": "actionblock789",
            "elements": [
                {
                    "type": "datepicker",
                    "action_id": "datepicker123",
                    "initial_date": "1990-04-28",
                    "placeholder": {"type": "plain_text", "text": "Select a date"},
                },
                {
                    "type": "overflow",
                    "options": [
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                            },
                            "value": "value-0",
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                            },
                            "value": "value-1",
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                            },
                            "value": "value-2",
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                            },
                            "value": "value-3",
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                            },
                            "value": "value-4",
                        },
                    ],
                    "action_id": "overflow",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Click Me"},
                    "value": "click_me_123",
                    "action_id": "button",
                },
            ],
        }
        self.assertDictEqual(input, ActionsBlock(**input).to_dict())

    def test_json(self):
        self.elements = [
            ButtonElement(text="Click me", action_id="reg_button", value="1"),
            LinkButtonElement(text="URL Button", url="https://example.com"),
        ]
        self.dict_elements = []
        for e in self.elements:
            self.dict_elements.append(e.to_dict())

        self.assertDictEqual(
            {"elements": self.dict_elements, "type": "actions"},
            ActionsBlock(elements=self.elements).to_dict(),
        )
        with self.assertRaises(SlackObjectFormationError):
            ActionsBlock(elements=self.elements * 13).to_dict()

    def test_element_parsing(self):
        elements = [
            ButtonElement(text="Click me", action_id="reg_button", value="1"),
            StaticSelectElement(options=[Option(value="SelectOption")]),
            ImageElement(image_url="url", alt_text="alt-text"),
            OverflowMenuElement(options=[Option(value="MenuOption1"), Option(value="MenuOption2")]),
        ]
        input = {
            "type": "actions",
            "block_id": "actionblock789",
            "elements": [e.to_dict() for e in elements],
        }
        parsed_elements = ActionsBlock(**input).elements
        self.assertEqual(len(elements), len(parsed_elements))
        for original, parsed in zip(elements, parsed_elements):
            self.assertEqual(type(original), type(parsed))
            self.assertDictEqual(original.to_dict(), parsed.to_dict())


# ----------------------------------------------
# ContextActionsBlock
# ----------------------------------------------


class ContextActionsBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "context_actions",
            "block_id": "context-actions-1",
            "elements": [
                {
                    "type": "feedback_buttons",
                    "action_id": "feedback-action",
                    "positive_button": {"text": {"type": "plain_text", "text": "+1"}, "value": "positive"},
                    "negative_button": {"text": {"type": "plain_text", "text": "-1"}, "value": "negative"},
                },
                {
                    "type": "icon_button",
                    "action_id": "delete-action",
                    "icon": "trash",
                    "text": {"type": "plain_text", "text": "Delete"},
                    "value": "delete",
                },
            ],
        }
        self.assertDictEqual(input, ContextActionsBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_with_feedback_buttons(self):
        feedback_buttons = FeedbackButtonsElement(
            action_id="feedback-action",
            positive_button=FeedbackButtonObject(text="Good", value="positive"),
            negative_button=FeedbackButtonObject(text="Bad", value="negative"),
        )
        block = ContextActionsBlock(elements=[feedback_buttons])
        self.assertEqual(len(block.elements), 1)
        self.assertEqual(block.elements[0].type, "feedback_buttons")

    def test_with_icon_button(self):
        icon_button = IconButtonElement(
            action_id="icon-action", icon="star", text=PlainTextObject(text="Favorite"), value="favorite"
        )
        block = ContextActionsBlock(elements=[icon_button])
        self.assertEqual(len(block.elements), 1)
        self.assertEqual(block.elements[0].type, "icon_button")


# ----------------------------------------------
# Context
# ----------------------------------------------


class ContextBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "context",
            "elements": [
                {
                    "type": "image",
                    "image_url": "https://image.freepik.com/free-photo/red-drawing-pin_1156-445.jpg",
                    "alt_text": "images",
                },
                {"type": "mrkdwn", "text": "Location: **Dogpatch**"},
            ],
        }
        self.assertDictEqual(input, ContextBlock(**input).to_dict())

    def test_basic_json(self):
        self.elements = [
            ImageElement(
                image_url="https://api.slack.com/img/blocks/bkb_template_images/palmtree.png",
                alt_text="palmtree",
            ),
            PlainTextObject(text="Just text"),
        ]
        e = {
            "elements": [
                {
                    "type": "image",
                    "image_url": "https://api.slack.com/img/blocks/bkb_template_images/palmtree.png",
                    "alt_text": "palmtree",
                },
                {"type": "plain_text", "text": "Just text"},
            ],
            "type": "context",
        }
        d = ContextBlock(elements=self.elements).to_dict()
        self.assertDictEqual(e, d)

        with self.assertRaises(SlackObjectFormationError):
            ContextBlock(elements=self.elements * 6).to_dict()


# ----------------------------------------------
# Input
# ----------------------------------------------


class InputBlockTests(unittest.TestCase):
    def test_document(self):
        blocks = [
            {
                "type": "input",
                "element": {"type": "plain_text_input"},
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
            {
                "type": "input",
                "element": {"type": "plain_text_input", "multiline": True},
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
            {
                "type": "input",
                "element": {
                    "type": "datepicker",
                    "initial_date": "1990-04-28",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Select a date",
                        "emoji": True,
                    },
                },
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
            {
                "type": "input",
                "element": {
                    "type": "channels_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Select a channel",
                        "emoji": True,
                    },
                },
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
            {
                "type": "input",
                "element": {
                    "type": "multi_users_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Select users",
                        "emoji": True,
                    },
                },
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
            {
                "type": "input",
                "element": {
                    "type": "checkboxes",
                    "options": [
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                                "emoji": True,
                            },
                            "value": "value-0",
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                                "emoji": True,
                            },
                            "value": "value-1",
                        },
                        {
                            "text": {
                                "type": "plain_text",
                                "text": "*this is plain_text text*",
                                "emoji": True,
                            },
                            "value": "value-2",
                        },
                    ],
                },
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
            {
                "type": "input",
                "element": {
                    "type": "plain_text_input",
                },
                "label": {
                    "type": "plain_text",
                    "text": "Label",
                    "emoji": True,
                },
                "hint": {
                    "type": "plain_text",
                    "text": "some hint",
                    "emoji": True,
                },
            },
            {
                "dispatch_action": True,
                "type": "input",
                "element": {
                    "type": "plain_text_input",
                    "action_id": "plain_text_input-action",
                },
                "label": {"type": "plain_text", "text": "Label", "emoji": True},
            },
        ]
        for input in blocks:
            self.assertDictEqual(input, InputBlock(**input).to_dict())


# ----------------------------------------------
# File
# ----------------------------------------------


class FileBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "file",
            "external_id": "ABCD1",
            "source": "remote",
        }
        self.assertDictEqual(input, FileBlock(**input).to_dict())


# ----------------------------------------------
# Call
# ----------------------------------------------


class CallBlockTests(unittest.TestCase):
    def test_with_real_payload(self):
        self.maxDiff = None
        input = {
            "type": "call",
            "call_id": "R00000000",
            "api_decoration_available": False,
            "call": {
                "v1": {
                    "id": "R00000000",
                    "app_id": "A00000000",
                    "app_icon_urls": {
                        "image_32": "https://www.example.com/",
                        "image_36": "https://www.example.com/",
                        "image_48": "https://www.example.com/",
                        "image_64": "https://www.example.com/",
                        "image_72": "https://www.example.com/",
                        "image_96": "https://www.example.com/",
                        "image_128": "https://www.example.com/",
                        "image_192": "https://www.example.com/",
                        "image_512": "https://www.example.com/",
                        "image_1024": "https://www.example.com/",
                        "image_original": "https://www.example.com/",
                    },
                    "date_start": 12345,
                    "active_participants": [
                        {"slack_id": "U00000000"},
                        {
                            "slack_id": "U00000000",
                            "external_id": "",
                            "avatar_url": "https://www.example.com/",
                            "display_name": "",
                        },
                    ],
                    "all_participants": [
                        {"slack_id": "U00000000"},
                        {
                            "slack_id": "U00000000",
                            "external_id": "",
                            "avatar_url": "https://www.example.com/",
                            "display_name": "",
                        },
                    ],
                    "display_id": "",
                    "join_url": "https://www.example.com/",
                    "name": "",
                    "created_by": "U00000000",
                    "date_end": 12345,
                    "channels": ["C00000000"],
                    "is_dm_call": False,
                    "was_rejected": False,
                    "was_missed": False,
                    "was_accepted": False,
                    "has_ended": False,
                    "desktop_app_join_url": "https://www.example.com/",
                }
            },
        }
        self.assertDictEqual(input, CallBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())


# ----------------------------------------------
# Header
# ----------------------------------------------


class HeaderBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "header",
            "block_id": "budget-header",
            "text": {"type": "plain_text", "text": "Budget Performance"},
        }
        self.assertDictEqual(input, HeaderBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_text_length_150(self):
        input = {
            "type": "header",
            "block_id": "budget-header",
            "text": {"type": "plain_text", "text": "1234567890" * 15},
        }
        HeaderBlock(**input).validate_json()

    def test_text_length_151(self):
        input = {
            "type": "header",
            "block_id": "budget-header",
            "text": {"type": "plain_text", "text": ("1234567890" * 15) + "1"},
        }
        with self.assertRaises(SlackObjectFormationError):
            HeaderBlock(**input).validate_json()


# ----------------------------------------------
# MarkdownBlock
# ----------------------------------------------


class MarkdownBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "markdown",
            "block_id": "introduction",
            "text": "**Welcome!**",
        }
        self.assertDictEqual(input, MarkdownBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_text_length_12000(self):
        input = {
            "type": "markdown",
            "block_id": "numbers",
            "text": "1234567890" * 1200,
        }
        MarkdownBlock(**input).validate_json()

    def test_text_length_12001(self):
        input = {
            "type": "markdown",
            "block_id": "numbers",
            "text": "1234567890" * 1200 + "1",
        }
        with self.assertRaises(SlackObjectFormationError):
            MarkdownBlock(**input).validate_json()


# ----------------------------------------------
# Plan
# ----------------------------------------------


class PlanBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "plan",
            "title": "Thinking completed",
            "tasks": [
                {
                    "task_id": "call_001",
                    "title": "Fetched user profile information",
                    "status": "in_progress",
                    "details": {
                        "type": "rich_text",
                        "elements": [
                            {"type": "rich_text_section", "elements": [{"type": "text", "text": "Searched database..."}]}
                        ],
                    },
                    "output": {
                        "type": "rich_text",
                        "elements": [
                            {"type": "rich_text_section", "elements": [{"type": "text", "text": "Profile data loaded"}]}
                        ],
                    },
                },
                {
                    "task_id": "call_002",
                    "title": "Checked user permissions",
                    "status": "pending",
                },
                {
                    "task_id": "call_003",
                    "title": "Generated comprehensive user report",
                    "status": "complete",
                    "output": {
                        "type": "rich_text",
                        "elements": [
                            {"type": "rich_text_section", "elements": [{"type": "text", "text": "15 data points compiled"}]}
                        ],
                    },
                },
            ],
        }
        self.assertDictEqual(input, PlanBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())


# ----------------------------------------------
# Task card
# ----------------------------------------------


class TaskCardBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "task_card",
            "task_id": "task_1",
            "title": "Fetching weather data",
            "status": "pending",
            "output": {
                "type": "rich_text",
                "elements": [
                    {
                        "type": "rich_text_section",
                        "elements": [{"type": "text", "text": "Found weather data for Chicago from 2 sources"}],
                    }
                ],
            },
            "sources": [
                {"type": "url", "url": "https://weather.com/", "text": "weather.com"},
                {"type": "url", "url": "https://www.accuweather.com/", "text": "accuweather.com"},
            ],
        }
        self.assertDictEqual(input, TaskCardBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_icon(self):
        input = {
            "type": "task_card",
            "task_id": "task_1",
            "title": "Fetching weather data",
            "status": "in_progress",
            "icon": {"type": "icon", "name": "globe"},
        }
        self.assertDictEqual(input, TaskCardBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).icon, SlackIconObject)
        block = TaskCardBlock(
            task_id="task_1",
            title="Fetching weather data",
            status="in_progress",
            icon=SlackIconObject(name="globe"),
        )
        self.assertDictEqual(input, block.to_dict())


# ----------------------------------------------
# Video
# ----------------------------------------------


class VideoBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "video",
            "title": {"type": "plain_text", "text": "How to use Slack.", "emoji": True},
            "title_url": "https://www.youtube.com/watch?v=RRxQQxiM7AA",
            "description": {
                "type": "plain_text",
                "text": "Slack is a new way to communicate with your team. "
                "It's faster, better organized and more secure than email.",
                "emoji": True,
            },
            "video_url": "https://www.youtube.com/embed/RRxQQxiM7AA?feature=oembed&autoplay=1",
            "alt_text": "How to use Slack?",
            "thumbnail_url": "https://i.ytimg.com/vi/RRxQQxiM7AA/hqdefault.jpg",
            "author_name": "Arcado Buendia",
            "provider_name": "YouTube",
            "provider_icon_url": "https://a.slack-edge.com/80588/img/unfurl_icons/youtube.png",
        }
        self.assertDictEqual(input, VideoBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_required(self):
        input = {
            "type": "video",
            "title": {"type": "plain_text", "text": "How to use Slack.", "emoji": True},
            "video_url": "https://www.youtube.com/embed/RRxQQxiM7AA?feature=oembed&autoplay=1",
            "alt_text": "How to use Slack?",
            "thumbnail_url": "https://i.ytimg.com/vi/RRxQQxiM7AA/hqdefault.jpg",
        }
        VideoBlock(**input).validate_json()

    def test_required_error(self):
        # title is missing
        input = {
            "type": "video",
            "video_url": "https://www.youtube.com/embed/RRxQQxiM7AA?feature=oembed&autoplay=1",
            "alt_text": "How to use Slack?",
            "thumbnail_url": "https://i.ytimg.com/vi/RRxQQxiM7AA/hqdefault.jpg",
        }
        with self.assertRaises(SlackObjectFormationError):
            VideoBlock(**input).validate_json()

    def test_title_length_199(self):
        input = {
            "type": "video",
            "title": {
                "type": "plain_text",
                "text": "1234567890" * 19 + "123456789",
            },
            "video_url": "https://www.youtube.com/embed/RRxQQxiM7AA?feature=oembed&autoplay=1",
            "alt_text": "How to use Slack?",
            "thumbnail_url": "https://i.ytimg.com/vi/RRxQQxiM7AA/hqdefault.jpg",
        }
        VideoBlock(**input).validate_json()

    def test_title_length_200(self):
        input = {
            "type": "video",
            "title": {
                "type": "plain_text",
                "text": "1234567890" * 20,
            },
            "video_url": "https://www.youtube.com/embed/RRxQQxiM7AA?feature=oembed&autoplay=1",
            "alt_text": "How to use Slack?",
            "thumbnail_url": "https://i.ytimg.com/vi/RRxQQxiM7AA/hqdefault.jpg",
        }
        with self.assertRaises(SlackObjectFormationError):
            VideoBlock(**input).validate_json()


# ----------------------------------------------
# RichTextBlock
# ----------------------------------------------


class RichTextBlockTests(unittest.TestCase):
    def test_document(self):
        inputs = [
            {
                "type": "rich_text",
                "elements": [
                    {
                        "type": "rich_text_section",
                        "elements": [{"type": "text", "text": "Hello there, I am a basic rich text block!"}],
                    }
                ],
            },
            {
                "type": "rich_text",
                "elements": [
                    {
                        "type": "rich_text_section",
                        "elements": [
                            {"type": "text", "text": "Hello there, "},
                            {"type": "text", "text": "I am a bold rich text block!", "style": {"bold": True}},
                        ],
                    }
                ],
            },
            {
                "type": "rich_text",
                "elements": [
                    {
                        "type": "rich_text_section",
                        "elements": [
                            {"type": "text", "text": "Hello there, "},
                            {"type": "text", "text": "I am an italic rich text block!", "style": {"italic": True}},
                        ],
                    }
                ],
            },
            {
                "type": "rich_text",
                "elements": [
                    {
                        "type": "rich_text_section",
                        "elements": [
                            {"type": "text", "text": "Hello there, "},
                            {"type": "text", "text": "I am a strikethrough rich text block!", "style": {"strike": True}},
                        ],
                    }
                ],
            },
        ]
        for input in inputs:
            self.assertDictEqual(input, RichTextBlock(**input).to_dict())

    def test_complex(self):
        self.maxDiff = None
        dict_block = {
            "type": "rich_text",
            "block_id": "3Uk3Q",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {"type": "text", "text": "Hey!", "style": {"bold": True}},
                        {"type": "text", "text": " this is "},
                        {"type": "text", "text": "very", "style": {"strike": True}},
                        {"type": "text", "text": " rich text "},
                        {"type": "text", "text": "block", "style": {"code": True}},
                        {"type": "text", "text": " "},
                        {"type": "text", "text": "test", "style": {"italic": True}},
                        {"type": "text", "text": " "},
                        {"type": "text", "text": "links", "style": {"underline": True}},
                        {"type": "link", "url": "https://slack.com", "text": "Slack website!"},
                    ],
                },
                {
                    "type": "rich_text_list",
                    "elements": [
                        {"type": "rich_text_section", "elements": [{"type": "text", "text": "a"}]},
                        {"type": "rich_text_section", "elements": [{"type": "text", "text": "b"}]},
                    ],
                    "style": "ordered",
                    "indent": 0,
                    "border": 0,
                },
                {
                    "type": "rich_text_list",
                    "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "bb"}]}],
                    "style": "ordered",
                    "indent": 1,
                    "border": 0,
                },
                {
                    "type": "rich_text_list",
                    "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "BBB"}]}],
                    "style": "ordered",
                    "indent": 2,
                    "border": 0,
                },
                {
                    "type": "rich_text_list",
                    "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "c"}]}],
                    "style": "ordered",
                    "indent": 0,
                    "offset": 2,
                    "border": 0,
                },
                {"type": "rich_text_section", "elements": [{"type": "text", "text": "\n"}]},
                {
                    "type": "rich_text_list",
                    "elements": [
                        {"type": "rich_text_section", "elements": [{"type": "text", "text": "todo"}]},
                        {"type": "rich_text_section", "elements": [{"type": "text", "text": "todo"}]},
                        {"type": "rich_text_section", "elements": [{"type": "text", "text": "todo"}]},
                    ],
                    "style": "bullet",
                    "indent": 0,
                    "border": 0,
                },
                {"type": "rich_text_section", "elements": [{"type": "text", "text": "\n"}]},
                {"type": "rich_text_quote", "elements": [{"type": "text", "text": "this is very important"}]},
                {
                    "type": "rich_text_preformatted",
                    "elements": [{"type": "text", "text": 'print("Hello world")'}],
                    "border": 0,
                },
                {
                    "type": "rich_text_section",
                    "elements": [
                        {"type": "user", "user_id": "WJC6QG0MS"},
                        {"type": "text", "text": " "},
                        {"type": "usergroup", "usergroup_id": "S01BL602YLU"},
                        {"type": "text", "text": " "},
                        {"type": "channel", "channel_id": "C02GD0YEHDJ"},
                        {
                            "type": "date",
                            "timestamp": "1628633089",
                            "format": "{date_long}",
                            "url": "https://slack.com",
                            "fallback": "August 10, 2021",
                        },
                        {"type": "date", "timestamp": "1720710212", "format": "{date_num} at {time}", "fallback": "timey"},
                        {
                            "type": "date",
                            "timestamp": "1628633089",
                            "format": "{date_short_pretty}",
                            "url": "https://slack.com",
                        },
                        {
                            "type": "date",
                            "timestamp": "1628633089",
                            "format": "{ago}",
                        },
                    ],
                },
            ],
        }
        self.assertDictEqual(dict_block, RichTextBlock(**dict_block).to_dict())
        self.assertDictEqual(dict_block, Block.parse(dict_block).to_dict())

        _ = RichTextElementParts
        class_block = RichTextBlock(
            block_id="3Uk3Q",
            elements=[
                RichTextSectionElement(
                    elements=[
                        _.Text(text="Hey!", style=_.TextStyle(bold=True)),
                        _.Text(text=" this is "),
                        _.Text(text="very", style=_.TextStyle(strike=True)),
                        _.Text(text=" rich text "),
                        _.Text(text="block", style=_.TextStyle(code=True)),
                        _.Text(text=" "),
                        _.Text(text="test", style=_.TextStyle(italic=True)),
                        _.Text(text=" "),
                        _.Text(text="links", style=_.TextStyle(underline=True)),
                        _.Link(text="Slack website!", url="https://slack.com"),
                    ]
                ),
                RichTextListElement(
                    elements=[
                        RichTextSectionElement(elements=[_.Text(text="a")]),
                        RichTextSectionElement(elements=[_.Text(text="b")]),
                    ],
                    style="ordered",
                    indent=0,
                    border=0,
                ),
                RichTextListElement(
                    elements=[RichTextSectionElement(elements=[_.Text(text="bb")])],
                    style="ordered",
                    indent=1,
                    border=0,
                ),
                RichTextListElement(
                    elements=[RichTextSectionElement(elements=[_.Text(text="BBB")])],
                    style="ordered",
                    indent=2,
                    border=0,
                ),
                RichTextListElement(
                    elements=[RichTextSectionElement(elements=[_.Text(text="c")])],
                    style="ordered",
                    indent=0,
                    offset=2,
                    border=0,
                ),
                RichTextSectionElement(elements=[_.Text(text="\n")]),
                RichTextListElement(
                    elements=[
                        RichTextSectionElement(elements=[_.Text(text="todo")]),
                        RichTextSectionElement(elements=[_.Text(text="todo")]),
                        RichTextSectionElement(elements=[_.Text(text="todo")]),
                    ],
                    style="bullet",
                    indent=0,
                    border=0,
                ),
                RichTextSectionElement(elements=[_.Text(text="\n")]),
                RichTextQuoteElement(elements=[_.Text(text="this is very important")]),
                RichTextPreformattedElement(
                    elements=[_.Text(text='print("Hello world")')],
                    border=0,
                ),
                RichTextSectionElement(
                    elements=[
                        _.User(user_id="WJC6QG0MS"),
                        _.Text(text=" "),
                        _.UserGroup(usergroup_id="S01BL602YLU"),
                        _.Text(text=" "),
                        _.Channel(channel_id="C02GD0YEHDJ"),
                        _.Date(
                            timestamp="1628633089", format="{date_long}", url="https://slack.com", fallback="August 10, 2021"
                        ),
                        _.Date(timestamp="1720710212", format="{date_num} at {time}", fallback="timey"),
                        _.Date(timestamp="1628633089", format="{date_short_pretty}", url="https://slack.com"),
                        _.Date(timestamp="1628633089", format="{ago}"),
                    ]
                ),
            ],
        )
        self.assertDictEqual(dict_block, class_block.to_dict())

    def test_elements_are_parsed(self):
        dict_block = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [{"type": "text", "text": "Hello there, I am a basic rich text block!"}],
                },
                {
                    "type": "rich_text_quote",
                    "elements": [{"type": "text", "text": "this is very important"}],
                },
                {
                    "type": "rich_text_preformatted",
                    "elements": [{"type": "text", "text": 'print("Hello world")'}],
                },
                {
                    "type": "rich_text_list",
                    "elements": [
                        {"type": "rich_text_section", "elements": [{"type": "text", "text": "a"}]},
                    ],
                },
            ],
        }
        block = RichTextBlock(**dict_block)
        self.assertIsInstance(block.elements[0], RichTextSectionElement)
        self.assertIsInstance(block.elements[0].elements[0], RichTextElementParts.Text)
        self.assertIsInstance(block.elements[1], RichTextQuoteElement)
        self.assertIsInstance(block.elements[1].elements[0], RichTextElementParts.Text)
        self.assertIsInstance(block.elements[2], RichTextPreformattedElement)
        self.assertIsInstance(block.elements[2].elements[0], RichTextElementParts.Text)
        self.assertIsInstance(block.elements[3], RichTextListElement)
        self.assertIsInstance(block.elements[3].elements[0], RichTextSectionElement)
        self.assertIsInstance(block.elements[3].elements[0].elements[0], RichTextElementParts.Text)

    def test_attachment_mention_element_all_fields(self):
        input = {
            "type": "attachment_mention",
            "url": "https://example.com/attachment",
            "text": "Fallback text",
            "app_id": "A0123456789",
            "entity_id": "E0123456789",
            "icon_url": "https://example.com/icon.png",
            "channel_id": "C0123456789",
            "ts": "1234567890.123456",
            "full_size_preview_enabled": True,
            "icon_name": "sf-account",
            "reference_object_type": "record",
            "product_name": "Salesforce",
            "style": {"bold": True},
        }
        self.assertDictEqual(input, RichTextElementParts.AttachmentMention(**input).to_dict())

    def test_attachment_mention_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [{"type": "attachment_mention", "url": "https://example.com/attachment"}],
                }
            ],
        }
        block = RichTextBlock(**input)
        self.assertDictEqual(input, block.to_dict())
        self.assertIsInstance(block.elements[0].elements[0], RichTextElementParts.AttachmentMention)

    def test_attachment_mention_element_validation(self):
        for element, message in [
            (RichTextElementParts.AttachmentMention(url=""), "url attribute must be specified"),
            (
                RichTextElementParts.AttachmentMention(url="https://example.com/attachment", style={"code": True}),
                "style attribute cannot set code on an attachment_mention element",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()

    def test_canvas_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "canvas",
                            "file_id": "F123ABC456",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.Canvas)

    def test_canvas_element_typed(self):
        element = RichTextElementParts.Canvas(
            file_id="F123ABC456",
            label="Project plan",
            hide_title=False,
            section_id="temp:C:ABC123",
            style={"bold": True, "highlight": True, "unlink": True},
            text="Project plan",
            url="https://example.slack.com/docs/T123ABC456/F123ABC456",
            is_skill_invocation=True,
        )
        expected = {
            "type": "canvas",
            "file_id": "F123ABC456",
            "label": "Project plan",
            "hide_title": False,
            "section_id": "temp:C:ABC123",
            "style": {"bold": True, "highlight": True, "unlink": True},
            "text": "Project plan",
            "url": "https://example.slack.com/docs/T123ABC456/F123ABC456",
            "is_skill_invocation": True,
        }
        self.assertDictEqual(expected, element.to_dict())
        self.assertDictEqual(expected, RichTextElementParts.Canvas(**expected).to_dict())

    def test_canvas_element_validation(self):
        with self.assertRaisesRegex(SlackObjectFormationError, re.escape("file_id attribute must be specified")):
            RichTextElementParts.Canvas(file_id="").to_dict()
        for style in [RichTextElementParts.TextStyle(code=True), {"code": True}]:
            with self.subTest(style=style):
                with self.assertRaisesRegex(
                    SlackObjectFormationError, re.escape("style attribute cannot set code on a canvas element")
                ):
                    RichTextElementParts.Canvas(file_id="F123ABC456", style=style).to_dict()

    def test_canvas_message_unfurl_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "canvas_message_unfurl",
                            "root_message_ts": "1783613573",
                            "root_message_channel": "CABCDEFGHI",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.CanvasMessageUnfurl)

    def test_canvas_message_unfurl_element_all_fields(self):
        input = {
            "type": "canvas_message_unfurl",
            "root_message_ts": "1783613573",
            "root_message_channel": "CABCDEFGHI",
            "style": {"bold": True, "highlight": True, "underline": True},
        }
        self.assertDictEqual(input, RichTextElementParts.CanvasMessageUnfurl(**input).to_dict())

    def test_canvas_message_unfurl_element_validation(self):
        for element, message in [
            (
                RichTextElementParts.CanvasMessageUnfurl(root_message_ts="", root_message_channel="CABCDEFGHI"),
                "root_message_ts attribute must be specified",
            ),
            (
                RichTextElementParts.CanvasMessageUnfurl(root_message_ts="1783613573", root_message_channel=""),
                "root_message_channel attribute must be specified",
            ),
            (
                RichTextElementParts.CanvasMessageUnfurl(
                    root_message_ts="1783613573", root_message_channel="CABCDEFGHI", style={"code": True}
                ),
                "style attribute cannot set code on a canvas_message_unfurl element",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()

    def test_canvas_user_mention_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "canvas_user_mention",
                            "user_id": "U123ABC456",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.CanvasUserMention)

    def test_canvas_user_mention_element_all_fields(self):
        input = {
            "type": "canvas_user_mention",
            "user_id": "U123ABC456",
            "thread_id": "1720710200.123456",
            "style": {"bold": True, "highlight": True, "unlink": True},
        }
        self.assertDictEqual(input, RichTextElementParts.CanvasUserMention(**input).to_dict())

    def test_canvas_user_mention_element_validation(self):
        for element, message in [
            (RichTextElementParts.CanvasUserMention(user_id=""), "user_id attribute must be specified"),
            (
                RichTextElementParts.CanvasUserMention(user_id="U123ABC456", style={"code": True}),
                "style attribute cannot set code on a canvas_user_mention element",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()

    def test_citation_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "citation",
                            "url": "https://example.com/source",
                            "text": "Source title",
                            "index": 1,
                            "details": {
                                "citation_type": "file",
                                "descriptor": "Team canvas",
                                "file_id": "F0ABCDEFG12",
                            },
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.Citation)

    def test_citation_element_all_fields(self):
        input = {
            "type": "citation",
            "url": "https://example.com/source",
            "text": "Source title",
            "index": 1,
            "details": {
                "citation_type": "web",
                "display_name": "Example",
                "title": "Source title",
                "snippet": "A snippet from the source.",
            },
            "from_llm": True,
            "is_slack_url": False,
        }
        self.assertDictEqual(input, RichTextElementParts.Citation(**input).to_dict())

    def test_citation_element_details_typed(self):
        for details, expected in [
            (
                RichTextElementParts.CitationExternalDetails(
                    app_name="Example App",
                    app_icon_url="https://example.com/icon.png",
                ),
                {
                    "citation_type": "external",
                    "app_name": "Example App",
                    "app_icon_url": "https://example.com/icon.png",
                },
            ),
            (
                RichTextElementParts.CitationFileDetails(
                    file_id="F0ABCDEFG12",
                    descriptor="Team canvas",
                ),
                {
                    "citation_type": "file",
                    "descriptor": "Team canvas",
                    "file_id": "F0ABCDEFG12",
                },
            ),
            (
                RichTextElementParts.CitationMemoryDetails(
                    memory_id="M123ABC456",
                ),
                {
                    "citation_type": "memory",
                    "memory_id": "M123ABC456",
                },
            ),
            (
                RichTextElementParts.CitationMessageDetails(
                    channel="C123ABC456",
                    message_ts="1720710212.123456",
                ),
                {
                    "citation_type": "message",
                    "channel": "C123ABC456",
                    "message_ts": "1720710212.123456",
                },
            ),
            (
                RichTextElementParts.CitationWebDetails(
                    display_name="Example",
                    title="Source title",
                    snippet="A snippet from the source.",
                ),
                {
                    "citation_type": "web",
                    "display_name": "Example",
                    "title": "Source title",
                    "snippet": "A snippet from the source.",
                },
            ),
        ]:
            with self.subTest(citation_type=expected["citation_type"]):
                element = RichTextElementParts.Citation(
                    url="https://example.com/source",
                    text="Source title",
                    index=1,
                    details=details,
                )
                self.assertDictEqual(
                    {
                        "type": "citation",
                        "url": "https://example.com/source",
                        "text": "Source title",
                        "index": 1,
                        "details": expected,
                    },
                    element.to_dict(),
                )

    def test_citation_element_details_without_optional_fields(self):
        for details, expected in [
            (
                RichTextElementParts.CitationFileDetails(file_id="F0ABCDEFG12"),
                {"citation_type": "file", "file_id": "F0ABCDEFG12"},
            ),
            (
                RichTextElementParts.CitationWebDetails(display_name="Example"),
                {"citation_type": "web", "display_name": "Example"},
            ),
        ]:
            with self.subTest(citation_type=expected["citation_type"]):
                self.assertDictEqual(expected, details.to_dict())

    def test_citation_element_validation(self):
        details = {"citation_type": "file", "file_id": "F0ABCDEFG12"}
        for element, message in [
            (
                RichTextElementParts.Citation(url="", text="Source title", details=details),
                "url attribute must be specified",
            ),
            (
                RichTextElementParts.Citation(url="https://example.com/source", text="", details=details),
                "text attribute must be specified",
            ),
            (
                RichTextElementParts.Citation(url="https://example.com/source", text="Source title", details={}),
                "details attribute must be specified",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()

    def test_citation_element_without_index(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "citation",
                            "url": "https://example.com/source",
                            "text": "Source title",
                            "details": {
                                "citation_type": "file",
                                "file_id": "F0ABCDEFG12",
                            },
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertNotIn("index", Block.parse(input).to_dict()["elements"][0]["elements"][0])

    def test_file_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "file",
                            "file_id": "F123ABC456",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.File)

    def test_file_element_all_fields(self):
        input = {
            "type": "file",
            "file_id": "F123ABC456",
            "style": {"bold": True, "highlight": True, "unlink": True},
            "text": "Quarterly report",
            "url": "https://example.slack.com/files/U123ABC456/F123ABC456/quarterly_report.pdf",
            "is_skill_invocation": True,
        }
        self.assertDictEqual(input, RichTextElementParts.File(**input).to_dict())

    def test_file_element_validation(self):
        with self.assertRaisesRegex(SlackObjectFormationError, re.escape("file_id attribute must be specified")):
            RichTextElementParts.File(file_id="").to_dict()
        for style in [RichTextElementParts.TextStyle(code=True), {"code": True}]:
            with self.subTest(style=style):
                with self.assertRaisesRegex(
                    SlackObjectFormationError, re.escape("style attribute cannot set code on a file element")
                ):
                    RichTextElementParts.File(file_id="F123ABC456", style=style).to_dict()

    def test_list_record_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "list_record",
                            "file_id": "F123ABC456",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.ListRecord)

    def test_list_record_element_all_fields(self):
        input = {
            "type": "list_record",
            "file_id": "F123ABC456",
            "record_id": "Rec123ABC456",
            "view_id": "View123ABC456",
            "style": {"bold": True, "highlight": True, "unlink": True},
            "text": "Launch checklist",
            "url": "https://example.slack.com/lists/T123ABC456/F123ABC456?record_id=Rec123ABC456",
        }
        self.assertDictEqual(input, RichTextElementParts.ListRecord(**input).to_dict())

    def test_list_record_element_validation(self):
        with self.assertRaisesRegex(SlackObjectFormationError, re.escape("file_id attribute must be specified")):
            RichTextElementParts.ListRecord(file_id="").to_dict()
        for style in [RichTextElementParts.TextStyle(code=True), {"code": True}]:
            with self.subTest(style=style):
                with self.assertRaisesRegex(
                    SlackObjectFormationError, re.escape("style attribute cannot set code on a list_record element")
                ):
                    RichTextElementParts.ListRecord(file_id="F123ABC456", style=style).to_dict()

    def test_message_mention_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "message_mention",
                            "channel_id": "C123ABC456",
                            "message_ts": "1720710212.123456",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.MessageMention)

    def test_message_mention_element_all_fields(self):
        input = {
            "type": "message_mention",
            "channel_id": "C123ABC456",
            "message_ts": "1720710212.123456",
            "author_id": "U123ABC456",
            "thread_ts": "1720710200.123456",
            "style": {"bold": True, "highlight": True, "unlink": True},
            "text": "Project update",
            "url": "https://example.slack.com/archives/C123ABC456/p1720710212123456",
        }
        self.assertDictEqual(input, RichTextElementParts.MessageMention(**input).to_dict())

    def test_message_mention_element_validation(self):
        for element, message in [
            (
                RichTextElementParts.MessageMention(channel_id="", message_ts="1720710212.123456"),
                "channel_id attribute must be specified",
            ),
            (
                RichTextElementParts.MessageMention(channel_id="C123ABC456", message_ts=""),
                "message_ts attribute must be specified",
            ),
            (
                RichTextElementParts.MessageMention(
                    channel_id="C123ABC456", message_ts="1720710212.123456", style={"code": True}
                ),
                "style attribute cannot set code on a message_mention element",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()

    def test_parsing_empty_block_elements(self):
        empty_element_block = {
            "block_id": "my-block",
            "type": "rich_text",
            "elements": [
                {"type": "rich_text_section", "elements": []},
                {"type": "rich_text_list", "style": "bullet", "elements": []},
                {"type": "rich_text_preformatted", "elements": []},
                {"type": "rich_text_quote", "elements": []},
            ],
        }
        block = RichTextBlock(**empty_element_block)
        self.assertIsInstance(block.elements[0], RichTextSectionElement)
        self.assertIsNotNone(block.elements[0].elements)
        self.assertIsNotNone(block.elements[1].elements)
        self.assertIsNotNone(block.elements[2].elements)
        self.assertIsNotNone(block.elements[3].elements)

        block_dict = block.to_dict()
        self.assertIsNotNone(block_dict["elements"][0].get("elements"))
        self.assertIsNotNone(block_dict["elements"][1].get("elements"))
        self.assertIsNotNone(block_dict["elements"][2].get("elements"))
        self.assertIsNotNone(block_dict["elements"][3].get("elements"))

    def test_preformatted_element_language(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_preformatted",
                    "elements": [{"type": "text", "text": 'print("Hello world")'}],
                    "border": 0,
                    "language": "python",
                }
            ],
        }
        block = RichTextBlock(**input)
        self.assertDictEqual(input, block.to_dict())
        self.assertIsInstance(block.elements[0], RichTextPreformattedElement)
        self.assertEqual(block.elements[0].language, "python")

    def test_salesforce_data_field_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "salesforce_data_field",
                            "salesforce_record_id": "001ABC456DEF789",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.SalesforceDataField)

    def test_salesforce_data_field_element_all_fields(self):
        input = {
            "type": "salesforce_data_field",
            "salesforce_record_id": "001ABC456DEF789",
            "salesforce_field_label": "Annual Revenue",
            "salesforce_field_api_name": "AnnualRevenue",
            "salesforce_include_field_label": True,
            "style": {"bold": True, "highlight": True, "unlink": True},
        }
        self.assertDictEqual(input, RichTextElementParts.SalesforceDataField(**input).to_dict())

    def test_salesforce_data_field_element_validation(self):
        with self.assertRaisesRegex(
            SlackObjectFormationError, re.escape("salesforce_record_id attribute must be specified")
        ):
            RichTextElementParts.SalesforceDataField(salesforce_record_id="").to_dict()
        for style in [RichTextElementParts.TextStyle(code=True), {"code": True}]:
            with self.subTest(style=style):
                with self.assertRaisesRegex(
                    SlackObjectFormationError,
                    re.escape("style attribute cannot set code on a salesforce_data_field element"),
                ):
                    RichTextElementParts.SalesforceDataField(salesforce_record_id="001ABC456DEF789", style=style).to_dict()

    def test_tag_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "tag",
                            "text": "In progress",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.Tag)

    def test_tag_element_all_fields(self):
        input = {
            "type": "tag",
            "text": "In progress",
            "color": "blue",
            "style": {"bold": True, "highlight": True, "unlink": True},
        }
        self.assertDictEqual(input, RichTextElementParts.Tag(**input).to_dict())

    def test_tag_element_validation(self):
        with self.assertRaisesRegex(SlackObjectFormationError, re.escape("text attribute must be specified")):
            RichTextElementParts.Tag(text="").to_dict()
        self.assertEqual(
            {"type": "tag", "text": "In progress", "color": "pink"},
            RichTextElementParts.Tag(text="In progress", color="pink").to_dict(),
        )
        for style in [RichTextElementParts.TextStyle(code=True), {"code": True}]:
            with self.subTest(style=style):
                with self.assertRaisesRegex(
                    SlackObjectFormationError, re.escape("style attribute cannot set code on a tag element")
                ):
                    RichTextElementParts.Tag(text="In progress", style=style).to_dict()

    def test_text_style_highlight_and_unlink(self):
        element = RichTextElementParts.Text(
            text="Hello",
            style=RichTextElementParts.TextStyle(client_highlight=True, highlight=True, unlink=True),
        )
        expected = {
            "type": "text",
            "text": "Hello",
            "style": {"client_highlight": True, "highlight": True, "unlink": True},
        }
        self.assertDictEqual(expected, element.to_dict())

    def test_work_object_mention_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "work_object_mention",
                            "entity_id": "E123ABC456",
                            "app_id": "A123ABC456",
                            "text": "Work object",
                            "url": "https://example.com/work-object",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.WorkObjectMention)

    def test_work_object_mention_element_all_fields(self):
        input = {
            "type": "work_object_mention",
            "entity_id": "E123ABC456",
            "app_id": "A123ABC456",
            "text": "Work object",
            "url": "https://example.com/work-object",
            "icon_url": "https://example.com/icon.png",
            "full_size_preview_enabled": True,
            "product_name": "Example Product",
            "style": {"bold": True, "highlight": True, "unlink": True},
        }
        self.assertDictEqual(input, RichTextElementParts.WorkObjectMention(**input).to_dict())

    def test_work_object_mention_element_validation(self):
        for element, message in [
            (
                RichTextElementParts.WorkObjectMention(
                    entity_id="", app_id="A123ABC456", text="Work object", url="https://example.com/work-object"
                ),
                "entity_id attribute must be specified",
            ),
            (
                RichTextElementParts.WorkObjectMention(
                    entity_id="E123ABC456", app_id="", text="Work object", url="https://example.com/work-object"
                ),
                "app_id attribute must be specified",
            ),
            (
                RichTextElementParts.WorkObjectMention(
                    entity_id="E123ABC456", app_id="A123ABC456", text="", url="https://example.com/work-object"
                ),
                "text attribute must be specified",
            ),
            (
                RichTextElementParts.WorkObjectMention(
                    entity_id="E123ABC456", app_id="A123ABC456", text="Work object", url=""
                ),
                "url attribute must be specified",
            ),
            (
                RichTextElementParts.WorkObjectMention(
                    entity_id="E123ABC456",
                    app_id="A123ABC456",
                    text="Work object",
                    url="https://example.com/work-object",
                    style={"code": True},
                ),
                "style attribute cannot set code on a work_object_mention element",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()

    def test_workflow_mention_element(self):
        input = {
            "type": "rich_text",
            "elements": [
                {
                    "type": "rich_text_section",
                    "elements": [
                        {
                            "type": "workflow_mention",
                            "workflow_id": "Wf123ABC456",
                            "function_trigger_id": "Ft123ABC456",
                            "text": "Run workflow",
                        }
                    ],
                }
            ],
        }
        self.assertDictEqual(input, RichTextBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(Block.parse(input).elements[0].elements[0], RichTextElementParts.WorkflowMention)

    def test_workflow_mention_element_all_fields(self):
        input = {
            "type": "workflow_mention",
            "workflow_id": "Wf123ABC456",
            "function_trigger_id": "Ft123ABC456",
            "text": "Run workflow",
            "url": "https://slack.com/shortcuts/Ft123ABC456/abc123",
            "channel_id": "C123ABC456",
            "ts": "1234567890.123456",
            "style": {"bold": True, "highlight": True, "unlink": True},
        }
        self.assertDictEqual(input, RichTextElementParts.WorkflowMention(**input).to_dict())

    def test_workflow_mention_element_validation(self):
        for element, message in [
            (
                RichTextElementParts.WorkflowMention(workflow_id="", function_trigger_id="Ft123ABC456", text="Run workflow"),
                "workflow_id attribute must be specified",
            ),
            (
                RichTextElementParts.WorkflowMention(workflow_id="Wf123ABC456", function_trigger_id="", text="Run workflow"),
                "function_trigger_id attribute must be specified",
            ),
            (
                RichTextElementParts.WorkflowMention(workflow_id="Wf123ABC456", function_trigger_id="Ft123ABC456", text=""),
                "text attribute must be specified",
            ),
            (
                RichTextElementParts.WorkflowMention(
                    workflow_id="Wf123ABC456",
                    function_trigger_id="Ft123ABC456",
                    text="Run workflow",
                    style={"code": True},
                ),
                "style attribute cannot set code on a workflow_mention element",
            ),
        ]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    element.to_dict()


class ActionCellObjectTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "action_cell",
            "element": {
                "type": "button",
                "text": {
                    "type": "plain_text",
                    "text": "Mark done",
                },
                "action_id": "mark_done",
                "value": "task_123",
            },
            "fallback": {
                "type": "raw_text",
                "text": "Open",
            },
        }
        self.assertDictEqual(input, ActionCellObject(**input).to_dict())

    def test_with_object_helpers(self):
        obj = ActionCellObject(
            element=ButtonElement(text="Mark done", action_id="mark_done", value="task_123"),
            fallback=RawTextObject(text="Open"),
        )
        expected = {
            "type": "action_cell",
            "element": {
                "type": "button",
                "text": {"type": "plain_text", "text": "Mark done", "emoji": True},
                "action_id": "mark_done",
                "value": "task_123",
            },
            "fallback": {"type": "raw_text", "text": "Open"},
        }
        self.assertDictEqual(expected, obj.to_dict())

    def test_element_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            ActionCellObject(element=None).to_dict()


# ----------------------------------------------
# RawNumberObject
# ----------------------------------------------


class RawNumberObjectTests(unittest.TestCase):
    def test_basic_creation(self):
        obj = RawNumberObject(value=42, text="42")
        expected = {"type": "raw_number", "value": 42, "text": "42"}
        self.assertDictEqual(expected, obj.to_dict())

    def test_float_value(self):
        obj = RawNumberObject(value=3.14, text="3.14")
        expected = {"type": "raw_number", "value": 3.14, "text": "3.14"}
        self.assertDictEqual(expected, obj.to_dict())

    def test_text_length_validation_min(self):
        with self.assertRaises(SlackObjectFormationError):
            RawNumberObject(value=0, text="").to_dict()

    def test_text_length_validation_at_min(self):
        obj = RawNumberObject(value=1, text="1")
        self.assertEqual(obj.to_dict()["text"], "1")

    def test_attributes(self):
        obj = RawNumberObject(value=42, text="42")
        self.assertEqual(obj.attributes, {"value", "text", "type"})


# ----------------------------------------------
# RawTextObject
# ----------------------------------------------


class RawTextObjectTests(unittest.TestCase):
    def test_basic_creation(self):
        """Test basic RawTextObject creation"""
        obj = RawTextObject(text="Hello")
        expected = {"type": "raw_text", "text": "Hello"}
        self.assertDictEqual(expected, obj.to_dict())

    def test_from_str(self):
        """Test RawTextObject.from_str() helper"""
        obj = RawTextObject.from_str("Test text")
        expected = {"type": "raw_text", "text": "Test text"}
        self.assertDictEqual(expected, obj.to_dict())

    def test_direct_from_string(self):
        """Test RawTextObject.direct_from_string() helper"""
        result = RawTextObject.direct_from_string("Direct text")
        expected = {"type": "raw_text", "text": "Direct text"}
        self.assertDictEqual(expected, result)

    def test_text_length_validation_min(self):
        """Test that empty text fails validation"""
        with self.assertRaises(SlackObjectFormationError):
            RawTextObject(text="").to_dict()

    def test_text_length_validation_at_min(self):
        """Test that text with 1 character passes validation"""
        obj = RawTextObject(text="a")
        obj.to_dict()  # Should not raise

    def test_attributes(self):
        """Test that RawTextObject only has text and type attributes"""
        obj = RawTextObject(text="Test")
        self.assertEqual(obj.attributes, {"text", "type"})
        # Should not have emoji attribute like PlainTextObject
        self.assertNotIn("emoji", obj.to_dict())


class SlackIconObjectTests(unittest.TestCase):
    def test_document(self):
        input = {"type": "icon", "name": "star-filled"}
        self.assertDictEqual(input, SlackIconObject(**input).to_dict())
        self.assertDictEqual(input, SlackIconObject(name="star-filled").to_dict())

    def test_new_icon_name(self):
        self.assertDictEqual({"type": "icon", "name": "telescope"}, SlackIconObject(name="telescope").to_dict())

    def test_name_validation(self):
        with self.assertRaisesRegex(SlackObjectFormationError, re.escape("name attribute must be specified")):
            SlackIconObject(name="").to_dict()


# ----------------------------------------------
# Table
# ----------------------------------------------


class TableBlockTests(unittest.TestCase):
    def test_document(self):
        """Test basic table block from Slack documentation example"""
        input = {
            "type": "table",
            "column_settings": [{"is_wrapped": True}, {"align": "right"}],
            "rows": [
                [{"type": "raw_text", "text": "Header A"}, {"type": "raw_text", "text": "Header B"}],
                [{"type": "raw_text", "text": "Data 1A"}, {"type": "raw_text", "text": "Data 1B"}],
                [{"type": "raw_text", "text": "Data 2A"}, {"type": "raw_text", "text": "Data 2B"}],
            ],
        }
        self.assertDictEqual(input, TableBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_with_rich_text(self):
        """Test table block with rich_text cells"""
        input = {
            "type": "table",
            "column_settings": [{"is_wrapped": True}, {"align": "right"}],
            "rows": [
                [{"type": "raw_text", "text": "Header A"}, {"type": "raw_text", "text": "Header B"}],
                [
                    {"type": "raw_text", "text": "Data 1A"},
                    {
                        "type": "rich_text",
                        "elements": [
                            {
                                "type": "rich_text_section",
                                "elements": [{"text": "Data 1B", "type": "link", "url": "https://slack.com"}],
                            }
                        ],
                    },
                ],
            ],
        }
        self.assertDictEqual(input, TableBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_with_raw_number(self):
        """Test table block with raw_number cells"""
        input = {
            "type": "table",
            "rows": [
                [{"type": "raw_text", "text": "Widgets"}, {"type": "raw_number", "value": 42, "text": "42"}],
                [
                    {
                        "type": "rich_text",
                        "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "Gadgets"}]}],
                    },
                    {"type": "raw_number", "value": 7, "text": "7"},
                ],
            ],
        }
        self.assertDictEqual(input, TableBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_with_raw_number_cell_objects(self):
        """Test table using typed RawNumberObject cells"""
        block = TableBlock(
            rows=[[RawTextObject(text="Count"), RawNumberObject(value=42, text="42")]],
        )
        expected = {
            "type": "table",
            "rows": [[{"type": "raw_text", "text": "Count"}, {"type": "raw_number", "value": 42, "text": "42"}]],
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_minimal_table(self):
        """Test table with only required fields"""
        input = {
            "type": "table",
            "rows": [[{"type": "raw_text", "text": "Cell"}]],
        }
        self.assertDictEqual(input, TableBlock(**input).to_dict())

    def test_with_block_id(self):
        """Test table block with block_id"""
        input = {
            "type": "table",
            "block_id": "table-123",
            "rows": [
                [{"type": "raw_text", "text": "A"}, {"type": "raw_text", "text": "B"}],
                [{"type": "raw_text", "text": "1"}, {"type": "raw_text", "text": "2"}],
            ],
        }
        self.assertDictEqual(input, TableBlock(**input).to_dict())

    def test_with_column_settings_objects(self):
        """Test table using typed TableBlockColumnSettings objects"""
        block = TableBlock(
            rows=[[{"type": "raw_text", "text": "A"}, {"type": "raw_text", "text": "B"}]],
            column_settings=[
                TableBlockColumnSettings(align="right", is_wrapped=True),
                TableBlockColumnSettings(align="left"),
            ],
        )
        expected = {
            "type": "table",
            "column_settings": [{"align": "right", "is_wrapped": True}, {"align": "left"}],
            "rows": [[{"type": "raw_text", "text": "A"}, {"type": "raw_text", "text": "B"}]],
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_with_rich_text_cell_objects(self):
        """Test table using typed RichTextBlock objects"""
        cell = RichTextBlock(elements=[RichTextSectionElement(elements=[RichTextElementParts.Text(text="Hello")])])
        block = TableBlock(
            rows=[
                [RawTextObject(text="Header"), cell],
            ],
        )
        expected = {
            "type": "table",
            "rows": [
                [
                    {"type": "raw_text", "text": "Header"},
                    {
                        "type": "rich_text",
                        "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "Hello"}]}],
                    },
                ]
            ],
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_mixed_typed_and_dict_cells(self):
        """Test table accepts a mix of typed objects and plain dicts"""
        block = TableBlock(
            rows=[
                [RawTextObject(text="Col A"), RawTextObject(text="Col B")],
                [
                    {"type": "raw_text", "text": "Data"},
                    RichTextBlock(elements=[{"type": "rich_text_section", "elements": [{"type": "text", "text": "rich"}]}]),
                ],
            ],
            column_settings=[TableBlockColumnSettings(align="left"), {"align": "right"}],
        )
        expected = {
            "type": "table",
            "column_settings": [{"align": "left"}, {"align": "right"}],
            "rows": [
                [{"type": "raw_text", "text": "Col A"}, {"type": "raw_text", "text": "Col B"}],
                [
                    {"type": "raw_text", "text": "Data"},
                    {
                        "type": "rich_text",
                        "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "rich"}]}],
                    },
                ],
            ],
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_column_settings_variations(self):
        """Test various column_settings configurations"""
        # Left align
        input1 = {
            "type": "table",
            "column_settings": [{"align": "left"}],
            "rows": [[{"type": "raw_text", "text": "Left"}]],
        }
        self.assertDictEqual(input1, TableBlock(**input1).to_dict())

        # Center align
        input2 = {
            "type": "table",
            "column_settings": [{"align": "center"}],
            "rows": [[{"type": "raw_text", "text": "Center"}]],
        }
        self.assertDictEqual(input2, TableBlock(**input2).to_dict())

        # With wrapping
        input3 = {
            "type": "table",
            "column_settings": [{"is_wrapped": False}],
            "rows": [[{"type": "raw_text", "text": "No wrap"}]],
        }
        self.assertDictEqual(input3, TableBlock(**input3).to_dict())

        # Combined settings
        input4 = {
            "type": "table",
            "column_settings": [{"align": "center", "is_wrapped": True}],
            "rows": [[{"type": "raw_text", "text": "Both"}]],
        }
        self.assertDictEqual(input4, TableBlock(**input4).to_dict())

    def test_column_settings_with_none(self):
        """Test column_settings with None to skip columns"""
        input = {
            "type": "table",
            "column_settings": [{"align": "left"}, None, {"align": "right"}],
            "rows": [
                [
                    {"type": "raw_text", "text": "Left"},
                    {"type": "raw_text", "text": "Default"},
                    {"type": "raw_text", "text": "Right"},
                ]
            ],
        }
        self.assertDictEqual(input, TableBlock(**input).to_dict())

    def test_rows_validation(self):
        """Test that rows validation works correctly"""
        # Empty rows should fail validation
        with self.assertRaises(SlackObjectFormationError):
            TableBlock(rows=[]).to_dict()

    def test_multi_row_table(self):
        """Test table with multiple rows"""
        input = {
            "type": "table",
            "rows": [
                [{"type": "raw_text", "text": "Name"}, {"type": "raw_text", "text": "Age"}],
                [{"type": "raw_text", "text": "Alice"}, {"type": "raw_text", "text": "30"}],
                [{"type": "raw_text", "text": "Bob"}, {"type": "raw_text", "text": "25"}],
                [{"type": "raw_text", "text": "Charlie"}, {"type": "raw_text", "text": "35"}],
            ],
        }
        block = TableBlock(**input)
        self.assertEqual(len(block.rows), 4)
        self.assertDictEqual(input, block.to_dict())

    def test_with_raw_text_object_helper(self):
        """Test table using RawTextObject helper class"""
        # Create table using RawTextObject helper
        block = TableBlock(
            rows=[
                [RawTextObject(text="Product").to_dict(), RawTextObject(text="Price").to_dict()],
                [RawTextObject(text="Widget").to_dict(), RawTextObject(text="$10").to_dict()],
                [RawTextObject(text="Gadget").to_dict(), RawTextObject(text="$20").to_dict()],
            ],
            column_settings=[{"is_wrapped": True}, {"align": "right"}],
        )

        expected = {
            "type": "table",
            "column_settings": [{"is_wrapped": True}, {"align": "right"}],
            "rows": [
                [{"type": "raw_text", "text": "Product"}, {"type": "raw_text", "text": "Price"}],
                [{"type": "raw_text", "text": "Widget"}, {"type": "raw_text", "text": "$10"}],
                [{"type": "raw_text", "text": "Gadget"}, {"type": "raw_text", "text": "$20"}],
            ],
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_row_count_validation(self):
        row = [{"type": "raw_text", "text": "Cell"}]
        TableBlock(rows=[row] * 100).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            TableBlock(rows=[row] * 101).to_dict()

    def test_cell_count_validation(self):
        cell = {"type": "raw_text", "text": "Cell"}
        TableBlock(rows=[[cell] * 20]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            TableBlock(rows=[[cell] * 21]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            TableBlock(rows=[[cell], [cell] * 21]).to_dict()


class DataVisualizationBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "data_visualization",
            "title": "My Favorite Candy Bars",
            "chart": {
                "type": "pie",
                "segments": [
                    {"label": "Kit Kat", "value": 45},
                    {"label": "Twix", "value": 28},
                    {"label": "Crunch", "value": 18},
                    {"label": "Milky Way", "value": 9},
                ],
            },
        }
        self.assertDictEqual(input, DataVisualizationBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(DataVisualizationBlock(**input).chart.segments[0], DataVisualizationSegment)

    def test_typed_objects(self):
        block = DataVisualizationBlock(
            title="Revenue",
            chart=DataVisualizationChart(
                type="bar",
                series=[
                    DataVisualizationSeries(
                        name="Revenue",
                        data=[
                            DataVisualizationDataPoint(label="Q1", value=100),
                            DataVisualizationDataPoint(label="Q2", value=150),
                        ],
                    ),
                ],
                axis_config=DataVisualizationAxisConfig(categories=["Q1", "Q2"], x_label="Quarter"),
            ),
        )
        expected = {
            "type": "data_visualization",
            "title": "Revenue",
            "chart": {
                "type": "bar",
                "series": [
                    {
                        "name": "Revenue",
                        "data": [
                            {"label": "Q1", "value": 100},
                            {"label": "Q2", "value": 150},
                        ],
                    },
                ],
                "axis_config": {"categories": ["Q1", "Q2"], "x_label": "Quarter"},
            },
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_bar_chart_with_block_id(self):
        input = {
            "type": "data_visualization",
            "block_id": "data-viz-123",
            "title": "Revenue vs cost",
            "chart": {
                "type": "bar",
                "series": [
                    {
                        "name": "Revenue",
                        "data": [
                            {"label": "Q1", "value": 100},
                            {"label": "Q2", "value": 150},
                        ],
                    },
                    {
                        "name": "Cost",
                        "data": [
                            {"label": "Q1", "value": 80},
                            {"label": "Q2", "value": 90},
                        ],
                    },
                ],
                "axis_config": {
                    "categories": ["Q1", "Q2"],
                    "x_label": "Quarter",
                    "y_label": "USD (thousands)",
                },
            },
        }
        self.assertDictEqual(input, DataVisualizationBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_line_chart(self):
        input = {
            "type": "data_visualization",
            "title": "Net change",
            "chart": {
                "type": "line",
                "series": [
                    {
                        "name": "Change",
                        "data": [
                            {"label": "Jan", "value": -10},
                            {"label": "Feb", "value": 5},
                        ],
                    },
                ],
                "axis_config": {"categories": ["Jan", "Feb"]},
            },
        }
        self.assertDictEqual(input, DataVisualizationBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_title_required(self):
        with self.assertRaises(TypeError):
            DataVisualizationBlock(chart={"type": "pie", "segments": [{"label": "A", "value": 1}]})

    def test_chart_required(self):
        with self.assertRaises(TypeError):
            DataVisualizationBlock(title="No chart")

    def test_title_length_validation(self):
        chart = {"type": "pie", "segments": [{"label": "A", "value": 1}]}
        with self.assertRaises(SlackObjectFormationError):
            DataVisualizationBlock(title="a" * 51, chart=chart).to_dict()
        DataVisualizationBlock(title="a" * 50, chart=chart).to_dict()

    def test_chart_type_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            DataVisualizationBlock(
                title="Bad chart",
                chart={"type": "scatter", "segments": [{"label": "A", "value": 1}]},
            ).to_dict()

    def test_title_empty_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            DataVisualizationBlock(title="", chart={"type": "pie", "segments": [{"label": "A", "value": 1}]}).to_dict()

    def test_chart_required_fields_validation(self):
        series = [{"name": "Revenue", "data": [{"label": "Q1", "value": 100}]}]
        axis_config = {"categories": ["Q1"]}
        for chart, message in [
            ({"type": "pie"}, "a pie chart requires 1 to 12 segments"),
            ({"type": "pie", "segments": []}, "a pie chart requires 1 to 12 segments"),
            ({"type": "bar", "axis_config": axis_config}, "a bar, area, or line chart requires 1 to 12 series"),
            (
                {"type": "area", "series": [], "axis_config": axis_config},
                "a bar, area, or line chart requires 1 to 12 series",
            ),
            ({"type": "line", "series": series}, "a bar, area, or line chart requires axis_config"),
        ]:
            with self.subTest(chart=chart):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    DataVisualizationBlock(title="Missing", chart=chart).to_dict()

    def test_chart_limits_validation(self):
        axis_config = {"categories": ["Q1", "Q2"]}
        data = [{"label": "Q1", "value": 1}, {"label": "Q2", "value": 2}]
        for chart, message in [
            ({"type": "pie", "segments": [{"label": "A", "value": 1}] * 13}, "a pie chart requires 1 to 12 segments"),
            (
                {
                    "type": "bar",
                    "series": [{"name": "A", "data": data}, {"name": "A", "data": data}],
                    "axis_config": axis_config,
                },
                "series names must be unique",
            ),
            (
                {"type": "bar", "series": [{"name": "A", "data": data[:1]}], "axis_config": axis_config},
                "each series must have exactly one data point for every axis_config category",
            ),
            (
                {
                    "type": "bar",
                    "series": [{"name": "A", "data": [{"label": "Q3", "value": 1}, data[1]]}],
                    "axis_config": axis_config,
                },
                "each series must have exactly one data point for every axis_config category",
            ),
        ]:
            with self.subTest(chart=chart):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    DataVisualizationBlock(title="Limits", chart=chart).to_dict()

    def test_chart_objects_validation(self):
        for obj, message in [
            (DataVisualizationSegment(label="", value=1), "label attribute must be specified"),
            (DataVisualizationSegment(label="a" * 21, value=1), "label attribute cannot exceed 20 characters"),
            (DataVisualizationSegment(label="A", value=None), "value attribute must be specified"),
            (DataVisualizationSegment(label="A", value=0), "value attribute must be greater than 0"),
            (DataVisualizationDataPoint(label="", value=1), "label attribute must be specified"),
            (DataVisualizationDataPoint(label="a" * 21, value=1), "label attribute cannot exceed 20 characters"),
            (DataVisualizationDataPoint(label="Q1", value=None), "value attribute must be specified"),
            (DataVisualizationSeries(name="", data=[{"label": "Q1", "value": 1}]), "name attribute must be specified"),
            (
                DataVisualizationSeries(name="a" * 21, data=[{"label": "Q1", "value": 1}]),
                "name attribute cannot exceed 20 characters",
            ),
            (
                DataVisualizationSeries(name="A", data=[{"label": str(n), "value": n} for n in range(21)]),
                "data attribute must have 1 to 20 data points",
            ),
            (DataVisualizationAxisConfig(categories=["a" * 21]), "categories attribute cannot exceed 20 characters each"),
            (
                DataVisualizationAxisConfig(categories=["Q1"], x_label="a" * 51),
                "x_label attribute cannot exceed 50 characters",
            ),
            (
                DataVisualizationAxisConfig(categories=["Q1"], y_label="a" * 51),
                "y_label attribute cannot exceed 50 characters",
            ),
        ]:
            with self.subTest(obj=obj):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    obj.to_dict()


class LayoutBlockTests(unittest.TestCase):
    def test_unknown_child_blocks(self):
        input = {
            "type": "layout",
            "label": "Status",
            "rows": [{"items": [{"block": {"type": "progress_bar", "value": 40}}]}],
            "fallback": [{"type": "callout", "text": "Status"}],
        }
        with mock.patch.object(Block.logger, "warning") as warning:
            self.assertDictEqual(input, LayoutBlock(**input).to_dict())
        warning.assert_not_called()

    def test_document(self):
        input = {
            "type": "layout",
            "block_id": "deal_summary_layout",
            "label": "Deal summary for Borant Corp",
            "is_label_visible": True,
            "rows": [
                {
                    "items": [
                        {"block": {"type": "section", "text": {"type": "mrkdwn", "text": "*Stage*\nNegotiation"}}},
                        {"block": {"type": "section", "text": {"type": "mrkdwn", "text": "*Amount*\n$125,000"}}},
                        {"block": {"type": "section", "text": {"type": "mrkdwn", "text": "*Close*\n2026-08-15"}}},
                    ]
                },
                {
                    "items": [
                        {
                            "block": {
                                "type": "section",
                                "text": {
                                    "type": "mrkdwn",
                                    "text": "*Next Steps*\nSchedule sponsor meeting and finalize agreement",
                                },
                            }
                        }
                    ]
                },
                {
                    "items": [
                        {
                            "width": "narrow",
                            "horizontal_alignment": "end",
                            "block": {
                                "type": "actions",
                                "elements": [
                                    {
                                        "type": "button",
                                        "text": {"type": "plain_text", "text": "View in Salesforce"},
                                        "style": "primary",
                                    },
                                    {
                                        "type": "button",
                                        "text": {"type": "plain_text", "text": "Update Stage"},
                                        "style": "danger",
                                    },
                                ],
                            },
                        }
                    ]
                },
            ],
        }
        self.assertDictEqual(input, LayoutBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        block = Block.parse(input)
        self.assertIsInstance(block, LayoutBlock)
        self.assertIsInstance(block.rows[0], LayoutRow)
        self.assertIsInstance(block.rows[0].items[0], LayoutItem)
        self.assertIsInstance(block.rows[2].items[0].block, ActionsBlock)

    def test_typed_objects(self):
        block = LayoutBlock(
            label="Deal summary for Borant Corp",
            grid_lines="rows",
            rows=[
                LayoutRow(
                    items=[
                        LayoutItem(
                            block=SectionBlock(text=MarkdownTextObject(text="*Stage*\nNegotiation")),
                            width="wide",
                            horizontal_alignment="start",
                        ),
                    ]
                ),
            ],
            fallback=[SectionBlock(text=MarkdownTextObject(text="*Deal summary for Borant Corp*\nStage: Negotiation"))],
        )
        expected = {
            "type": "layout",
            "label": "Deal summary for Borant Corp",
            "grid_lines": "rows",
            "rows": [
                {
                    "items": [
                        {
                            "block": {"type": "section", "text": {"type": "mrkdwn", "text": "*Stage*\nNegotiation"}},
                            "width": "wide",
                            "horizontal_alignment": "start",
                        },
                    ]
                },
            ],
            "fallback": [
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": "*Deal summary for Borant Corp*\nStage: Negotiation"},
                }
            ],
        }
        self.assertDictEqual(expected, block.to_dict())
        self.assertDictEqual(expected, Block.parse(expected).to_dict())
        self.assertIsInstance(Block.parse(expected).fallback[0], SectionBlock)

    def test_layout_validation(self):
        item = {"block": {"type": "divider"}}
        row = {"items": [item]}
        for obj, message in [
            (LayoutBlock(label="", rows=[row]), "label attribute must be specified"),
            (LayoutBlock(label="a" * 151, rows=[row]), "label attribute cannot exceed 150 characters"),
            (LayoutBlock(label="Layout", rows=[]), "rows attribute must have 1 to 5 layout rows"),
            (LayoutBlock(label="Layout", rows=[row] * 6), "rows attribute must have 1 to 5 layout rows"),
            (
                LayoutBlock(label="Layout", rows=[row], grid_lines="columns"),
                "grid_lines must be a valid value (none, rows, outer)",
            ),
            (LayoutRow(items=[]), "items attribute must have 1 to 3 layout items"),
            (LayoutRow(items=[item] * 4), "items attribute must have 1 to 3 layout items"),
            (LayoutItem(block=None), "block attribute must be specified"),
            (
                LayoutItem(block={"type": "divider"}, width="full"),
                "width must be a valid value (narrow, standard, wide)",
            ),
            (
                LayoutItem(block={"type": "divider"}, horizontal_alignment="left"),
                "horizontal_alignment must be a valid value (start, center, end)",
            ),
        ]:
            with self.subTest(obj=obj):
                with self.assertRaisesRegex(SlackObjectFormationError, re.escape(message)):
                    obj.to_dict()


class CardBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "card",
            "icon": {"type": "image", "image_url": "https://picsum.photos/36/36", "alt_text": "Icon"},
            "title": {"type": "mrkdwn", "text": "Lumon Industries", "verbatim": False},
            "subtitle": {"type": "mrkdwn", "text": "Committed to work-life balance", "verbatim": False},
            "hero_image": {
                "type": "image",
                "image_url": "https://picsum.photos/400/300",
                "alt_text": "Sample hero image",
            },
            "body": {"type": "mrkdwn", "text": "Please enjoy each card equally.", "verbatim": False},
            "actions": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Action Button", "emoji": False},
                    "action_id": "button_action",
                }
            ],
        }
        self.assertDictEqual(input, CardBlock(**input).to_dict())

    def test_image_element_icon_and_hero_image(self):
        block = CardBlock(
            icon=ImageElement(image_url="https://picsum.photos/36/36", alt_text="Icon"),
            hero_image=ImageElement(image_url="https://picsum.photos/400/300", alt_text="Sample hero image"),
            title=MarkdownTextObject(text="Lumon Industries"),
        )
        expected = {
            "type": "card",
            "icon": {"type": "image", "image_url": "https://picsum.photos/36/36", "alt_text": "Icon"},
            "hero_image": {
                "type": "image",
                "image_url": "https://picsum.photos/400/300",
                "alt_text": "Sample hero image",
            },
            "title": {"type": "mrkdwn", "text": "Lumon Industries"},
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_parse(self):
        input = {
            "type": "card",
            "title": {"type": "mrkdwn", "text": "Title"},
            "body": {"type": "mrkdwn", "text": "Body text"},
        }
        parsed = Block.parse(input)
        self.assertIsNotNone(parsed)
        self.assertDictEqual(input, parsed.to_dict())

    def test_minimal_with_title(self):
        input = {
            "type": "card",
            "title": {"type": "mrkdwn", "text": "Just a title"},
        }
        self.assertDictEqual(input, CardBlock(**input).to_dict())

    def test_minimal_with_body(self):
        input = {
            "type": "card",
            "body": {"type": "mrkdwn", "text": "Just body text"},
        }
        self.assertDictEqual(input, CardBlock(**input).to_dict())

    def test_slack_icon(self):
        input = {
            "type": "card",
            "title": {"type": "mrkdwn", "text": "Deploys"},
            "slack_icon": {"type": "icon", "name": "rocket"},
        }
        self.assertDictEqual(input, CardBlock(**input).to_dict())
        self.assertIsInstance(Block.parse(input).slack_icon, SlackIconObject)

    def test_icon_and_slack_icon_exclusive(self):
        with self.assertRaisesRegex(SlackObjectFormationError, "only one of icon or slack_icon can be present"):
            CardBlock(
                title="Deploys",
                icon={"type": "image", "image_url": "https://example.com/icon.png", "alt_text": "Icon"},
                slack_icon={"type": "icon", "name": "rocket"},
            ).to_dict()

    def test_validation_at_least_one_field(self):
        with self.assertRaises(SlackObjectFormationError):
            CardBlock().validate_json()

    def test_title_length_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            CardBlock(title={"type": "mrkdwn", "text": "a" * 151}).validate_json()

    def test_subtitle_length_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            CardBlock(
                title={"type": "mrkdwn", "text": "Title"},
                subtitle={"type": "mrkdwn", "text": "a" * 151},
            ).validate_json()

    def test_body_length_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            CardBlock(body={"type": "mrkdwn", "text": "a" * 201}).validate_json()

    def test_subtext(self):
        input = {
            "type": "card",
            "body": {"type": "mrkdwn", "text": "Please enjoy each card equally."},
            "subtext": {"type": "plain_text", "text": "12 people accepted"},
        }
        self.assertDictEqual(input, CardBlock(**input).to_dict())
        self.assertIsInstance(Block.parse(input).subtext, PlainTextObject)

    def test_subtext_string_defaults_to_mrkdwn(self):
        block = CardBlock(body="Please enjoy each card equally.", subtext="12 people accepted")
        self.assertDictEqual(
            {
                "type": "card",
                "body": {"type": "mrkdwn", "text": "Please enjoy each card equally."},
                "subtext": {"type": "mrkdwn", "text": "12 people accepted"},
            },
            block.to_dict(),
        )

    def test_subtext_length_validation(self):
        with self.assertRaisesRegex(SlackObjectFormationError, "subtext attribute cannot exceed 200 characters"):
            CardBlock(
                body={"type": "mrkdwn", "text": "Body"},
                subtext={"type": "mrkdwn", "text": "a" * 201},
            ).validate_json()


class AlertBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "alert",
            "text": {"type": "mrkdwn", "text": "The work is mysterious and important.", "verbatim": False},
            "level": "info",
        }
        self.assertDictEqual(input, AlertBlock(**input).to_dict())

    def test_parse(self):
        input = {
            "type": "alert",
            "text": {"type": "mrkdwn", "text": "Notice"},
            "level": "warning",
        }
        parsed = Block.parse(input)
        self.assertIsNotNone(parsed)
        self.assertDictEqual(input, parsed.to_dict())

    def test_minimal(self):
        input = {
            "type": "alert",
            "text": {"type": "plain_text", "text": "Simple alert"},
        }
        self.assertDictEqual(input, AlertBlock(**input).to_dict())

    def test_all_levels(self):
        for level in ["default", "info", "warning", "error", "success"]:
            input = {
                "type": "alert",
                "text": {"type": "plain_text", "text": "Test"},
                "level": level,
            }
            AlertBlock(**input).validate_json()

    def test_invalid_level(self):
        with self.assertRaises(SlackObjectFormationError):
            AlertBlock(text={"type": "plain_text", "text": "Test"}, level="critical").validate_json()

    def test_missing_text(self):
        with self.assertRaises(SlackObjectFormationError):
            AlertBlock(text="").validate_json()


class ContainerBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "container",
            "title": {"type": "plain_text", "text": "My Container"},
            "child_blocks": [
                {"type": "section", "text": {"type": "mrkdwn", "text": "Hello"}},
                {"type": "divider"},
            ],
        }
        self.assertDictEqual(input, ContainerBlock(**input).to_dict())

    def test_parse(self):
        input = {
            "type": "container",
            "title": {"type": "plain_text", "text": "Parsed"},
            "child_blocks": [
                {"type": "header", "text": {"type": "plain_text", "text": "Header"}},
            ],
        }
        parsed = Block.parse(input)
        self.assertIsNotNone(parsed)
        self.assertDictEqual(input, parsed.to_dict())

    def test_all_properties_collapsible(self):
        input = {
            "type": "container",
            "title": {"type": "plain_text", "text": "Full Container"},
            "subtitle": {"type": "mrkdwn", "text": "A subtitle"},
            "child_blocks": [
                {"type": "section", "text": {"type": "mrkdwn", "text": "Content"}},
            ],
            "width": "wide",
            "icon": {"type": "image", "image_url": "https://example.com/img.png", "alt_text": "icon"},
            "is_collapsible": True,
            "default_collapsed": True,
            "block_id": "container-1",
        }
        self.assertDictEqual(input, ContainerBlock(**input).to_dict())

    def test_all_properties_header_divider(self):
        input = {
            "type": "container",
            "title": {"type": "plain_text", "text": "Full Container"},
            "subtitle": {"type": "mrkdwn", "text": "A subtitle"},
            "child_blocks": [
                {"type": "section", "text": {"type": "mrkdwn", "text": "Content"}},
            ],
            "width": "wide",
            "icon": {"type": "image", "image_url": "https://example.com/img.png", "alt_text": "icon"},
            "has_header_divider": True,
            "block_id": "container-2",
        }
        self.assertDictEqual(input, ContainerBlock(**input).to_dict())

    def test_rich_text_title(self):
        input = {
            "type": "container",
            "rich_text_title": {
                "type": "rich_text",
                "elements": [
                    {
                        "type": "rich_text_section",
                        "elements": [{"type": "text", "text": "Rich Title"}],
                    }
                ],
            },
            "child_blocks": [
                {"type": "divider"},
            ],
        }
        self.assertDictEqual(input, ContainerBlock(**input).to_dict())

    def test_width_values(self):
        for width in ["narrow", "standard", "wide", "full"]:
            input = {
                "type": "container",
                "title": {"type": "plain_text", "text": "Test"},
                "child_blocks": [{"type": "divider"}],
                "width": width,
            }
            ContainerBlock(**input).validate_json()

    def test_invalid_width(self):
        with self.assertRaises(SlackObjectFormationError):
            ContainerBlock(
                title={"type": "plain_text", "text": "Test"},
                child_blocks=[{"type": "divider"}],
                width="extra_wide",
            ).validate_json()

    def test_title_length_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            ContainerBlock(
                title={"type": "plain_text", "text": "a" * 151},
                child_blocks=[{"type": "divider"}],
            ).validate_json()

    def test_subtitle_length_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            ContainerBlock(
                title={"type": "plain_text", "text": "Title"},
                subtitle={"type": "mrkdwn", "text": "a" * 151},
                child_blocks=[{"type": "divider"}],
            ).validate_json()

    def test_missing_title_and_rich_text_title(self):
        with self.assertRaises(SlackObjectFormationError):
            ContainerBlock(
                child_blocks=[{"type": "divider"}],
            ).validate_json()

    def test_empty_child_blocks(self):
        with self.assertRaises(SlackObjectFormationError):
            ContainerBlock(
                title={"type": "plain_text", "text": "Test"},
                child_blocks=[],
            ).validate_json()

    def test_collapsible_with_header_divider(self):
        with self.assertRaises(SlackObjectFormationError):
            ContainerBlock(
                title={"type": "plain_text", "text": "Test"},
                child_blocks=[{"type": "divider"}],
                is_collapsible=True,
                has_header_divider=True,
            ).validate_json()


class CarouselBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "carousel",
            "elements": [
                {
                    "type": "card",
                    "title": {"type": "mrkdwn", "text": "Card 1"},
                },
                {
                    "type": "card",
                    "title": {"type": "mrkdwn", "text": "Card 2"},
                    "body": {"type": "mrkdwn", "text": "Some body text"},
                },
            ],
        }
        self.assertDictEqual(input, CarouselBlock(**input).to_dict())

    def test_parse(self):
        input = {
            "type": "carousel",
            "elements": [
                {"type": "card", "title": {"type": "mrkdwn", "text": "Card 1"}},
            ],
        }
        parsed = Block.parse(input)
        self.assertIsNotNone(parsed)
        self.assertDictEqual(input, parsed.to_dict())

    def test_single_card(self):
        input = {
            "type": "carousel",
            "elements": [
                {"type": "card", "title": {"type": "mrkdwn", "text": "Only card"}},
            ],
        }
        self.assertDictEqual(input, CarouselBlock(**input).to_dict())

    def test_empty_elements_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            CarouselBlock(elements=[]).validate_json()


# ----------------------------------------------
# Auth provider
# ----------------------------------------------


class AuthProviderBlockTests(unittest.TestCase):
    def test_document_required_fields(self):
        input = {
            "type": "auth_provider",
            "value": "lumon",
            "name": {"type": "plain_text", "text": "Lumon"},
            "is_connected": False,
        }
        self.assertDictEqual(input, AuthProviderBlock(**input).to_dict())

    def test_document_all_fields(self):
        input = {
            "type": "auth_provider",
            "block_id": "lumon_connection",
            "value": "lumon",
            "name": {"type": "plain_text", "text": "Lumon"},
            "is_connected": True,
            "description": {"type": "plain_text", "text": "Connect your Lumon account"},
            "icon_url": "https://lumon.example.com/icon.png",
            "auth_url": "https://lumon.example.com/oauth/start",
            "disconnect_url": "https://lumon.example.com/oauth/disconnect",
            "connected_identity": {"type": "plain_text", "text": "mark.s@lumon.example.com"},
            "connected_context": {"type": "plain_text", "text": "Macrodata Refinement"},
            "accessory": {
                "type": "overflow",
                "action_id": "lumon_menu",
                "options": [
                    {"text": {"type": "plain_text", "text": "Switch accounts"}, "value": "switch"},
                    {"text": {"type": "plain_text", "text": "Disconnect"}, "value": "disconnect"},
                ],
            },
            "fallback": [
                {"type": "section", "text": {"type": "mrkdwn", "text": "Connected to Lumon"}},
            ],
        }
        self.assertDictEqual(input, AuthProviderBlock(**input).to_dict())

    def test_parse(self):
        input = {
            "type": "auth_provider",
            "value": "lumon",
            "name": {"type": "plain_text", "text": "Lumon"},
            "is_connected": True,
            "accessory": {
                "type": "overflow",
                "action_id": "lumon_menu",
                "options": [{"text": {"type": "plain_text", "text": "Disconnect"}, "value": "disconnect"}],
            },
            "fallback": [{"type": "section", "text": {"type": "mrkdwn", "text": "Connected to Lumon"}}],
        }
        parsed = Block.parse(input)
        self.assertIsInstance(parsed, AuthProviderBlock)
        self.assertIsInstance(parsed.accessory, OverflowMenuElement)
        self.assertIsInstance(parsed.fallback[0], SectionBlock)
        self.assertDictEqual(input, parsed.to_dict())

    def test_text_strings_become_plain_text(self):
        block = AuthProviderBlock(
            value="lumon",
            name="Lumon",
            is_connected=True,
            description="Connect your Lumon account",
            connected_identity="mark.s@lumon.example.com",
            connected_context="Macrodata Refinement",
        )
        self.assertDictEqual(
            {
                "type": "auth_provider",
                "value": "lumon",
                "name": {"type": "plain_text", "text": "Lumon", "emoji": True},
                "is_connected": True,
                "description": {"type": "plain_text", "text": "Connect your Lumon account", "emoji": True},
                "connected_identity": {"type": "plain_text", "text": "mark.s@lumon.example.com", "emoji": True},
                "connected_context": {"type": "plain_text", "text": "Macrodata Refinement", "emoji": True},
            },
            block.to_dict(),
        )

    def test_required_fields_validation(self):
        for missing in ["value", "name", "is_connected"]:
            input = {"value": "lumon", "name": "Lumon", "is_connected": False, missing: None}
            with self.subTest(missing=missing), self.assertRaises(SlackObjectFormationError):
                AuthProviderBlock(**input).validate_json()

    def test_empty_value_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            AuthProviderBlock(value="", name="Lumon", is_connected=False).validate_json()

    def test_length_validation(self):
        too_long = {
            "value": "a" * 151,
            "name": "a" * 76,
            "description": "a" * 151,
            "connected_identity": "a" * 76,
            "connected_context": "a" * 76,
            "icon_url": "https://example.com/" + "a" * 2981,
            "auth_url": "https://example.com/" + "a" * 2981,
            "disconnect_url": "https://example.com/" + "a" * 2981,
        }
        for field, value in too_long.items():
            input = {"value": "lumon", "name": "Lumon", "is_connected": False, field: value}
            with self.subTest(field=field), self.assertRaises(SlackObjectFormationError):
                AuthProviderBlock(**input).validate_json()

    def test_max_lengths_are_valid(self):
        AuthProviderBlock(
            value="a" * 150,
            name="a" * 75,
            is_connected=False,
            description="a" * 150,
            connected_identity="a" * 75,
            connected_context="a" * 75,
            icon_url="https://example.com/" + "a" * 2980,
            auth_url="https://example.com/" + "a" * 2980,
            disconnect_url="https://example.com/" + "a" * 2980,
        ).validate_json()

    def test_accessory_must_be_overflow(self):
        with self.assertRaises(SlackObjectFormationError):
            AuthProviderBlock(
                value="lumon",
                name="Lumon",
                is_connected=True,
                accessory={"type": "button", "action_id": "connect", "text": {"type": "plain_text", "text": "Connect"}},
            ).validate_json()


class DataTableBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "data_table",
            "caption": "Tasks",
            "page_size": 25,
            "row_header_column_index": 0,
            "rows": [
                [
                    {"type": "raw_text", "text": "Task"},
                    {"type": "raw_text", "text": "Points"},
                    {"type": "raw_text", "text": "Action"},
                ],
                [
                    {"type": "raw_text", "text": "Review the plan"},
                    {"type": "raw_number", "value": 3, "text": "3"},
                    {
                        "type": "action_cell",
                        "element": {
                            "type": "button",
                            "text": {
                                "type": "plain_text",
                                "text": "Mark done",
                            },
                            "action_id": "mark_done",
                            "value": "task_123",
                        },
                        "fallback": {
                            "type": "raw_text",
                            "text": "Open",
                        },
                    },
                ],
            ],
        }
        self.assertDictEqual(input, DataTableBlock(**input).to_dict())
        self.assertDictEqual(input, Block.parse(input).to_dict())
        self.assertIsInstance(DataTableBlock(**input).rows[1][2], ActionCellObject)

    def test_with_cell_object_helpers(self):
        block = DataTableBlock(
            caption="Tasks",
            rows=[
                [RawTextObject(text="Task"), RawTextObject(text="Points"), RawTextObject(text="Action")],
                [
                    RawTextObject(text="Review the plan"),
                    RawNumberObject(value=3, text="3"),
                    ActionCellObject(
                        element=ButtonElement(text="Mark done", action_id="mark_done", value="task_123"),
                        fallback=RawTextObject(text="Open"),
                    ),
                ],
            ],
        )
        expected = {
            "type": "data_table",
            "caption": "Tasks",
            "rows": [
                [
                    {"type": "raw_text", "text": "Task"},
                    {"type": "raw_text", "text": "Points"},
                    {"type": "raw_text", "text": "Action"},
                ],
                [
                    {"type": "raw_text", "text": "Review the plan"},
                    {"type": "raw_number", "value": 3, "text": "3"},
                    {
                        "type": "action_cell",
                        "element": {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Mark done", "emoji": True},
                            "action_id": "mark_done",
                            "value": "task_123",
                        },
                        "fallback": {"type": "raw_text", "text": "Open"},
                    },
                ],
            ],
        }
        self.assertDictEqual(expected, block.to_dict())

    def test_caption_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(
                caption="", rows=[[RawTextObject(text="Task")], [RawTextObject(text="Review the plan")]]
            ).to_dict()

    def test_rows_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[]).to_dict()

    def test_page_size_validation(self):
        rows = [[RawTextObject(text="Task")], [RawTextObject(text="Review the plan")]]
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=rows, page_size=0).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=rows, page_size=101).to_dict()

    def test_row_count_validation(self):
        row = [RawTextObject(text="Task")]
        DataTableBlock(caption="Tasks", rows=[row] * 2).to_dict()
        DataTableBlock(caption="Tasks", rows=[row] * 201).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[row]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[row] * 202).to_dict()

    def test_column_count_validation(self):
        cell = RawTextObject(text="Task")
        DataTableBlock(caption="Tasks", rows=[[cell] * 20] * 2).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[[cell] * 21] * 2).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[[], []]).to_dict()

    def test_ragged_rows_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(
                caption="Tasks",
                rows=[[RawTextObject(text="a"), RawTextObject(text="b")], [RawTextObject(text="c")]],
            ).to_dict()

    def test_row_header_column_index_validation(self):
        rows = [[RawTextObject(text="Task"), RawTextObject(text="Points")]] * 2
        DataTableBlock(caption="Tasks", rows=rows, row_header_column_index=1).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=rows, row_header_column_index=2).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=rows, row_header_column_index=-1).to_dict()

    def test_rich_text_header_cell_validation(self):
        rich_text = {
            "type": "rich_text",
            "elements": [{"type": "rich_text_section", "elements": [{"type": "text", "text": "Task"}]}],
        }
        DataTableBlock(caption="Tasks", rows=[[RawTextObject(text="Task")], [rich_text]]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[[rich_text], [RawTextObject(text="a")]]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            DataTableBlock(caption="Tasks", rows=[[RichTextBlock(**rich_text)], [RawTextObject(text="a")]]).to_dict()


class QuestionBlockTests(unittest.TestCase):
    def test_document(self):
        input = {
            "type": "question",
            "block_id": "deploy_questions",
            "questions": [
                {
                    "question": "Which environment should I deploy the web app to?",
                    "header": "Environment",
                    "options": [
                        {
                            "label": "Staging",
                            "description": "Deploy to staging for the QA team to review.",
                            "preview": "slack deploy --env staging",
                        },
                        {
                            "label": "Production",
                            "description": "Deploy to production for all customers.",
                            "preview": "slack deploy --env production",
                        },
                    ],
                },
                {
                    "question": "Which checks should I run before deploying?",
                    "header": "Checks",
                    "multi_select": True,
                    "options": [
                        {"label": "Unit tests", "description": "Run the unit test suite."},
                        {"label": "Smoke tests", "description": "Run the smoke tests against the deployed app."},
                        {"label": "Accessibility audit", "description": "Check the changed pages for accessibility issues."},
                    ],
                },
            ],
        }
        self.assertDictEqual(input, QuestionBlock(**input).to_dict())

    def test_parse_submitted(self):
        input = {
            "type": "question",
            "block_id": "deploy_questions",
            "questions": [
                {
                    "question": "Which checks should I run before deploying?",
                    "header": "Checks",
                    "multi_select": True,
                    "options": [{"label": "Unit tests"}, {"label": "Smoke tests"}],
                },
            ],
            "submitted": True,
            "answers": [
                {
                    "question": "Which checks should I run before deploying?",
                    "answer": "Unit tests, Other: Lint",
                    "header": "Checks",
                    "selected_options": ["Unit tests"],
                    "other_text": "Lint",
                },
            ],
            "answered_by": "U0123456789",
            "fallback": [{"type": "section", "text": {"type": "mrkdwn", "text": "*Checks*\nUnit tests, Other: Lint"}}],
        }
        parsed = Block.parse(input)
        self.assertIsInstance(parsed, QuestionBlock)
        self.assertIsInstance(parsed.questions[0], QuestionBlockQuestion)
        self.assertIsInstance(parsed.questions[0].options[0], QuestionBlockOption)
        self.assertIsInstance(parsed.answers[0], QuestionBlockAnswer)
        self.assertIsInstance(parsed.fallback[0], SectionBlock)
        self.assertDictEqual(input, parsed.to_dict())

    def test_skipped_answer_round_trip(self):
        input = {
            "type": "question",
            "questions": [{"question": "Ship it?", "header": "Ship", "options": [{"label": "Yes"}, {"label": "No"}]}],
            "submitted": True,
            "answers": [{"question": "Ship it?", "answer": "", "header": "Ship", "selected_options": [], "other_text": ""}],
        }
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_parse_answer_without_question_or_answer(self):
        input = {
            "type": "question",
            "questions": [{"question": "Ship it?", "header": "Ship", "options": [{"label": "Yes"}, {"label": "No"}]}],
            "submitted": True,
            "answers": [{"header": "Ship"}],
        }
        self.assertDictEqual(input, Block.parse(input).to_dict())

    def test_answer_selected_options_list(self):
        answer = QuestionBlockAnswer(question="Ship it?", answer="Yes", selected_options=("Yes",))
        self.assertEqual(["Yes"], answer.to_dict()["selected_options"])

    def test_questions_count(self):
        question = {"question": "Ship it?", "header": "Ship", "options": [{"label": "Yes"}, {"label": "No"}]}
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlock(questions=[]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlock(questions=[{**question, "question": f"Ship {i}?"} for i in range(11)]).to_dict()

    def test_question_validation(self):
        options = [{"label": "Yes"}, {"label": "No"}]
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockQuestion(question="", header="Ship", options=options).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockQuestion(question="a" * 501, header="Ship", options=options).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockQuestion(question="Ship it?", header="", options=options).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockQuestion(question="Ship it?", header="a" * 31, options=options).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockQuestion(question="Ship it?", header="Ship", options=[{"label": "Yes"}]).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockQuestion(
                question="Ship it?", header="Ship", options=[{"label": f"{i}"} for i in range(11)]
            ).to_dict()

    def test_option_validation(self):
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockOption(label="").to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockOption(label="a" * 76).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockOption(label="Yes", description="a" * 201).to_dict()
        with self.assertRaises(SlackObjectFormationError):
            QuestionBlockOption(label="Yes", preview="a" * 2001).to_dict()
