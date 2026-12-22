import copy
import logging
import warnings
from typing import Any, Dict, List, Optional, Sequence, Set, Union

from slack_sdk.models import show_unknown_key_warning
from slack_sdk.models.basic_objects import JsonObject, JsonValidator

from ...errors import SlackObjectFormationError
from .basic_components import (
    ActionCellObject,
    DataVisualizationChart,
    MarkdownTextObject,
    PlainTextObject,
    QuestionBlockAnswer,
    QuestionBlockQuestion,
    RawNumberObject,
    RawTextObject,
    SlackFile,
    SlackIconObject,
    TableBlockColumnSettings,
    TextObject,
)
from .block_elements import (
    BlockElement,
    FeedbackButtonsElement,
    IconButtonElement,
    ImageElement,
    InputInteractiveElement,
    InteractiveElement,
    OverflowMenuElement,
    RichTextElement,
    UrlSourceElement,
)

# -------------------------------------------------
# Base Classes
# -------------------------------------------------


class Block(JsonObject):
    """Blocks are a series of components that can be combined to create visually rich and compellingly interactive messages.

    https://docs.slack.dev/reference/block-kit/blocks
    """

    attributes = {"block_id", "type"}
    block_id_max_length = 255
    logger = logging.getLogger(__name__)

    def _subtype_warning(self):
        warnings.warn(
            "subtype is deprecated since slackclient 2.6.0, use type instead",
            DeprecationWarning,
        )

    @property
    def subtype(self) -> Optional[str]:
        return self.type

    def __init__(
        self,
        *,
        type: Optional[str] = None,
        subtype: Optional[str] = None,  # deprecated
        block_id: Optional[str] = None,
    ):
        if subtype:
            self._subtype_warning()
        self.type = type if type else subtype
        self.block_id = block_id
        self.color = None

    @JsonValidator(f"block_id cannot exceed {block_id_max_length} characters")
    def _validate_block_id_length(self):
        return self.block_id is None or len(self.block_id) <= self.block_id_max_length

    @classmethod
    def parse(cls, block: Optional[Union[dict, "Block"]]) -> Optional["Block"]:
        if block is None:
            return None
        elif isinstance(block, Block):
            return block
        else:
            if "type" in block:
                type = block["type"]
                if type == SectionBlock.type:
                    return SectionBlock(**block)
                elif type == DividerBlock.type:
                    return DividerBlock(**block)
                elif type == ImageBlock.type:
                    return ImageBlock(**block)
                elif type == ActionsBlock.type:
                    return ActionsBlock(**block)
                elif type == ContextBlock.type:
                    return ContextBlock(**block)
                elif type == ContextActionsBlock.type:
                    return ContextActionsBlock(**block)
                elif type == InputBlock.type:
                    return InputBlock(**block)
                elif type == FileBlock.type:
                    return FileBlock(**block)
                elif type == CallBlock.type:
                    return CallBlock(**block)
                elif type == HeaderBlock.type:
                    return HeaderBlock(**block)
                elif type == MarkdownBlock.type:
                    return MarkdownBlock(**block)
                elif type == VideoBlock.type:
                    return VideoBlock(**block)
                elif type == RichTextBlock.type:
                    return RichTextBlock(**block)
                elif type == TableBlock.type:
                    return TableBlock(**block)
                elif type == TaskCardBlock.type:
                    return TaskCardBlock(**block)
                elif type == PlanBlock.type:
                    return PlanBlock(**block)
                elif type == CardBlock.type:
                    return CardBlock(**block)
                elif type == AlertBlock.type:
                    return AlertBlock(**block)
                elif type == ContainerBlock.type:
                    return ContainerBlock(**block)
                elif type == CarouselBlock.type:
                    return CarouselBlock(**block)
                elif type == AuthProviderBlock.type:
                    return AuthProviderBlock(**block)
                elif type == DataTableBlock.type:
                    return DataTableBlock(**block)
                elif type == DataVisualizationBlock.type:
                    return DataVisualizationBlock(**block)
                elif type == QuestionBlock.type:
                    return QuestionBlock(**block)
                elif type == LayoutBlock.type:
                    return LayoutBlock(**block)
                else:
                    cls.logger.warning(f"Unknown block detected and skipped ({block})")
                    return None
            else:
                cls.logger.warning(f"Unknown block detected and skipped ({block})")
                return None

    @classmethod
    def parse_all(cls, blocks: Optional[Sequence[Union[dict, "Block"]]]) -> List["Block"]:
        return [cls.parse(b) for b in blocks or []]  # type: ignore[misc]


# -------------------------------------------------
# Block Classes
# -------------------------------------------------


class SectionBlock(Block):
    type = "section"
    fields_max_length = 10
    text_max_length = 3000

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"text", "fields", "accessory", "expand"})

    def __init__(
        self,
        *,
        block_id: Optional[str] = None,
        text: Optional[Union[str, dict, TextObject]] = None,
        fields: Optional[Sequence[Union[str, dict, TextObject]]] = None,
        accessory: Optional[Union[dict, BlockElement]] = None,
        expand: Optional[bool] = None,
        **others: dict,
    ):
        """A section is one of the most flexible blocks available.

        https://docs.slack.dev/reference/block-kit/blocks/section-block

        Args:
            block_id (required): A string acting as a unique identifier for a block.
                If not specified, one will be generated.
                You can use this block_id when you receive an interaction payload to identify the source of the action.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
            text (preferred): The text for the block, in the form of a text object.
                Maximum length for the text in this field is 3000 characters.
                This field is not required if a valid array of fields objects is provided instead.
            fields (required if no text is provided): Required if no text is provided.
                An array of text objects. Any text objects included with fields will be rendered
                in a compact format that allows for 2 columns of side-by-side text.
                Maximum number of items is 10. Maximum length for the text in each item is 2000 characters.
            accessory: One of the available element objects.
            expand: Whether or not this section block's text should always expand when rendered.
                If false or not provided, it may be rendered with a 'see more' option to expand and show the full text.
                For AI Assistant apps, this allows the app to post long messages without users needing
                to click 'see more' to expand the message.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.text = TextObject.parse(text)
        field_objects = []
        for f in fields or []:
            if isinstance(f, str):
                field_objects.append(MarkdownTextObject.from_str(f))
            elif isinstance(f, TextObject):
                field_objects.append(f)  # type: ignore[arg-type]
            elif isinstance(f, dict) and "type" in f:
                d = copy.copy(f)
                t = d.pop("type")
                if t == MarkdownTextObject.type:
                    field_objects.append(MarkdownTextObject(**d))
                else:
                    field_objects.append(PlainTextObject(**d))  # type: ignore[arg-type]
            else:
                self.logger.warning(f"Unsupported field detected and skipped: {f}")
        self.fields = field_objects
        self.accessory = BlockElement.parse(accessory)
        self.expand = expand

    @JsonValidator("text or fields attribute must be specified")
    def _validate_text_or_fields_populated(self):
        return self.text is not None or self.fields

    @JsonValidator(f"fields attribute cannot exceed {fields_max_length} items")
    def _validate_fields_length(self):
        return self.fields is None or len(self.fields) <= self.fields_max_length

    @JsonValidator(f"text attribute cannot exceed {text_max_length} characters")
    def _validate_alt_text_length(self):
        return self.text is None or len(self.text.text) <= self.text_max_length


class DividerBlock(Block):
    type = "divider"

    def __init__(
        self,
        *,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """A content divider, like an <hr>, to split up different blocks inside of a message.

        https://docs.slack.dev/reference/block-kit/blocks/divider-block

        Args:
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                You can use this block_id when you receive an interaction payload to identify the source of the action.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)


class ImageBlock(Block):
    type = "image"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"alt_text", "image_url", "title", "slack_file"})

    image_url_max_length = 3000
    alt_text_max_length = 2000
    title_max_length = 2000

    def __init__(
        self,
        *,
        alt_text: str,
        image_url: Optional[str] = None,
        slack_file: Optional[Union[Dict[str, Any], SlackFile]] = None,
        title: Optional[Union[str, dict, PlainTextObject]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """A simple image block, designed to make those cat photos really pop.

        https://docs.slack.dev/reference/block-kit/blocks/image-block

        Args:
            alt_text (required): A plain-text summary of the image. This should not contain any markup.
                Maximum length for this field is 2000 characters.
            image_url: The URL of the image to be displayed.
                Maximum length for this field is 3000 characters.
            slack_file: A Slack image file object that defines the source of the image.
            title: An optional title for the image in the form of a text object that can only be of type: plain_text.
                Maximum length for the text in this field is 2000 characters.
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.image_url = image_url
        self.alt_text = alt_text
        parsed_title = None
        if title is not None:
            if isinstance(title, str):
                parsed_title = PlainTextObject(text=title)
            elif isinstance(title, dict):
                if title.get("type") != PlainTextObject.type:
                    raise SlackObjectFormationError(f"Unsupported type for title in an image block: {title.get('type')}")
                parsed_title = PlainTextObject(text=title.get("text"), emoji=title.get("emoji"))  # type: ignore[arg-type]
            elif isinstance(title, PlainTextObject):
                parsed_title = title
            else:
                raise SlackObjectFormationError(f"Unsupported type for title in an image block: {type(title)}")
        if slack_file is not None:
            self.slack_file = (
                slack_file if slack_file is None or isinstance(slack_file, SlackFile) else SlackFile(**slack_file)
            )
        self.title = parsed_title

    @JsonValidator(f"image_url attribute cannot exceed {image_url_max_length} characters")
    def _validate_image_url_length(self):
        return self.image_url is None or len(self.image_url) <= self.image_url_max_length

    @JsonValidator(f"alt_text attribute cannot exceed {alt_text_max_length} characters")
    def _validate_alt_text_length(self):
        return len(self.alt_text) <= self.alt_text_max_length

    @JsonValidator(f"title attribute cannot exceed {title_max_length} characters")
    def _validate_title_length(self):
        return self.title is None or self.title.text is None or len(self.title.text) <= self.title_max_length


class ActionsBlock(Block):
    type = "actions"
    elements_max_length = 25

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, InteractiveElement]],
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """A block that is used to hold interactive elements.

        https://docs.slack.dev/reference/block-kit/blocks/actions-block

        Args:
            elements (required): An array of interactive element objects - buttons, select menus, overflow menus,
                or date pickers. There is a maximum of 25 elements in each action block.
            block_id: A string acting as a unique identifier for a block.
                If not specified, a block_id will be generated.
                You can use this block_id when you receive an interaction payload to identify the source of the action.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.elements = BlockElement.parse_all(elements)

    @JsonValidator(f"elements attribute cannot exceed {elements_max_length} elements")
    def _validate_elements_length(self):
        return self.elements is None or len(self.elements) <= self.elements_max_length


class ContextBlock(Block):
    type = "context"
    elements_max_length = 10

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, ImageElement, TextObject]],
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays message context, which can include both images and text.

        https://docs.slack.dev/reference/block-kit/blocks/context-block

        Args:
            elements (required): An array of image elements and text objects. Maximum number of items is 10.
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.elements = BlockElement.parse_all(elements)

    @JsonValidator(f"elements attribute cannot exceed {elements_max_length} elements")
    def _validate_elements_length(self):
        return self.elements is None or len(self.elements) <= self.elements_max_length


class ContextActionsBlock(Block):
    type = "context_actions"
    elements_max_length = 5

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, FeedbackButtonsElement, IconButtonElement]],
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays actions as contextual info, which can include both feedback buttons and icon buttons.

        https://docs.slack.dev/reference/block-kit/blocks/context-actions-block

        Args:
            elements (required): An array of feedback_buttons or icon_button block elements. Maximum number of items is 5.
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.elements = BlockElement.parse_all(elements)

    @JsonValidator("elements attribute must be specified")
    def _validate_elements(self):
        return self.elements is None or len(self.elements) > 0

    @JsonValidator(f"elements attribute cannot exceed {elements_max_length} elements")
    def _validate_elements_length(self):
        return self.elements is None or len(self.elements) <= self.elements_max_length


class InputBlock(Block):
    type = "input"
    label_max_length = 2000
    hint_max_length = 2000

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"label", "hint", "element", "optional", "dispatch_action"})

    def __init__(
        self,
        *,
        label: Union[str, dict, PlainTextObject],
        element: Union[str, dict, InputInteractiveElement],
        block_id: Optional[str] = None,
        hint: Optional[Union[str, dict, PlainTextObject]] = None,
        dispatch_action: Optional[bool] = None,
        optional: Optional[bool] = None,
        **others: dict,
    ):
        """A block that collects information from users.

        It can hold a plain-text input element, a select menu element, a multi-select menu element, or a datepicker.
        https://docs.slack.dev/reference/block-kit/blocks/input-block

        Args:
            label (required): A label that appears above an input element in the form of a text object
                that must have type of plain_text. Maximum length for the text in this field is 2000 characters.
            element (required): An plain-text input element, a checkbox element, a radio button element,
                a select menu element, a multi-select menu element, or a datepicker.
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message or view and each iteration of a message or view.
                If a message or view is updated, use a new block_id.
            hint: An optional hint that appears below an input element in a lighter grey.
                It must be a text object with a type of plain_text.
                Maximum length for the text in this field is 2000 characters.
            dispatch_action: A boolean that indicates whether or not the use of elements in this block
                should dispatch a block_actions payload. Defaults to false.
            optional: A boolean that indicates whether the input element may be empty when a user submits the modal.
                Defaults to false.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.label = TextObject.parse(label, default_type=PlainTextObject.type)
        self.element = BlockElement.parse(element)  # type: ignore[arg-type]
        self.hint = TextObject.parse(hint, default_type=PlainTextObject.type)
        self.dispatch_action = dispatch_action
        self.optional = optional

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self):
        return self.label is None or self.label.text is None or len(self.label.text) <= self.label_max_length

    @JsonValidator(f"hint attribute cannot exceed {hint_max_length} characters")
    def _validate_hint_length(self):
        return self.hint is None or self.hint.text is None or len(self.hint.text) <= self.label_max_length

    @JsonValidator(
        (
            "element attribute must be a string, select element, multi-select element, "
            "or a datepicker. (Sub-classes of InputInteractiveElement)"
        )
    )
    def _validate_element_type(self):
        return self.element is None or isinstance(self.element, (str, InputInteractiveElement))


class FileBlock(Block):
    type = "file"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"external_id", "source"})

    def __init__(
        self,
        *,
        external_id: str,
        source: str = "remote",
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays a remote file.

        https://docs.slack.dev/reference/block-kit/blocks/file-block

        Args:
            external_id (required): The external unique ID for this file.
            source (required): At the moment, source will always be remote for a remote file.
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.external_id = external_id
        self.source = source


class CallBlock(Block):
    type = "call"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"call_id", "api_decoration_available", "call"})

    def __init__(
        self,
        *,
        call_id: str,
        api_decoration_available: Optional[bool] = None,
        call: Optional[Dict[str, Dict[str, Any]]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays a call information.

        https://docs.slack.dev/reference/block-kit/blocks#call
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.call_id = call_id
        self.api_decoration_available = api_decoration_available
        self.call = call


class HeaderBlock(Block):
    type = "header"
    text_max_length = 150

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"text"})

    def __init__(
        self,
        *,
        block_id: Optional[str] = None,
        text: Optional[Union[str, dict, TextObject]] = None,
        **others: dict,
    ):
        """A header is a plain-text block that displays in a larger, bold font.

        https://docs.slack.dev/reference/block-kit/blocks/header-block

        Args:
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
            text (required): The text for the block, in the form of a plain_text text object.
                Maximum length for the text in this field is 150 characters.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.text = TextObject.parse(text, default_type=PlainTextObject.type)

    @JsonValidator("text attribute must be specified")
    def _validate_text(self):
        return self.text is not None

    @JsonValidator(f"text attribute cannot exceed {text_max_length} characters")
    def _validate_alt_text_length(self):
        return self.text is None or len(self.text.text) <= self.text_max_length


class MarkdownBlock(Block):
    type = "markdown"
    text_max_length = 12000

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"text"})

    def __init__(
        self,
        *,
        text: str,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays formatted markdown.

        https://docs.slack.dev/reference/block-kit/blocks/markdown-block/

        Args:
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
            text (required): The standard markdown-formatted text. Limit 12,000 characters max.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.text = text

    @JsonValidator("text attribute must be specified")
    def _validate_text(self):
        return self.text != ""

    @JsonValidator(f"text attribute cannot exceed {text_max_length} characters")
    def _validate_alt_text_length(self):
        return len(self.text) <= self.text_max_length


class VideoBlock(Block):
    type = "video"
    title_max_length = 200
    author_name_max_length = 50

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "alt_text",
                "video_url",
                "thumbnail_url",
                "title",
                "title_url",
                "description",
                "provider_icon_url",
                "provider_name",
                "author_name",
            }
        )

    def __init__(
        self,
        *,
        block_id: Optional[str] = None,
        alt_text: Optional[str] = None,
        video_url: Optional[str] = None,
        thumbnail_url: Optional[str] = None,
        title: Optional[Union[str, dict, PlainTextObject]] = None,
        title_url: Optional[str] = None,
        description: Optional[Union[str, dict, PlainTextObject]] = None,
        provider_icon_url: Optional[str] = None,
        provider_name: Optional[str] = None,
        author_name: Optional[str] = None,
        **others: dict,
    ):
        """A video block is designed to embed videos in all app surfaces.

        (e.g. link unfurls, messages, modals, App Home) —
        anywhere you can put blocks! To use the video block within your app,
        you must have the links.embed:write scope.
        https://docs.slack.dev/reference/block-kit/blocks/video-block

        Args:
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
            alt_text (required): A tooltip for the video. Required for accessibility
            video_url (required): The URL to be embedded. Must match any existing unfurl domains within the app
                and point to a HTTPS URL.
            thumbnail_url (required): The thumbnail image URL
            title (required): Video title in plain text format. Must be less than 200 characters.
            title_url: Hyperlink for the title text. Must correspond to the non-embeddable URL for the video.
                Must go to an HTTPS URL.
            description: Description for video in plain text format.
            provider_icon_url: Icon for the video provider - ex. Youtube icon
            provider_name: The originating application or domain of the video ex. Youtube
            author_name: Author name to be displayed. Must be less than 50 characters.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.alt_text = alt_text
        self.video_url = video_url
        self.thumbnail_url = thumbnail_url
        self.title = TextObject.parse(title, default_type=PlainTextObject.type)
        self.title_url = title_url
        self.description = TextObject.parse(description, default_type=PlainTextObject.type)
        self.provider_icon_url = provider_icon_url
        self.provider_name = provider_name
        self.author_name = author_name

    @JsonValidator("alt_text attribute must be specified")
    def _validate_alt_text(self):
        return self.alt_text is not None

    @JsonValidator("video_url attribute must be specified")
    def _validate_video_url(self):
        return self.video_url is not None

    @JsonValidator("thumbnail_url attribute must be specified")
    def _validate_thumbnail_url(self):
        return self.thumbnail_url is not None

    @JsonValidator("title attribute must be specified")
    def _validate_title(self):
        return bool(self.title)

    @JsonValidator(f"title attribute cannot exceed {title_max_length} characters")
    def _validate_title_length(self):
        return self.title is None or len(self.title.text) < self.title_max_length

    @JsonValidator(f"author_name attribute cannot exceed {author_name_max_length} characters")
    def _validate_author_name_length(self):
        return self.author_name is None or len(self.author_name) < self.author_name_max_length


class RichTextBlock(Block):
    type = "rich_text"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, RichTextElement]],
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """A block that is used to hold interactive elements.

        https://docs.slack.dev/reference/block-kit/blocks/rich-text-block

        Args:
            elements (required): An array of rich text objects -
                rich_text_section, rich_text_list, rich_text_quote, rich_text_preformatted
            block_id: A unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message or view and each iteration of a message or view.
                If a message or view is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.elements = BlockElement.parse_all(elements)


class TableBlock(Block):
    type = "table"
    rows_max = 100
    columns_max = 20

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"rows", "column_settings"})

    def __init__(
        self,
        *,
        rows: Sequence[Sequence[Union[Dict[str, Any], "RawTextObject", "RawNumberObject", "RichTextBlock"]]],
        column_settings: Optional[Sequence[Optional[Union[Dict[str, Any], "TableBlockColumnSettings"]]]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays structured information in a table.

        https://docs.slack.dev/reference/block-kit/blocks/table-block

        Args:
            rows (required): An array consisting of table rows. Maximum 100 rows.
                Each row object is an array with a max of 20 table cells.
                Table cells can have a type of rich_text, raw_text, or raw_number.
            column_settings: An array describing column behavior. If there are fewer items in the column_settings array
                than there are columns in the table, then the items in the the column_settings array will describe
                the same number of columns in the table as there are in the array itself.
                Any additional columns will have the default behavior. Maximum 20 items.
                See below for column settings schema.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
                You can use this block_id when you receive an interaction payload to identify the source of the action.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.rows = rows
        self.column_settings = column_settings

    @JsonValidator("rows attribute must be specified")
    def _validate_rows(self):
        return self.rows is not None and len(self.rows) > 0

    @JsonValidator(f"rows attribute cannot exceed {rows_max} rows")
    def _validate_rows_length(self):
        return self.rows is None or len(self.rows) <= self.rows_max

    @JsonValidator(f"each row cannot exceed {columns_max} cells")
    def _validate_cells_length(self):
        return self.rows is None or all(len(row) <= self.columns_max for row in self.rows)


class TaskCardBlock(Block):
    type = "task_card"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "task_id",
                "title",
                "details",
                "output",
                "sources",
                "status",
                "icon",
            }
        )

    def __init__(
        self,
        *,
        task_id: str,
        title: str,
        details: Optional[Union[RichTextBlock, dict]] = None,
        output: Optional[Union[RichTextBlock, dict]] = None,
        sources: Optional[Sequence[Union[UrlSourceElement, dict]]] = None,
        status: str,  # pending, in_progress, complete, error
        block_id: Optional[str] = None,
        icon: Optional[Union[Dict[str, Any], SlackIconObject]] = None,
        **others: dict,
    ):
        """Displays a single task, representing a single action.

        https://docs.slack.dev/reference/block-kit/blocks/task-card-block/

        Args:
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
            task_id (required): ID for the task
            title (required): Title of the task in plain text
            details: Details of the task in the form of a single "rich_text" entity.
            output: Output of the task in the form of a single "rich_text" entity.
            sources: Array of URL source elements used to generate a response.
            status: The state of a task. Either "pending", "in_progress", "complete", or "error".
            icon: A Slack icon object associated with the task.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.task_id = task_id
        self.title = title
        self.details = details
        self.output = output
        self.sources = sources
        self.status = status
        self.icon = SlackIconObject(**icon) if isinstance(icon, dict) else icon

    @JsonValidator("status must be an expected value (pending, in_progress, complete, or error)")
    def _validate_rows(self):
        return self.status in ["pending", "in_progress", "complete", "error"]


class PlanBlock(Block):
    type = "plan"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "title",
                "tasks",
            }
        )

    def __init__(
        self,
        *,
        title: str,
        tasks: Optional[Sequence[Union[Dict, TaskCardBlock]]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays a collection of related tasks.

        https://docs.slack.dev/reference/block-kit/blocks/plan-block/

        Args:
            block_id: A string acting as a unique identifier for a block. If not specified, one will be generated.
                Maximum length for this field is 255 characters.
                block_id should be unique for each message and each iteration of a message.
                If a message is updated, use a new block_id.
            title (required): Title of the plan in plain text
            tasks: A sequence of task card blocks. Each task represents a single action within the plan.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.title = title
        self.tasks = tasks


class AlertBlock(Block):
    type = "alert"
    valid_levels = {"default", "info", "warning", "error", "success"}

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"text", "level"})

    def __init__(
        self,
        *,
        text: Union[str, dict, TextObject],
        level: Optional[str] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays alerts, warnings, and informational messages.

        https://docs.slack.dev/reference/block-kit/blocks/alert-block

        Args:
            text (required): The alert message, using plain_text or mrkdwn formatting.
            level: One of "default", "info", "warning", "error", or "success".
                Will be "default" if omitted.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.text = TextObject.parse(text)
        self.level = level

    @JsonValidator("text attribute must be specified")
    def _validate_text(self):
        return self.text is not None

    @JsonValidator("level must be a valid value (default, info, warning, error, success)")
    def _validate_level(self):
        return self.level is None or self.level in self.valid_levels


class CardBlock(Block):
    type = "card"
    title_max_length = 150
    subtitle_max_length = 150
    body_max_length = 200
    subtext_max_length = 200

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "hero_image",
                "icon",
                "title",
                "subtitle",
                "body",
                "actions",
                "slack_icon",
                "subtext",
            }
        )

    def __init__(
        self,
        *,
        block_id: Optional[str] = None,
        hero_image: Optional[Union[dict, ImageElement]] = None,
        icon: Optional[Union[dict, ImageElement]] = None,
        title: Optional[Union[str, dict, TextObject]] = None,
        subtitle: Optional[Union[str, dict, TextObject]] = None,
        body: Optional[Union[str, dict, TextObject]] = None,
        actions: Optional[Sequence[Union[dict, BlockElement]]] = None,
        slack_icon: Optional[Union[Dict[str, Any], SlackIconObject]] = None,
        subtext: Optional[Union[str, dict, TextObject]] = None,
        **others: dict,
    ):
        """Displays content in a card.

        https://docs.slack.dev/reference/block-kit/blocks/card-block

        Args:
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
            hero_image: Link to the top image used on the card. Max length 3000 characters.
                The alt_text property has a max length of 2000 characters.
            icon: Link to the small image used next to the card's title and subtitle. Max length
                3000 characters. The alt_text property has a max length of 2000 characters.
            title: Title of the card. 150 characters max.
            subtitle: Subtitle of the card. 150 characters max.
            body: Content of the card. 200 characters max.
            actions: Action buttons shown at the bottom of the card.
            slack_icon: A Slack icon to be rendered next to the card's title and subtitle. Mutually exclusive
                with icon, that is, only one of icon & slack_icon can be present as they render in the same
                location on the card.
            subtext: Text shown below the body of the card, as a text object using plain_text or mrkdwn
                formatting. 200 characters max.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.hero_image = hero_image
        self.icon = icon
        self.title = TextObject.parse(title, default_type=MarkdownTextObject.type)
        self.subtitle = TextObject.parse(subtitle, default_type=MarkdownTextObject.type)
        self.body = TextObject.parse(body, default_type=MarkdownTextObject.type)
        self.actions = BlockElement.parse_all(actions) if actions else None
        self.slack_icon = SlackIconObject(**slack_icon) if isinstance(slack_icon, dict) else slack_icon
        self.subtext = TextObject.parse(subtext, default_type=MarkdownTextObject.type)

    @JsonValidator("At least one of hero_image, title, actions, or body is required")
    def _validate_content(self):
        return self.hero_image is not None or self.title is not None or self.actions is not None or self.body is not None

    @JsonValidator("only one of icon or slack_icon can be present")
    def _validate_icon_exclusive(self):
        return self.icon is None or self.slack_icon is None

    @JsonValidator(f"title attribute cannot exceed {title_max_length} characters")
    def _validate_title_length(self):
        return self.title is None or self.title.text is None or len(self.title.text) <= self.title_max_length

    @JsonValidator(f"subtitle attribute cannot exceed {subtitle_max_length} characters")
    def _validate_subtitle_length(self):
        return self.subtitle is None or self.subtitle.text is None or len(self.subtitle.text) <= self.subtitle_max_length

    @JsonValidator(f"body attribute cannot exceed {body_max_length} characters")
    def _validate_body_length(self):
        return self.body is None or self.body.text is None or len(self.body.text) <= self.body_max_length

    @JsonValidator(f"subtext attribute cannot exceed {subtext_max_length} characters")
    def _validate_subtext_length(self):
        return self.subtext is None or self.subtext.text is None or len(self.subtext.text) <= self.subtext_max_length


class ContainerBlock(Block):
    type = "container"
    title_max_length = 150
    subtitle_max_length = 150
    child_blocks_max_length = 10
    valid_widths = {"narrow", "standard", "wide", "full"}

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "title",
                "rich_text_title",
                "subtitle",
                "child_blocks",
                "width",
                "icon",
                "is_collapsible",
                "default_collapsed",
                "has_header_divider",
            }
        )

    def __init__(
        self,
        *,
        child_blocks: Sequence[Union[dict, "Block"]],
        title: Optional[Union[str, dict, PlainTextObject]] = None,
        rich_text_title: Optional[Union[dict, "RichTextBlock"]] = None,
        subtitle: Optional[Union[str, dict, TextObject]] = None,
        width: Optional[str] = None,
        icon: Optional[Union[dict, ImageElement]] = None,
        is_collapsible: Optional[bool] = None,
        default_collapsed: Optional[bool] = None,
        has_header_divider: Optional[bool] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """A general-purpose wrapper for grouping child blocks together, with a configurable size.

        https://docs.slack.dev/reference/block-kit/blocks/container-block

        Args:
            child_blocks (required): An array of blocks. Maximum 10 blocks.
            title: Plain text title. Maximum 150 characters. One of title or rich_text_title is required.
            rich_text_title: Rich text title. Takes precedence over title if both are provided.
            subtitle: Plain text or markdown subtitle. Maximum 150 characters.
            width: Controls sizing. One of "narrow", "standard", "wide", or "full". Defaults to "standard".
            icon: An image element displayed alongside the title and subtitle.
            is_collapsible: Whether the container can be collapsed. Defaults to false.
            default_collapsed: Whether the container is collapsed by default. Requires is_collapsible to be true.
            has_header_divider: Whether to show a visible border separating header from content.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.title = TextObject.parse(title, default_type=PlainTextObject.type) if title is not None else None
        self.rich_text_title = rich_text_title
        self.subtitle = TextObject.parse(subtitle, default_type=PlainTextObject.type) if subtitle is not None else None
        self.child_blocks = Block.parse_all(child_blocks)
        self.width = width
        self.icon = BlockElement.parse(icon) if icon is not None else None
        self.is_collapsible = is_collapsible
        self.default_collapsed = default_collapsed
        self.has_header_divider = has_header_divider

    @JsonValidator("title or rich_text_title attribute must be specified")
    def _validate_title_or_rich_text_title(self):
        return self.title is not None or self.rich_text_title is not None

    @JsonValidator(f"title attribute cannot exceed {title_max_length} characters")
    def _validate_title_length(self):
        return self.title is None or self.title.text is None or len(self.title.text) <= self.title_max_length

    @JsonValidator(f"subtitle attribute cannot exceed {subtitle_max_length} characters")
    def _validate_subtitle_length(self):
        return self.subtitle is None or self.subtitle.text is None or len(self.subtitle.text) <= self.subtitle_max_length

    @JsonValidator("child_blocks attribute must be specified")
    def _validate_child_blocks_present(self):
        return self.child_blocks is not None and len(self.child_blocks) >= 1

    @JsonValidator(f"child_blocks attribute cannot exceed {child_blocks_max_length} blocks")
    def _validate_child_blocks_length(self):
        return self.child_blocks is None or len(self.child_blocks) <= self.child_blocks_max_length

    @JsonValidator("width must be a valid value (narrow, standard, wide, full)")
    def _validate_width(self):
        return self.width is None or self.width in self.valid_widths

    @JsonValidator("has_header_divider cannot be set when is_collapsible is true")
    def _validate_header_divider_collapsible(self):
        return not (self.is_collapsible is True and self.has_header_divider is True)


class CarouselBlock(Block):
    type = "carousel"
    elements_max_length = 10

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, CardBlock]],
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays related card blocks in a horizontally-scrolling container.

        https://docs.slack.dev/reference/block-kit/blocks/carousel-block

        Args:
            elements (required): A list of cards. Minimum 1, maximum 10 cards.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.elements = Block.parse_all(elements)

    @JsonValidator("elements attribute must contain at least 1 card")
    def _validate_elements_present(self):
        return self.elements is not None and len(self.elements) >= 1

    @JsonValidator(f"elements attribute cannot exceed {elements_max_length} cards")
    def _validate_elements_length(self):
        return self.elements is None or len(self.elements) <= self.elements_max_length


class AuthProviderBlock(Block):
    type = "auth_provider"
    value_max_length = 150
    name_max_length = 75
    description_max_length = 150
    connected_identity_max_length = 75
    connected_context_max_length = 75
    url_max_length = 3000

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "value",
                "name",
                "is_connected",
                "description",
                "icon_url",
                "auth_url",
                "disconnect_url",
                "connected_identity",
                "connected_context",
                "accessory",
                "fallback",
            }
        )

    def __init__(
        self,
        *,
        value: str,
        name: Union[str, dict, PlainTextObject],
        is_connected: bool,
        description: Optional[Union[str, dict, PlainTextObject]] = None,
        icon_url: Optional[str] = None,
        auth_url: Optional[str] = None,
        disconnect_url: Optional[str] = None,
        connected_identity: Optional[Union[str, dict, PlainTextObject]] = None,
        connected_context: Optional[Union[str, dict, PlainTextObject]] = None,
        accessory: Optional[Union[dict, OverflowMenuElement]] = None,
        fallback: Optional[Sequence[Union[dict, Block]]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays authentication provider information, including its icon, name, and connection state.

        https://docs.slack.dev/reference/block-kit/blocks/auth-provider-block

        Args:
            value (required): Unique identifier for this provider within the app. Sent as the value of the Connect
                button and the standalone Disconnect button in interaction payloads, which identifies the provider.
                Their action_ids are always auth_provider_connect and auth_provider_disconnect. A Disconnect folded
                into your accessory overflow menu arrives on that overflow's action_id instead. Maximum 150 characters.
            name (required): Human-readable name of the provider. Must be plain_text. Maximum 75 characters.
            is_connected (required): Whether this provider is currently connected or disconnected. Slack records this
                state for the user, so an omitted value would be indistinguishable from an explicit false and silently
                mark the user as disconnected.
            description: Brief description of what this connection enables. Shown only while the user isn't
                connected. Must be plain_text. Maximum 150 characters.
            icon_url: URL for the provider icon image. Must be HTTPs format. Falls back to the app's avatar when
                absent. If the image fails to load, Slack shows a default icon. Maximum 3,000 characters.
            auth_url: OAuth redirect URL opened when the user clicks Connect. Must be HTTPs format on a host listed in
                features.user_connections.auth_hosts, or localhost while you develop. Maximum 3,000 characters.
            disconnect_url: URL opened when the user clicks Disconnect. Must be HTTPs format on a host listed in
                features.user_connections.auth_hosts, or localhost while you develop. Maximum 3,000 characters.
            connected_identity: Display name of the connected account, shown when is_connected is true. Slack keeps
                it for up to an hour to show your views and never saves it with a view, so send it every time you
                publish or update a view, and republish a Home tab to keep showing it. Must be plain_text.
                Maximum 75 characters.
            connected_context: Additional context about the connection, such as an org, tenant, or workspace name.
                Kept the same way as connected_identity. Must be plain_text. Maximum 75 characters.
            accessory: Overflow menu shown when connected (e.g., Switch accounts). Slack adds Disconnect as its first
                option, so up to four of your own options are shown. Picking Disconnect arrives on this overflow's
                action_id with a selected_option.value of auth_provider_disconnect and no provider value. Options of
                your own that use that value are dropped. Don't use auth_provider_connect or auth_provider_disconnect
                as the overflow's action_id.
            fallback: Stable blocks rendered by clients that don't recognize auth_provider, spliced into the parent
                blocks array.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.value = value
        self.name = TextObject.parse(name, default_type=PlainTextObject.type)
        self.is_connected = is_connected
        self.description = TextObject.parse(description, default_type=PlainTextObject.type)
        self.icon_url = icon_url
        self.auth_url = auth_url
        self.disconnect_url = disconnect_url
        self.connected_identity = TextObject.parse(connected_identity, default_type=PlainTextObject.type)
        self.connected_context = TextObject.parse(connected_context, default_type=PlainTextObject.type)
        self.accessory = BlockElement.parse(accessory)
        self.fallback = Block.parse_all(fallback) if fallback is not None else None

    @JsonValidator("value attribute must be specified")
    def _validate_value(self):
        return self.value is not None and len(self.value) >= 1

    @JsonValidator(f"value attribute cannot exceed {value_max_length} characters")
    def _validate_value_length(self):
        return self.value is None or len(self.value) <= self.value_max_length

    @JsonValidator("name attribute must be specified")
    def _validate_name(self):
        return self.name is not None

    @JsonValidator(f"name attribute cannot exceed {name_max_length} characters")
    def _validate_name_length(self):
        return self.name is None or len(self.name.text) <= self.name_max_length

    @JsonValidator("is_connected attribute must be specified")
    def _validate_is_connected(self):
        return self.is_connected is not None

    @JsonValidator(f"description attribute cannot exceed {description_max_length} characters")
    def _validate_description_length(self):
        return self.description is None or len(self.description.text) <= self.description_max_length

    @JsonValidator(f"connected_identity attribute cannot exceed {connected_identity_max_length} characters")
    def _validate_connected_identity_length(self):
        return self.connected_identity is None or len(self.connected_identity.text) <= self.connected_identity_max_length

    @JsonValidator(f"connected_context attribute cannot exceed {connected_context_max_length} characters")
    def _validate_connected_context_length(self):
        return self.connected_context is None or len(self.connected_context.text) <= self.connected_context_max_length

    @JsonValidator(f"icon_url attribute cannot exceed {url_max_length} characters")
    def _validate_icon_url_length(self):
        return self.icon_url is None or len(self.icon_url) <= self.url_max_length

    @JsonValidator(f"auth_url attribute cannot exceed {url_max_length} characters")
    def _validate_auth_url_length(self):
        return self.auth_url is None or len(self.auth_url) <= self.url_max_length

    @JsonValidator(f"disconnect_url attribute cannot exceed {url_max_length} characters")
    def _validate_disconnect_url_length(self):
        return self.disconnect_url is None or len(self.disconnect_url) <= self.url_max_length

    @JsonValidator("accessory attribute must be an overflow menu element")
    def _validate_accessory(self):
        return self.accessory is None or isinstance(self.accessory, OverflowMenuElement)


class DataTableBlock(Block):
    type = "data_table"
    page_size_min = 1
    page_size_max = 100
    rows_min = 2
    rows_max = 201
    columns_min = 1
    columns_max = 20

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"rows", "caption", "page_size", "row_header_column_index"})

    def __init__(
        self,
        *,
        rows: Sequence[Sequence[Union[ActionCellObject, RawTextObject, RawNumberObject, RichTextBlock, Dict[str, Any]]]],
        caption: str,
        page_size: Optional[int] = None,
        row_header_column_index: Optional[int] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays rich tables that support pagination, sorting, filtering, and interactivity.

        https://docs.slack.dev/reference/block-kit/blocks/data-table-block

        Args:
            rows (required): An array consisting of table rows.
            caption (required): A caption for the table; used as the value for the HTML caption element.
            page_size: Number of rows per page. Min 1, Max 100. Defaults to 5 if omitted.
            row_header_column_index: The 0-based index of the column that uniquely identifies each row
                (the row header). This column is treated as the row's primary identifier for screen readers.
                Defaults to 0 if omitted.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.rows = [[self._parse_cell(cell) for cell in row] for row in rows] if rows is not None else None
        self.caption = caption
        self.page_size = page_size
        self.row_header_column_index = row_header_column_index

    @staticmethod
    def _parse_cell(
        cell: Union[ActionCellObject, RawTextObject, RawNumberObject, RichTextBlock, Dict[str, Any]],
    ) -> Union[ActionCellObject, RawTextObject, RawNumberObject, RichTextBlock, Dict[str, Any]]:
        if isinstance(cell, dict) and cell.get("type") == ActionCellObject.type:
            return ActionCellObject(**cell)
        return cell

    @JsonValidator("rows attribute must be specified")
    def _validate_rows(self):
        return self.rows is not None and len(self.rows) > 0

    @JsonValidator("caption attribute must be specified")
    def _validate_caption(self):
        return bool(self.caption)

    @JsonValidator(f"page_size must be between {page_size_min} and {page_size_max}")
    def _validate_page_size(self):
        return self.page_size is None or self.page_size_min <= self.page_size <= self.page_size_max

    @JsonValidator(f"rows attribute must have between {rows_min} and {rows_max} rows, including the header row")
    def _validate_rows_length(self):
        return not self.rows or self.rows_min <= len(self.rows) <= self.rows_max

    @JsonValidator(f"each row must have between {columns_min} and {columns_max} cells")
    def _validate_columns_length(self):
        return not self.rows or all(self.columns_min <= len(row) <= self.columns_max for row in self.rows)

    @JsonValidator("every row must have the same number of cells")
    def _validate_rows_same_length(self):
        return not self.rows or len({len(row) for row in self.rows}) == 1

    @JsonValidator("row_header_column_index must be the index of one of the columns")
    def _validate_row_header_column_index(self):
        if self.row_header_column_index is None or not self.rows:
            return True
        return 0 <= self.row_header_column_index < len(self.rows[0])

    @JsonValidator("the header row cannot contain rich_text cells")
    def _validate_header_cells(self):
        if not self.rows:
            return True
        return not any(
            isinstance(cell, RichTextBlock) or (isinstance(cell, dict) and cell.get("type") == RichTextBlock.type)
            for cell in self.rows[0]
        )


class DataVisualizationBlock(Block):
    type = "data_visualization"
    title_max_length = 50

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"title", "chart"})

    def __init__(
        self,
        *,
        title: str,
        chart: Union[Dict[str, Any], DataVisualizationChart],
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Displays data visually in pie, bar, area, or line chart formats.

        https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block

        Args:
            title (required): A short label displayed above the chart. Maximum 50 characters.
            chart (required): The chart-specific payload. Must be one of the following: pie, bar, area, or line.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.title = title
        self.chart = DataVisualizationChart(**chart) if isinstance(chart, dict) else chart

    @JsonValidator("title attribute must be specified")
    def _validate_title(self):
        return bool(self.title)

    @JsonValidator(f"title attribute cannot exceed {title_max_length} characters")
    def _validate_title_length(self):
        return self.title is None or len(self.title) <= self.title_max_length

    @JsonValidator("chart attribute must be specified")
    def _validate_chart(self):
        return self.chart is not None


class QuestionBlock(Block):
    type = "question"
    questions_max_length = 10

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"questions", "submitted", "answers", "answered_by", "fallback"})

    def __init__(
        self,
        *,
        questions: Sequence[Union[Dict[str, Any], QuestionBlockQuestion]],
        submitted: Optional[bool] = None,
        answers: Optional[Sequence[Union[Dict[str, Any], QuestionBlockAnswer]]] = None,
        answered_by: Optional[str] = None,
        fallback: Optional[Sequence[Union[Dict[str, Any], Block]]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Asks the user one or more multiple-choice questions and sends their answers to your app.

        https://docs.slack.dev/reference/block-kit/blocks/question-block

        Args:
            questions (required): The questions, which the user answers one at a time. Minimum 1, maximum 10.
            submitted: true once a user submits. Send it back unchanged so the card stays answered.
            answers: One entry per question, set by Slack once a user submits. Send it back unchanged.
            answered_by: The submitting user's ID. Ignored if an app sets it. Slack sets it when the user submits.
            fallback: Section blocks with each question and its options, or its answer once submitted. Ignored; Slack
                regenerates it on every post or update.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.questions = [QuestionBlockQuestion(**q) if isinstance(q, dict) else q for q in questions]
        self.submitted = submitted
        self.answers = (
            [QuestionBlockAnswer(**a) if isinstance(a, dict) else a for a in answers] if answers is not None else None
        )
        self.answered_by = answered_by
        self.fallback = Block.parse_all(fallback) if fallback is not None else None

    @JsonValidator(f"questions attribute must have 1 to {questions_max_length} questions")
    def _validate_questions(self):
        return 1 <= len(self.questions) <= self.questions_max_length


class LayoutBlock(Block):
    type = "layout"
    label_max_length = 150
    rows_max_length = 5
    valid_grid_lines = {"none", "rows", "outer"}

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"label", "rows", "is_label_visible", "grid_lines", "fallback"})

    def __init__(
        self,
        *,
        label: str,
        rows: Sequence[Union[Dict[str, Any], "LayoutRow"]],
        is_label_visible: Optional[bool] = None,
        grid_lines: Optional[str] = None,
        fallback: Optional[Sequence[Union[Dict[str, Any], Block]]] = None,
        block_id: Optional[str] = None,
        **others: dict,
    ):
        """Arranges other blocks into a grid of rows and side-by-side items.

        https://docs.slack.dev/reference/block-kit/blocks/layout-block

        Args:
            label (required): Describes the layout block. Maximum 150 characters. Shown above the grid only when
                is_label_visible is true, and carries no heading semantics. A layout block's contribution to the
                enclosing surface's block and character limits includes its label plus every nested child block,
                so a dense layout consumes proportionally more of the surface budget.
                Refer to accessibility considerations.
            rows (required): Array of layout row objects. Minimum 1, maximum 5.
            is_label_visible: When set to true, renders the label as bold text above the grid. Defaults to false.
            grid_lines: One of none (default), rows, or outer. Refer to how items share space.
            fallback: Stable top-level blocks rendered by clients that don't support layout blocks.
                Optional on input; always present on output, as an empty array when you supply none.
            block_id: A unique identifier for a block. If not specified, a block_id will be generated.
        """
        super().__init__(type=self.type, block_id=block_id)
        show_unknown_key_warning(self, others)

        self.label = label
        self.rows = [LayoutRow(**r) if isinstance(r, dict) else r for r in rows] if rows is not None else None
        self.is_label_visible = is_label_visible
        self.grid_lines = grid_lines
        self.fallback = [self.parse_child(b) for b in fallback] if fallback is not None else None

    @staticmethod
    def parse_child(block: Union[Dict[str, Any], Block]) -> Union[Dict[str, Any], Block]:
        """Parse a child block, keeping a type the SDK doesn't model yet as the given dict."""
        if isinstance(block, dict) and block.get("type") not in {getattr(c, "type", None) for c in Block.__subclasses__()}:
            return block
        return Block.parse(block) or block

    @JsonValidator("label attribute must be specified")
    def _validate_label(self):
        return bool(self.label)

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self):
        return self.label is None or len(self.label) <= self.label_max_length

    @JsonValidator(f"rows attribute must have 1 to {rows_max_length} layout rows")
    def _validate_rows(self):
        return self.rows is not None and 1 <= len(self.rows) <= self.rows_max_length

    @JsonValidator("grid_lines must be a valid value (none, rows, outer)")
    def _validate_grid_lines(self):
        return self.grid_lines is None or self.grid_lines in self.valid_grid_lines


class LayoutItem(JsonObject):
    """Item of a layout row in a layout block."""

    attributes = {"block", "width", "horizontal_alignment"}
    valid_widths = {"narrow", "standard", "wide"}
    valid_horizontal_alignments = {"start", "center", "end"}

    def __init__(
        self,
        *,
        block: Union[Dict[str, Any], Block],
        width: Optional[str] = None,
        horizontal_alignment: Optional[str] = None,
        **others: dict,
    ):
        """A single child block of a layout row.

        https://docs.slack.dev/reference/block-kit/blocks/layout-block

        Args:
            block (required): The child block rendered in this layout item. Must be an allowed child block type.
                A layout block can hold at most 15 child blocks (5 layout rows × 3 layout items).
            width: One of narrow, standard (default), or wide. Refer to how items share space.
            horizontal_alignment: One of start, center, or end. Omit for default fill behavior.
        """
        show_unknown_key_warning(self, others)
        self.block = LayoutBlock.parse_child(block)
        self.width = width
        self.horizontal_alignment = horizontal_alignment

    @JsonValidator("block attribute must be specified")
    def _validate_block(self):
        return self.block is not None

    @JsonValidator("width must be a valid value (narrow, standard, wide)")
    def _validate_width(self):
        return self.width is None or self.width in self.valid_widths

    @JsonValidator("horizontal_alignment must be a valid value (start, center, end)")
    def _validate_horizontal_alignment(self):
        return self.horizontal_alignment is None or self.horizontal_alignment in self.valid_horizontal_alignments


class LayoutRow(JsonObject):
    """Row of a layout block."""

    attributes = {"items"}
    items_max_length = 3

    def __init__(
        self,
        *,
        items: Sequence[Union[Dict[str, Any], LayoutItem]],
        **others: dict,
    ):
        """A single row of layout items.

        https://docs.slack.dev/reference/block-kit/blocks/layout-block

        Args:
            items (required): Can be from 1–3 layout item objects, rendered horizontally in order.
        """
        show_unknown_key_warning(self, others)
        self.items = [LayoutItem(**i) if isinstance(i, dict) else i for i in items] if items is not None else None

    @JsonValidator(f"items attribute must have 1 to {items_max_length} layout items")
    def _validate_items(self):
        return self.items is not None and 1 <= len(self.items) <= self.items_max_length
