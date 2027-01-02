import copy
import logging
import re
import warnings
from abc import ABCMeta
from typing import Any, Dict, Iterator, List, Optional, Sequence, Set, Type, Union

from slack_sdk.models import show_unknown_key_warning
from slack_sdk.models.basic_objects import EnumValidator, JsonObject, JsonValidator

from .basic_components import (
    ButtonStyles,
    ConfirmObject,
    DispatchActionConfig,
    FeedbackButtonObject,
    MarkdownTextObject,
    Option,
    OptionGroup,
    PlainTextObject,
    SlackFile,
    TextObject,
    Workflow,
)

# -------------------------------------------------
# Block Elements
# -------------------------------------------------


def _normalized_option(option: Union[dict, Option, None]) -> Optional[dict]:
    if option is None:
        return None
    try:
        if isinstance(option, Option):
            return option.to_dict()
        if isinstance(option, dict):
            return Option(**copy.copy(option)).to_dict()
    except Exception:
        # A malformed option should fail this comparison, not crash it with
        # an unrelated error while validating the initial selection.
        return {"_unparseable_option": repr(option)}
    return None


def _initial_options_match(
    options: Optional[Sequence[Union[dict, Option]]],
    option_groups: Optional[Sequence[Union[dict, OptionGroup]]],
    initial_options: Sequence[Union[dict, Option, None]],
) -> bool:
    initial_options = [initial for initial in initial_options if initial is not None]
    if not initial_options:
        return True
    available = [_normalized_option(option) for option in options or []]
    for group in option_groups or []:
        group_options = group.options if isinstance(group, OptionGroup) else group.get("options", [])
        available.extend(_normalized_option(option) for option in group_options)
    return all(_normalized_option(initial) in available for initial in initial_options)


class BlockElement(JsonObject, metaclass=ABCMeta):
    """Block Elements are things that exists inside of your Blocks.

    https://docs.slack.dev/reference/block-kit/block-elements/
    """

    attributes = {"type"}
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
        subtype: Optional[str] = None,
        **others: dict,
    ):
        if subtype:
            self._subtype_warning()
        self.type = type if type else subtype
        show_unknown_key_warning(self, others)

    @classmethod
    def parse(
        cls, block_element: Optional[Union[dict, "BlockElement", TextObject]]
    ) -> Optional[Union["BlockElement", TextObject]]:
        if block_element is None:
            return None
        elif isinstance(block_element, dict):
            if "type" in block_element:
                d = copy.copy(block_element)
                t = d.pop("type")
                for subclass in cls._get_sub_block_elements():
                    if t == getattr(subclass, "type", None):
                        return subclass(**d)
                if t == PlainTextObject.type:
                    return PlainTextObject(**d)
                elif t == MarkdownTextObject.type:
                    return MarkdownTextObject(**d)
        elif isinstance(block_element, (TextObject, BlockElement)):
            return block_element
        cls.logger.warning(f"Unknown element detected and skipped ({block_element})")
        return None

    @classmethod
    def parse_all(
        cls, block_elements: Sequence[Union[dict, "BlockElement", TextObject]]
    ) -> List[Union["BlockElement", TextObject]]:
        return [cls.parse(e) for e in block_elements or []]  # type: ignore[misc]

    @classmethod
    def _get_sub_block_elements(cls: Type["BlockElement"]) -> Iterator[Type["BlockElement"]]:
        for subclass in cls.__subclasses__():
            if hasattr(subclass, "type"):
                yield subclass
            yield from subclass._get_sub_block_elements()


# -------------------------------------------------
# Interactive Block Elements
# -------------------------------------------------


# This is a base class
class InteractiveElement(BlockElement):
    action_id_max_length = 255

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"alt_text", "action_id"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        type: Optional[str] = None,
        subtype: Optional[str] = None,
        **others: dict,
    ):
        """An interactive block element.

        We generally recommend using the concrete subclasses for better supports of available properties.
        """
        if subtype:
            self._subtype_warning()
        super().__init__(type=type or subtype)

        # Note that we don't intentionally have show_unknown_key_warning for the unknown key warnings here.
        # It's fine to pass any kwargs to the held dict here although the class does not do any validation.
        # show_unknown_key_warning(self, others)

        self.action_id = action_id

    @JsonValidator(f"action_id attribute cannot exceed {action_id_max_length} characters")
    def _validate_action_id_length(self) -> bool:
        return self.action_id is None or len(self.action_id) <= self.action_id_max_length


# This is a base class
class InputInteractiveElement(InteractiveElement, metaclass=ABCMeta):
    placeholder_max_length = 150

    attributes = {"type", "action_id", "placeholder", "confirm", "focus_on_load"}

    @property
    def subtype(self) -> Optional[str]:
        return self.type

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, TextObject]] = None,
        type: Optional[str] = None,
        subtype: Optional[str] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """InteractiveElement that is usable in input blocks.

        We generally recommend using the concrete subclasses for better supports of available properties.
        """
        if subtype:
            self._subtype_warning()
        super().__init__(action_id=action_id, type=type or subtype)

        # Note that we don't intentionally have show_unknown_key_warning for the unknown key warnings here.
        # It's fine to pass any kwargs to the held dict here although the class does not do any validation.
        # show_unknown_key_warning(self, others)

        self.placeholder = TextObject.parse(placeholder)
        self.confirm = ConfirmObject.parse(confirm)
        self.focus_on_load = focus_on_load

    @JsonValidator(f"placeholder attribute cannot exceed {placeholder_max_length} characters")
    def _validate_placeholder_length(self) -> bool:
        return (
            self.placeholder is None
            or self.placeholder.text is None
            or len(self.placeholder.text) <= self.placeholder_max_length
        )


# -------------------------------------------------
# Button
# -------------------------------------------------


class ButtonElement(InteractiveElement):
    type = "button"
    text_max_length = 75
    url_max_length = 3000
    value_max_length = 2000
    agent_prompt_max_length = 4000

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "text",
                "url",
                "value",
                "style",
                "confirm",
                "accessibility_label",
                "agent_prompt",
                "agent_prompt_display",
                "visible_to_user_ids",
            }
        )

    def __init__(
        self,
        *,
        text: Union[str, dict, TextObject],
        action_id: Optional[str] = None,
        url: Optional[str] = None,
        value: Optional[str] = None,
        style: Optional[str] = None,  # primary, danger
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        accessibility_label: Optional[str] = None,
        agent_prompt: Optional[str] = None,
        agent_prompt_display: Optional[str] = None,
        visible_to_user_ids: Optional[List[str]] = None,
        **others: dict,
    ):
        """An interactive element that inserts a button.

        The button can be a trigger for anything from opening a simple link to starting a complex workflow.
        https://docs.slack.dev/reference/block-kit/block-elements/button-element/

        Args:
            text (required): A text object that defines the button's text.
                Can only be of type: plain_text.
                Maximum length for the text in this field is 75 characters.
            action_id (required): An identifier for this action.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            url: A URL to load in the user's browser when the button is clicked.
                Maximum length for this field is 3000 characters.
                If you're using url, you'll still receive an interaction payload
                and will need to send an acknowledgement response.
            value: The value to send along with the interaction payload.
                Maximum length for this field is 2000 characters.
            style: Decorates buttons with alternative visual color schemes. Use this option with restraint.
                "primary" gives buttons a green outline and text, ideal for affirmation or confirmation actions.
                "primary" should only be used for one button within a set.
                "danger" gives buttons a red outline and text, and should be used when the action is destructive.
                Use "danger" even more sparingly than "primary".
                If you don't include this field, the default button style will be used.
            confirm: A confirm object that defines an optional confirmation dialog after the button is clicked.
            accessibility_label: A label for longer descriptive text about a button element.
                This label will be read out by screen readers instead of the button text object.
                Maximum length for this field is 75 characters.
            agent_prompt: A prompt sent to Slackbot when the button is clicked, if Slackbot AI is available to the user.
                Maximum length for this field is 4000 characters.
            agent_prompt_display: Short text shown instead of the full agent_prompt in the user's Slackbot message.
                Only takes effect alongside agent_prompt and defaults to the button's text.
            visible_to_user_ids: User IDs for which the button appears.
                If not provided, the button is visible to all users.
        """
        super().__init__(action_id=action_id, type=self.type)
        show_unknown_key_warning(self, others)

        # NOTE: default_type=PlainTextObject.type here is only for backward-compatibility with version 2.5.0
        self.text = TextObject.parse(text, default_type=PlainTextObject.type)
        self.url = url
        self.value = value
        self.style = style
        self.confirm = ConfirmObject.parse(confirm)
        self.accessibility_label = accessibility_label
        self.agent_prompt = agent_prompt
        self.agent_prompt_display = agent_prompt_display
        self.visible_to_user_ids = visible_to_user_ids

    @JsonValidator(f"text attribute cannot exceed {text_max_length} characters")
    def _validate_text_length(self) -> bool:
        return self.text is None or self.text.text is None or len(self.text.text) <= self.text_max_length

    @JsonValidator(f"url attribute cannot exceed {url_max_length} characters")
    def _validate_url_length(self) -> bool:
        return self.url is None or len(self.url) <= self.url_max_length

    @JsonValidator(f"value attribute cannot exceed {value_max_length} characters")
    def _validate_value_length(self) -> bool:
        return self.value is None or len(self.value) <= self.value_max_length

    @EnumValidator("style", ButtonStyles)
    def _validate_style_valid(self):
        return self.style is None or self.style in ButtonStyles

    @JsonValidator(f"accessibility_label attribute cannot exceed {text_max_length} characters")
    def _validate_accessibility_label_length(self) -> bool:
        return self.accessibility_label is None or len(self.accessibility_label) <= self.text_max_length

    @JsonValidator(f"agent_prompt attribute cannot exceed {agent_prompt_max_length} characters")
    def _validate_agent_prompt_length(self) -> bool:
        return self.agent_prompt is None or len(self.agent_prompt) <= self.agent_prompt_max_length


class LinkButtonElement(ButtonElement):
    def __init__(
        self,
        *,
        text: Union[str, dict, PlainTextObject],
        url: str,
        action_id: Optional[str] = None,
        style: Optional[str] = None,
        **others: dict,
    ):
        """A simple button that simply opens a given URL.

        You will still receive an interaction payload and will need to send an acknowledgement response.
        This is a helper class that makes creating links simpler.
        https://docs.slack.dev/reference/block-kit/block-elements/button-element/

        Args:
            text (required): A text object that defines the button's text.
                Can only be of type: plain_text.
                Maximum length for the text in this field is 75 characters.
            url (required): A URL to load in the user's browser when the button is clicked.
                Maximum length for this field is 3000 characters.
                If you're using url, you'll still receive an interaction payload
                and will need to send an acknowledgement response.
            action_id (required): An identifier for this action.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            style: Decorates buttons with alternative visual color schemes. Use this option with restraint.
                "primary" gives buttons a green outline and text, ideal for affirmation or confirmation actions.
                "primary" should only be used for one button within a set.
                "danger" gives buttons a red outline and text, and should be used when the action is destructive.
                Use "danger" even more sparingly than "primary".
                If you don't include this field, the default button style will be used.
        """
        super().__init__(
            # NOTE: value must be always absent
            text=text,
            url=url,
            action_id=action_id,
            value=None,
            style=style,
        )
        show_unknown_key_warning(self, others)


# -------------------------------------------------
# Checkboxes
# -------------------------------------------------


class CheckboxesElement(InputInteractiveElement):
    type = "checkboxes"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"options", "initial_options"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        options: Optional[Sequence[Union[dict, Option]]] = None,
        initial_options: Optional[Sequence[Union[dict, Option]]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """A checkbox group that allows a user to choose multiple items from a list of possible options.

        https://docs.slack.dev/reference/block-kit/block-elements/checkboxes-element/

        Args:
            action_id (required): An identifier for the action triggered when the checkbox group is changed.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            options (required): An array of option objects. A maximum of 10 options are allowed.
            initial_options: An array of option objects that exactly matches one or more of the options.
                These options will be selected when the checkbox group initially loads.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                after clicking one of the checkboxes in this element.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.options = Option.parse_all(options)
        self.initial_options = Option.parse_all(initial_options)


# -------------------------------------------------
# DatePicker
# -------------------------------------------------


class DatePickerElement(InputInteractiveElement):
    type = "datepicker"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_date"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        initial_date: Optional[str] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """An element which lets users easily select a date from a calendar style UI.

        Date picker elements can be used inside of SectionBlocks and ActionsBlocks.
        https://docs.slack.dev/reference/block-kit/block-elements/date-picker-element

        Args:
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            placeholder: A plain_text only text object that defines the placeholder text shown on the datepicker.
                Maximum length for the text in this field is 150 characters.
            initial_date: The initial date that is selected when the element is loaded.
                This should be in the format YYYY-MM-DD.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a date is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_date = initial_date

    @JsonValidator("initial_date attribute must be in format 'YYYY-MM-DD'")
    def _validate_initial_date_valid(self) -> bool:
        return (
            self.initial_date is None
            or re.match(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])", self.initial_date) is not None
        )


# -------------------------------------------------
# TimePicker
# -------------------------------------------------


class TimePickerElement(InputInteractiveElement):
    type = "timepicker"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_time", "timezone"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        initial_time: Optional[str] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        timezone: Optional[str] = None,
        **others: dict,
    ):
        """An element which allows selection of a time of day.

        On desktop clients, this time picker will take the form of a dropdown list
        with free-text entry for precise choices.
        On mobile clients, the time picker will use native time picker UIs.
        https://docs.slack.dev/reference/block-kit/block-elements/time-picker-element

        Args:
            action_id (required): An identifier for the action triggered when a time is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            placeholder: A plain_text only text object that defines the placeholder text shown on the timepicker.
                Maximum length for the text in this field is 150 characters.
            initial_time: The initial time that is selected when the element is loaded.
                This should be in the format HH:mm, where HH is the 24-hour format of an hour (00 to 23)
                and mm is minutes with leading zeros (00 to 59), for example 22:25 for 10:25pm.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a time is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
            timezone: The timezone to consider for this input value.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_time = initial_time
        self.timezone = timezone

    @JsonValidator("initial_time attribute must be in format 'HH:mm'")
    def _validate_initial_time_valid(self) -> bool:
        return self.initial_time is None or re.match(r"([0-1][0-9]|2[0-3]):([0-5][0-9])", self.initial_time) is not None


# -------------------------------------------------
# DateTimePicker
# -------------------------------------------------


class DateTimePickerElement(InputInteractiveElement):
    type = "datetimepicker"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_date_time"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        initial_date_time: Optional[int] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """An element that allows the selection of a time of day formatted as a UNIX timestamp.

        On desktop clients, this time picker will take the form of a dropdown list and the
        date picker will take the form of a dropdown calendar. Both options will have free-text
        entry for precise choices. On mobile clients, the time picker and date
        picker will use native UIs.
        https://docs.slack.dev/reference/block-kit/block-elements/date-picker-element/

        Args:
            action_id (required): An identifier for the action triggered when a time is selected. You can use this
                when you receive an interaction payload to identify the source of the action. Should be unique among
                all other action_ids in the containing block. Maximum length for this field is 255 characters.
            initial_date_time: The initial date and time that is selected when the element is loaded, represented as
                a UNIX timestamp in seconds. This should be in the format of 10 digits, for example 1628633820
                represents the date and time August 10th, 2021 at 03:17pm PST.
                and mm is minutes with leading zeros (00 to 59), for example 22:25 for 10:25pm.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a time is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_date_time = initial_date_time

    @JsonValidator("initial_date_time attribute must be between 0 and 9999999999 seconds")
    def _validate_initial_date_time_valid(self) -> bool:
        return self.initial_date_time is None or (0 <= self.initial_date_time <= 9999999999)


# -------------------------------------------------
# Feedback Buttons Element
# -------------------------------------------------


class FeedbackButtonsElement(InteractiveElement):
    type = "feedback_buttons"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"positive_button", "negative_button"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        positive_button: Union[dict, FeedbackButtonObject],
        negative_button: Union[dict, FeedbackButtonObject],
        **others: dict,
    ):
        """Buttons to indicate positive or negative feedback.

        https://docs.slack.dev/reference/block-kit/block-elements/feedback-buttons-element

        Args:
            action_id (required): An identifier for this action.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            positive_button (required): A button to indicate positive feedback.
            negative_button (required): A button to indicate negative feedback.
        """
        super().__init__(action_id=action_id, type=self.type)
        show_unknown_key_warning(self, others)

        self.positive_button = FeedbackButtonObject.parse(positive_button)
        self.negative_button = FeedbackButtonObject.parse(negative_button)


# -------------------------------------------------
# Image
# -------------------------------------------------


class ImageElement(BlockElement):
    type = "image"
    image_url_max_length = 3000
    alt_text_max_length = 2000

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"alt_text", "image_url", "slack_file"})

    def __init__(
        self,
        *,
        alt_text: Optional[str] = None,
        image_url: Optional[str] = None,
        slack_file: Optional[Union[Dict[str, Any], SlackFile]] = None,
        **others: dict,
    ):
        """An element to insert an image - this element can be used in section and context blocks only.

        If you want a block with only an image in it,
        you're looking for the image block.
        https://docs.slack.dev/reference/block-kit/block-elements/image-element

        Args:
            alt_text (required): A plain-text summary of the image. This should not contain any markup.
            image_url: The URL of the image to be displayed.
            slack_file: A Slack image file object that defines the source of the image.
        """
        super().__init__(type=self.type)
        show_unknown_key_warning(self, others)

        self.image_url = image_url
        self.alt_text = alt_text
        self.slack_file = slack_file if slack_file is None or isinstance(slack_file, SlackFile) else SlackFile(**slack_file)

    @JsonValidator(f"image_url attribute cannot exceed {image_url_max_length} characters")
    def _validate_image_url_length(self) -> bool:
        return self.image_url is None or len(self.image_url) <= self.image_url_max_length

    @JsonValidator(f"alt_text attribute cannot exceed {alt_text_max_length} characters")
    def _validate_alt_text_length(self) -> bool:
        return len(self.alt_text) <= self.alt_text_max_length  # type: ignore[arg-type]


# -------------------------------------------------
# Icon Button Element
# -------------------------------------------------


class IconButtonElement(InteractiveElement):
    type = "icon_button"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"icon", "text", "accessibility_label", "value", "visible_to_user_ids", "confirm"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        icon: str,
        text: Union[str, dict, TextObject],
        accessibility_label: Optional[str] = None,
        value: Optional[str] = None,
        visible_to_user_ids: Optional[List[str]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        **others: dict,
    ):
        """An icon button to perform actions.

        https://docs.slack.dev/reference/block-kit/block-elements/icon-button-element

        Args:
            action_id: An identifier for this action.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            icon (required): The icon to show (e.g., 'trash').
            text (required): Defines an object containing some text.
            accessibility_label: A label for longer descriptive text about a button element.
                This label will be read out by screen readers instead of the button text object.
                Maximum length for this field is 75 characters.
            value: The button value.
                Maximum length for this field is 2000 characters.
            visible_to_user_ids: User IDs for which the icon appears.
                Maximum length for this field is 10 user IDs.
            confirm: A confirm object that defines an optional confirmation dialog after the button is clicked.
        """
        super().__init__(action_id=action_id, type=self.type)
        show_unknown_key_warning(self, others)

        self.icon = icon
        self.text = TextObject.parse(text, PlainTextObject.type)
        self.accessibility_label = accessibility_label
        self.value = value
        self.visible_to_user_ids = visible_to_user_ids
        self.confirm = ConfirmObject.parse(confirm) if confirm else None


# -------------------------------------------------
# Static Select
# -------------------------------------------------


class StaticSelectElement(InputInteractiveElement):
    type = "static_select"
    options_max_length = 100
    option_groups_max_length = 100

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"options", "option_groups", "initial_option", "show_search_input"})

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        options: Optional[Sequence[Union[dict, Option]]] = None,
        option_groups: Optional[Sequence[Union[dict, OptionGroup]]] = None,
        initial_option: Optional[Union[dict, Option]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        show_search_input: Optional[bool] = None,
        **others: dict,
    ):
        """This is the simplest form of select menu, with a static list of options passed in when defining the element.

        https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element#static_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            options (either options or option_groups is required): An array of option objects.
                Maximum number of options is 100.
                If option_groups is specified, this field should not be.
            option_groups (either options or option_groups is required): An array of option group objects.
                Maximum number of option groups is 100.
                If options is specified, this field should not be.
            initial_option: A single option that exactly matches one of the options or option_groups.
                This option will be selected when the menu initially loads.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a menu item is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
            show_search_input: Whether the menu shows a search input that filters the options as the user types.
                Set to true for long lists of options. If omitted, the menu shows a search input until Slack changes
                the default between January 13 and 20, 2027, after which it opens a standard list of options without one.
                The Slack mobile apps don't use this field.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.options = options
        self.option_groups = option_groups
        self.initial_option = initial_option
        self.show_search_input = show_search_input

    @JsonValidator(f"options attribute cannot exceed {options_max_length} elements")
    def _validate_options_length(self) -> bool:
        return self.options is None or len(self.options) <= self.options_max_length

    @JsonValidator(f"option_groups attribute cannot exceed {option_groups_max_length} elements")
    def _validate_option_groups_length(self) -> bool:
        return self.option_groups is None or len(self.option_groups) <= self.option_groups_max_length

    @JsonValidator("options and option_groups cannot both be specified")
    def _validate_options_and_option_groups_both_specified(self) -> bool:
        return not (self.options is not None and self.option_groups is not None)

    @JsonValidator("options or option_groups must be specified")
    def _validate_neither_options_or_option_groups_is_specified(self) -> bool:
        return self.options is not None or self.option_groups is not None

    @JsonValidator("initial_option must exactly match one of the options or option_groups")
    def _validate_initial_option(self) -> bool:
        return _initial_options_match(self.options, self.option_groups, [self.initial_option])


class StaticMultiSelectElement(InputInteractiveElement):
    type = "multi_static_select"
    options_max_length = 100
    option_groups_max_length = 100

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"options", "option_groups", "initial_options", "max_selected_items"})

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        options: Optional[Sequence[Option]] = None,
        option_groups: Optional[Sequence[OptionGroup]] = None,
        initial_options: Optional[Sequence[Option]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        max_selected_items: Optional[int] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This is the simplest form of select menu, with a static list of options passed in when defining the element.

        https://docs.slack.dev/reference/block-kit/block-elements/multi-select-menu-element#static_multi_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            options (either options or option_groups is required): An array of option objects.
                Maximum number of options is 100.
                If option_groups is specified, this field should not be.
            option_groups (either options or option_groups is required): An array of option group objects.
                Maximum number of option groups is 100.
                If options is specified, this field should not be.
            initial_options: An array of option objects that exactly match one or more of the options
                within options or option_groups. These options will be selected when the menu initially loads.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears before the multi-select choices are submitted.
            max_selected_items: Specifies the maximum number of items that can be selected in the menu.
                Minimum number is 1.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.options = Option.parse_all(options)
        self.option_groups = OptionGroup.parse_all(option_groups)
        self.initial_options = Option.parse_all(initial_options)
        self.max_selected_items = max_selected_items

    @JsonValidator(f"options attribute cannot exceed {options_max_length} elements")
    def _validate_options_length(self) -> bool:
        return self.options is None or len(self.options) <= self.options_max_length

    @JsonValidator(f"option_groups attribute cannot exceed {option_groups_max_length} elements")
    def _validate_option_groups_length(self) -> bool:
        return self.option_groups is None or len(self.option_groups) <= self.option_groups_max_length

    @JsonValidator("options and option_groups cannot both be specified")
    def _validate_options_and_option_groups_both_specified(self) -> bool:
        return self.options is None or self.option_groups is None

    @JsonValidator("options or option_groups must be specified")
    def _validate_neither_options_or_option_groups_is_specified(self) -> bool:
        return self.options is not None or self.option_groups is not None

    @JsonValidator("initial_options must exactly match one or more of the options or option_groups")
    def _validate_initial_options(self) -> bool:
        return _initial_options_match(self.options, self.option_groups, self.initial_options or [])


# SelectElement will be deprecated in version 3, use StaticSelectElement instead
class SelectElement(InputInteractiveElement):
    type = "static_select"
    options_max_length = 100
    option_groups_max_length = 100

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"options", "option_groups", "initial_option", "show_search_input"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[str] = None,
        options: Optional[Sequence[Option]] = None,
        option_groups: Optional[Sequence[OptionGroup]] = None,
        initial_option: Optional[Option] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        show_search_input: Optional[bool] = None,
        **others: dict,
    ):
        """This is the simplest form of select menu, with a static list of options passed in when defining the element.

        https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element#static_select

        Args:
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            options (either options or option_groups is required): An array of option objects.
                Maximum number of options is 100.
                If option_groups is specified, this field should not be.
            option_groups (either options or option_groups is required): An array of option group objects.
                Maximum number of option groups is 100.
                If options is specified, this field should not be.
            initial_option: A single option that exactly matches one of the options or option_groups.
                This option will be selected when the menu initially loads.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a menu item is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
            show_search_input: Whether the menu shows a search input that filters the options as the user types.
                Set to true for long lists of options. If omitted, the menu shows a search input until Slack changes
                the default between January 13 and 20, 2027, after which it opens a standard list of options without one.
                The Slack mobile apps don't use this field.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.options = options
        self.option_groups = option_groups
        self.initial_option = initial_option
        self.show_search_input = show_search_input

    @JsonValidator(f"options attribute cannot exceed {options_max_length} elements")
    def _validate_options_length(self) -> bool:
        return self.options is None or len(self.options) <= self.options_max_length

    @JsonValidator(f"option_groups attribute cannot exceed {option_groups_max_length} elements")
    def _validate_option_groups_length(self) -> bool:
        return self.option_groups is None or len(self.option_groups) <= self.option_groups_max_length

    @JsonValidator("options and option_groups cannot both be specified")
    def _validate_options_and_option_groups_both_specified(self) -> bool:
        return not (self.options is not None and self.option_groups is not None)

    @JsonValidator("options or option_groups must be specified")
    def _validate_neither_options_or_option_groups_is_specified(self) -> bool:
        return self.options is not None or self.option_groups is not None

    @JsonValidator("initial_option must exactly match one of the options or option_groups")
    def _validate_initial_option(self) -> bool:
        return _initial_options_match(self.options, self.option_groups, [self.initial_option])


# -------------------------------------------------
# External Data Source Select
# -------------------------------------------------


class ExternalDataSelectElement(InputInteractiveElement):
    type = "external_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"min_query_length", "initial_option"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, TextObject]] = None,
        initial_option: Union[Optional[Option], Optional[OptionGroup]] = None,
        min_query_length: Optional[int] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This select menu will load its options from an external data source, allowing for a dynamic list of options.

        https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element#external_select

        Args:
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            initial_option: A single option that exactly matches one of the options
                within the options or option_groups loaded from the external data source.
                This option will be selected when the menu initially loads.
            min_query_length: When the typeahead field is used, a request will be sent on every character change.
                If you prefer fewer requests or more fully ideated queries,
                use the min_query_length attribute to tell Slack
                the fewest number of typed characters required before dispatch.
                The default value is 3.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a menu item is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.min_query_length = min_query_length
        self.initial_option = initial_option


class ExternalDataMultiSelectElement(InputInteractiveElement):
    type = "multi_external_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"min_query_length", "initial_options", "max_selected_items"})

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        min_query_length: Optional[int] = None,
        initial_options: Optional[Sequence[Union[dict, Option]]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        max_selected_items: Optional[int] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This select menu will load its options from an external data source, allowing for a dynamic list of options.

        https://docs.slack.dev/reference/block-kit/block-elements/multi-select-menu-element#external_multi_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            min_query_length: When the typeahead field is used, a request will be sent on every character change.
                If you prefer fewer requests or more fully ideated queries,
                use the min_query_length attribute to tell Slack
                the fewest number of typed characters required before dispatch.
                The default value is 3
            initial_options: An array of option objects that exactly match one or more of the options
                within options or option_groups. These options will be selected when the menu initially loads.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                before the multi-select choices are submitted.
            max_selected_items: Specifies the maximum number of items that can be selected in the menu.
                Minimum number is 1.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.min_query_length = min_query_length
        self.initial_options = Option.parse_all(initial_options)
        self.max_selected_items = max_selected_items


# -------------------------------------------------
# Users Select
# -------------------------------------------------


class UserSelectElement(InputInteractiveElement):
    type = "users_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_user"})

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        initial_user: Optional[str] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This select menu will populate its options with a list of Slack users.

        The list is limited to users visible to the current user in the active workspace.
        https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element#users_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_user: The user ID of any valid user to be pre-selected when the menu loads.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a menu item is selected.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_user = initial_user


class UserMultiSelectElement(InputInteractiveElement):
    type = "multi_users_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_users", "max_selected_items"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        initial_users: Optional[Sequence[str]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        max_selected_items: Optional[int] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This select menu will populate its options with a list of Slack users.

        The list is limited to users visible to the current user in the active workspace.
        https://docs.slack.dev/reference/block-kit/block-elements/multi-select-menu-element#users_multi_select

        Args:
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            initial_users: An array of user IDs of any valid users to be pre-selected when the menu loads.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                before the multi-select choices are submitted.
            max_selected_items: Specifies the maximum number of items that can be selected in the menu.
                Minimum number is 1.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_users = initial_users
        self.max_selected_items = max_selected_items


# -------------------------------------------------
# Conversations Select
# -------------------------------------------------


class ConversationFilter(JsonObject):
    attributes = {"include", "exclude_bot_users", "exclude_external_shared_channels"}
    logger = logging.getLogger(__name__)

    def __init__(
        self,
        *,
        include: Optional[Sequence[str]] = None,
        exclude_bot_users: Optional[bool] = None,
        exclude_external_shared_channels: Optional[bool] = None,
    ):
        """Provides a way to filter the list of options in a conversations select menu or conversations multi-select menu.

        https://docs.slack.dev/reference/block-kit/composition-objects/conversation-filter-object

        Args:
            include: Indicates which type of conversations should be included in the list.
                When this field is provided, any conversations that do not match will be excluded.
                You should provide an array of strings from the following options:
                "im", "mpim", "private", and "public". The array cannot be empty.
            exclude_bot_users: Indicates whether to exclude bot users from conversation lists. Defaults to false.
            exclude_external_shared_channels: Indicates whether to exclude external shared channels
                from conversation lists. Defaults to false.
        """
        self.include = include
        self.exclude_bot_users = exclude_bot_users
        self.exclude_external_shared_channels = exclude_external_shared_channels

    @classmethod
    def parse(cls, filter: Optional[Union[dict, "ConversationFilter"]]):
        if filter is None:
            return None
        elif isinstance(filter, ConversationFilter):
            return filter
        elif isinstance(filter, dict):
            d = copy.copy(filter)
            return ConversationFilter(**d)
        else:
            cls.logger.warning(f"Unknown conversation filter object detected and skipped ({filter})")
            return None


class ConversationSelectElement(InputInteractiveElement):
    type = "conversations_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_conversation",
                "response_url_enabled",
                "filter",
                "default_to_current_conversation",
            }
        )

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        initial_conversation: Optional[str] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        response_url_enabled: Optional[bool] = None,
        default_to_current_conversation: Optional[bool] = None,
        filter: Optional[ConversationFilter] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This select menu will populate its options with a list of public and private channels, DMs, and MPIMs.

        They are visible to the current user in the active workspace.
        https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element/#conversations_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_conversation: The ID of any valid conversation to be pre-selected when the menu loads.
                If default_to_current_conversation is also supplied, initial_conversation will take precedence.
            confirm: A confirm object that defines an optional confirmation dialog
                that appears after a menu item is selected.
            response_url_enabled: This field only works with menus in input blocks in modals.
                When set to true, the view_submission payload from the menu's parent view will contain a response_url.
                This response_url can be used for message responses. The target conversation for the message
                will be determined by the value of this select menu.
            default_to_current_conversation: Pre-populates the select menu with the conversation
                that the user was viewing when they opened the modal, if available. Default is false.
            filter: A filter object that reduces the list of available conversations using the specified criteria.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_conversation = initial_conversation
        self.response_url_enabled = response_url_enabled
        self.default_to_current_conversation = default_to_current_conversation
        self.filter = filter


class ConversationMultiSelectElement(InputInteractiveElement):
    type = "multi_conversations_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_conversations",
                "max_selected_items",
                "default_to_current_conversation",
                "filter",
            }
        )

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        initial_conversations: Optional[Sequence[str]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        max_selected_items: Optional[int] = None,
        default_to_current_conversation: Optional[bool] = None,
        filter: Optional[Union[dict, ConversationFilter]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This multi-select menu will populate its options with a list of public and private channels, DMs, and MPIMs.

        These are visible to the current user in the active workspace.
        https://docs.slack.dev/reference/block-kit/block-elements/multi-select-menu-element/#conversation_multi_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_conversations: An array of one or more IDs of any valid conversations to be pre-selected
                when the menu loads. If default_to_current_conversation is also supplied,
                initial_conversations will be ignored.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                before the multi-select choices are submitted.
            max_selected_items: Specifies the maximum number of items that can be selected in the menu.
                Minimum number is 1.
            default_to_current_conversation: Pre-populates the select menu with the conversation that
                the user was viewing when they opened the modal, if available. Default is false.
            filter: A filter object that reduces the list of available conversations using the specified criteria.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_conversations = initial_conversations
        self.max_selected_items = max_selected_items
        self.default_to_current_conversation = default_to_current_conversation
        self.filter = ConversationFilter.parse(filter)


# -------------------------------------------------
# Channels Select
# -------------------------------------------------


class ChannelSelectElement(InputInteractiveElement):
    type = "channels_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_channel", "response_url_enabled"})

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        initial_channel: Optional[str] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        response_url_enabled: Optional[bool] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This select menu will populate its options with a list of public channels.

        The channels are visible to the current user in the active workspace.
        https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element/#channels_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_channel: The ID of any valid public channel to be pre-selected when the menu loads.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                after a menu item is selected.
            response_url_enabled: This field only works with menus in input blocks in modals.
                When set to true, the view_submission payload from the menu's parent view will contain a response_url.
                This response_url can be used for message responses.
                The target channel for the message will be determined by the value of this select menu
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_channel = initial_channel
        self.response_url_enabled = response_url_enabled


class ChannelMultiSelectElement(InputInteractiveElement):
    type = "multi_channels_select"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"initial_channels", "max_selected_items"})

    def __init__(
        self,
        *,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        action_id: Optional[str] = None,
        initial_channels: Optional[Sequence[str]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        max_selected_items: Optional[int] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """This multi-select menu will populate its options with a list of public channels.

        The channels are visible to the current user in the active workspace.
        https://docs.slack.dev/reference/block-kit/block-elements/multi-select-menu-element#channel_multi_select

        Args:
            placeholder (required): A plain_text only text object that defines the placeholder text shown on the menu.
                Maximum length for the text in this field is 150 characters.
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_channels: An array of one or more IDs of any valid public channel
                to be pre-selected when the menu loads.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                before the multi-select choices are submitted.
            max_selected_items: Specifies the maximum number of items that can be selected in the menu.
                Minimum number is 1.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_channels = initial_channels
        self.max_selected_items = max_selected_items


# -------------------------------------------------
# Rich Text Input Element
# -------------------------------------------------


class RichTextInputElement(InputInteractiveElement):
    type = "rich_text_input"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_value",
                "dispatch_action_config",
                "min_lines",
                "max_lines",
            }
        )

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        # To avoid circular imports, the RichTextBlock type here is intentionally a string
        initial_value: Optional[Union[Dict[str, Any], "RichTextBlock"]] = None,  # type: ignore[name-defined] # noqa: F821
        dispatch_action_config: Optional[Union[dict, DispatchActionConfig]] = None,
        focus_on_load: Optional[bool] = None,
        min_lines: Optional[int] = None,
        max_lines: Optional[int] = None,
        **others: dict,
    ):
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_value = initial_value
        self.dispatch_action_config = dispatch_action_config
        self.min_lines = min_lines
        self.max_lines = max_lines


# -------------------------------------------------
# Plain Text Input Element
# -------------------------------------------------


class PlainTextInputElement(InputInteractiveElement):
    type = "plain_text_input"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_value",
                "multiline",
                "min_length",
                "max_length",
                "dispatch_action_config",
            }
        )

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        initial_value: Optional[str] = None,
        multiline: Optional[bool] = None,
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
        dispatch_action_config: Optional[Union[dict, DispatchActionConfig]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """A plain-text input, similar to the HTML <input> tag, creates a field where a user can enter freeform data.

        It can appear as a single-line
        field or a larger textarea using the multiline flag. Plain-text input
        elements can be used inside of SectionBlocks and ActionsBlocks.
        https://docs.slack.dev/reference/block-kit/block-elements/plain-text-input-element

        Args:
            action_id (required): An identifier for the input value when the parent modal is submitted.
                You can use this when you receive a view_submission payload to identify the value of the input element.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            placeholder: A plain_text only text object that defines the placeholder text shown
                in the plain-text input. Maximum length for the text in this field is 150 characters.
            initial_value: The initial value in the plain-text input when it is loaded.
            multiline: Indicates whether the input will be a single line (false) or a larger textarea (true).
                Defaults to false.
            min_length: The minimum length of input that the user must provide. If the user provides less,
                they will receive an error. Maximum value is 3000.
            max_length: The maximum length of input that the user can provide. If the user provides more,
                they will receive an error.
            dispatch_action_config: A dispatch configuration object that determines when
                during text input the element returns a block_actions payload.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_value = initial_value
        self.multiline = multiline
        self.min_length = min_length
        self.max_length = max_length
        self.dispatch_action_config = dispatch_action_config


# -------------------------------------------------
# Email Input Element
# -------------------------------------------------


class EmailInputElement(InputInteractiveElement):
    type = "email_text_input"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_value",
                "dispatch_action_config",
            }
        )

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        initial_value: Optional[str] = None,
        dispatch_action_config: Optional[Union[dict, DispatchActionConfig]] = None,
        focus_on_load: Optional[bool] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        **others: dict,
    ):
        """https://docs.slack.dev/reference/block-kit/block-elements/email-input-element.

        Args:
            action_id (required): An identifier for the input value when the parent modal is submitted.
                You can use this when you receive a view_submission payload to identify the value of the input element.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_value: The initial value in the email input when it is loaded.
            dispatch_action_config:  dispatch configuration object that determines when during
                text input the element returns a block_actions payload.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
            placeholder: A plain_text only text object that defines the placeholder text shown in the
                email input. Maximum length for the text in this field is 150 characters.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_value = initial_value
        self.dispatch_action_config = dispatch_action_config


# -------------------------------------------------
# Url Input Element
# -------------------------------------------------


class UrlInputElement(InputInteractiveElement):
    type = "url_text_input"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_value",
                "dispatch_action_config",
            }
        )

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        initial_value: Optional[str] = None,
        dispatch_action_config: Optional[Union[dict, DispatchActionConfig]] = None,
        focus_on_load: Optional[bool] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        **others: dict,
    ):
        """A URL input element, similar to the Plain-text input element.

        It creates a single line field where a user can enter URL-encoded data.
        https://docs.slack.dev/reference/block-kit/block-elements/url-input-element

        Args:
            action_id (required): An identifier for the input value when the parent modal is submitted.
                You can use this when you receive a view_submission payload to identify the value of the input element.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            initial_value: The initial value in the URL input when it is loaded.
            dispatch_action_config: A dispatch configuration object that determines when during text input
                the element returns a block_actions payload.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
            placeholder: A plain_text only text object that defines the placeholder text shown in the URL input.
                Maximum length for the text in this field is 150 characters.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_value = initial_value
        self.dispatch_action_config = dispatch_action_config


# -------------------------------------------------
# Url Source Element
# -------------------------------------------------


class UrlSourceElement(BlockElement):
    type = "url"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "url",
                "text",
            }
        )

    def __init__(
        self,
        *,
        url: str,
        text: str,
        **others: Dict,
    ):
        """A URL source element that displays a URL source for referencing within a task card block.

        https://docs.slack.dev/reference/block-kit/block-elements/url-source-element

        Args:
            url (required): The URL type source.
            text (required): Display text for the URL.
        """
        super().__init__(type=self.type)
        show_unknown_key_warning(self, others)
        self.url = url
        self.text = text


# -------------------------------------------------
# Number Input Element
# -------------------------------------------------


class NumberInputElement(InputInteractiveElement):
    type = "number_input"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "initial_value",
                "is_decimal_allowed",
                "min_value",
                "max_value",
                "dispatch_action_config",
            }
        )

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        is_decimal_allowed: Optional[bool] = False,
        initial_value: Optional[Union[int, float, str]] = None,
        min_value: Optional[Union[int, float, str]] = None,
        max_value: Optional[Union[int, float, str]] = None,
        dispatch_action_config: Optional[Union[dict, DispatchActionConfig]] = None,
        focus_on_load: Optional[bool] = None,
        placeholder: Optional[Union[str, dict, TextObject]] = None,
        **others: dict,
    ):
        """https://docs.slack.dev/reference/block-kit/block-elements/number-input-element/.

        Args:
            action_id (required): An identifier for the input value when the parent modal is submitted.
                You can use this when you receive a view_submission payload to identify the value of the input element.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            is_decimal_allowed (required): Decimal numbers are allowed if is_decimal_allowed= true, set the value to
                false otherwise.
            initial_value: The initial value in the number input when it is loaded.
            min_value: The minimum value, cannot be greater than max_value.
            max_value: The maximum value, cannot be less than min_value.
            dispatch_action_config: A dispatch configuration object that determines when
                during text input the element returns a block_actions payload.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
            placeholder: A plain_text only text object that defines the placeholder text shown
                in the plain-text input. Maximum length for the text in this field is 150 characters.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            placeholder=TextObject.parse(placeholder, PlainTextObject.type),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.initial_value = str(initial_value) if initial_value is not None else None
        self.is_decimal_allowed = is_decimal_allowed
        self.min_value = str(min_value) if min_value is not None else None
        self.max_value = str(max_value) if max_value is not None else None
        self.dispatch_action_config = dispatch_action_config


# -------------------------------------------------
# File Input Element
# -------------------------------------------------


class FileInputElement(InputInteractiveElement):
    type = "file_input"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union(
            {
                "filetypes",
                "max_files",
            }
        )

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        filetypes: Optional[List[str]] = None,
        max_files: Optional[int] = None,
        **others: dict,
    ):
        """https://docs.slack.dev/reference/block-kit/block-elements/file-input-element.

        Args:
            action_id (required): An identifier for the input value when the parent modal is submitted.
                You can use this when you receive a view_submission payload to identify the value of the input element.
                Should be unique among all other action_ids in the containing block. Maximum length is 255 characters.
            filetypes: An array of valid file extensions that will be accepted for this element.
                All file extensions will be accepted if filetypes is not specified.
                This validation is provided for convenience only,
                and you should perform your own file type validation based on what you expect to receive.
            max_files: Maximum number of files that can be uploaded for this file_input element.
                Minimum of 1, maximum of 10. Defaults to 10 if not specified.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
        )
        show_unknown_key_warning(self, others)

        self.filetypes = filetypes
        self.max_files = max_files


# -------------------------------------------------
# Radio Buttons Select
# -------------------------------------------------


class RadioButtonsElement(InputInteractiveElement):
    type = "radio_buttons"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"options", "initial_option"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        options: Optional[Sequence[Union[dict, Option]]] = None,
        initial_option: Optional[Union[dict, Option]] = None,
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        focus_on_load: Optional[bool] = None,
        **others: dict,
    ):
        """A radio button group that allows a user to choose one item from a list of possible options.

        https://docs.slack.dev/reference/block-kit/block-elements/radio-button-group-element

        Args:
            action_id (required): An identifier for the action triggered when the radio button group is changed.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            options (required): An array of option objects. A maximum of 10 options are allowed.
            initial_option: An option object that exactly matches one of the options.
                This option will be selected when the radio button group initially loads.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                after clicking one of the radio buttons in this element.
            focus_on_load: Indicates whether the element will be set to auto focus within the view object.
                Only one element can be set to true. Defaults to false.
        """
        super().__init__(
            type=self.type,
            action_id=action_id,
            confirm=ConfirmObject.parse(confirm),
            focus_on_load=focus_on_load,
        )
        show_unknown_key_warning(self, others)

        self.options = options
        self.initial_option = initial_option

    @JsonValidator("initial_option must exactly match one of the options")
    def _validate_initial_option(self) -> bool:
        return _initial_options_match(self.options, None, [self.initial_option])


# -------------------------------------------------
# Overflow Menu Select
# -------------------------------------------------


class OverflowMenuElement(InteractiveElement):
    type = "overflow"
    options_min_length = 1
    options_max_length = 5

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"confirm", "options"})

    def __init__(
        self,
        *,
        action_id: Optional[str] = None,
        options: Sequence[Option],
        confirm: Optional[Union[dict, ConfirmObject]] = None,
        **others: dict,
    ):
        """This is like a cross between a button and a select menu.

        When a user clicks
        on this overflow button, they will be presented with a list of options to
        choose from. Unlike the select menu, there is no typeahead field, and the
        button always appears with an ellipsis ("…") rather than customisable text.

        As such, it is usually used if you want a more compact layout than a select
        menu, or to supply a list of less visually important actions after a row of
        buttons. You can also specify simple URL links as overflow menu options,
        instead of actions.

        https://docs.slack.dev/reference/block-kit/block-elements/overflow-menu-element

        Args:
            action_id (required): An identifier for the action triggered when a menu option is selected.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            options (required): An array of option objects to display in the menu.
                Maximum number of options is 5, minimum is 1.
            confirm: A confirm object that defines an optional confirmation dialog that appears
                after a menu item is selected.
        """
        super().__init__(action_id=action_id, type=self.type)
        show_unknown_key_warning(self, others)

        self.options = options
        self.confirm = ConfirmObject.parse(confirm)

    @JsonValidator(f"options attribute must have between {options_min_length} and {options_max_length} items")
    def _validate_options_length(self) -> bool:
        return self.options_min_length <= len(self.options) <= self.options_max_length


# -------------------------------------------------
# Workflow Button
# -------------------------------------------------


class WorkflowButtonElement(InteractiveElement):
    type = "workflow_button"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"text", "workflow", "style", "accessibility_label"})

    def __init__(
        self,
        *,
        text: Union[str, dict, TextObject],
        action_id: Optional[str] = None,
        workflow: Optional[Union[dict, Workflow]] = None,
        style: Optional[str] = None,  # primary, danger
        accessibility_label: Optional[str] = None,
        **others: dict,
    ):
        """Allows users to run a link trigger with customizable inputs.

        Interactive component - but interactions with workflow button elements will not send block_actions events,
        since these are used to start new workflow runs.
        https://docs.slack.dev/reference/block-kit/block-elements/workflow-button-element

        Args:
            text (required): A text object that defines the button's text.
                Can only be of type: plain_text. text may truncate with ~30 characters.
                Maximum length for the text in this field is 75 characters.
            action_id (required): An identifier for this action.
                You can use this when you receive an interaction payload to identify the source of the action.
                Should be unique among all other action_ids in the containing block.
                Maximum length for this field is 255 characters.
            workflow: A workflow object that contains details about the workflow
                that will run when the button is clicked.
            style: Decorates buttons with alternative visual color schemes. Use this option with restraint.
                "primary" gives buttons a green outline and text, ideal for affirmation or confirmation actions.
                "primary" should only be used for one button within a set.
                "danger" gives buttons a red outline and text, and should be used when the action is destructive.
                Use "danger" even more sparingly than "primary".
                If you don't include this field, the default button style will be used.
            accessibility_label: A label for longer descriptive text about a button element.
                This label will be read out by screen readers instead of the button text object.
                Maximum length for this field is 75 characters.
        """
        super().__init__(action_id=action_id, type=self.type)
        show_unknown_key_warning(self, others)

        # NOTE: default_type=PlainTextObject.type here is only for backward-compatibility with version 2.5.0
        self.text = TextObject.parse(text, default_type=PlainTextObject.type)
        self.workflow = workflow
        self.style = style
        self.accessibility_label = accessibility_label


# -------------------------------------------------
# Rich text elements
# -------------------------------------------------


class RichTextElement(BlockElement):
    pass


class RichTextListElement(RichTextElement):
    type = "rich_text_list"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements", "style", "indent", "offset", "border"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, RichTextElement]],
        style: Optional[str] = None,  # bullet, ordered
        indent: Optional[int] = None,
        offset: Optional[int] = None,
        border: Optional[int] = None,
        **others: dict,
    ):
        super().__init__(type=self.type)
        show_unknown_key_warning(self, others)
        self.elements = BlockElement.parse_all(elements)
        self.style = style
        self.indent = indent
        self.offset = offset
        self.border = border


class RichTextPreformattedElement(RichTextElement):
    type = "rich_text_preformatted"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements", "border", "language"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, RichTextElement]],
        border: Optional[int] = None,
        language: Optional[str] = None,
        **others: dict,
    ):
        super().__init__(type=self.type)
        show_unknown_key_warning(self, others)
        self.elements = BlockElement.parse_all(elements)
        self.border = border
        self.language = language


class RichTextQuoteElement(RichTextElement):
    type = "rich_text_quote"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, RichTextElement]],
        **others: dict,
    ):
        super().__init__(type=self.type)
        show_unknown_key_warning(self, others)
        self.elements = BlockElement.parse_all(elements)


class RichTextSectionElement(RichTextElement):
    type = "rich_text_section"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"elements"})

    def __init__(
        self,
        *,
        elements: Sequence[Union[dict, RichTextElement]],
        **others: dict,
    ):
        super().__init__(type=self.type)
        show_unknown_key_warning(self, others)
        self.elements = BlockElement.parse_all(elements)


class RichTextElementParts:
    class TextStyle:
        def __init__(
            self,
            *,
            bold: Optional[bool] = None,
            italic: Optional[bool] = None,
            strike: Optional[bool] = None,
            code: Optional[bool] = None,
            underline: Optional[bool] = None,
            client_highlight: Optional[bool] = None,
            highlight: Optional[bool] = None,
            unlink: Optional[bool] = None,
        ):
            self.bold = bold
            self.italic = italic
            self.strike = strike
            self.code = code
            self.underline = underline
            self.client_highlight = client_highlight
            self.highlight = highlight
            self.unlink = unlink

        def to_dict(self, *args) -> dict:
            result = {
                "bold": self.bold,
                "italic": self.italic,
                "strike": self.strike,
                "code": self.code,
                "underline": self.underline,
                "client_highlight": self.client_highlight,
                "highlight": self.highlight,
                "unlink": self.unlink,
            }
            return {k: v for k, v in result.items() if v is not None}

    class AttachmentMention(RichTextElement):
        type = "attachment_mention"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "url",
                    "text",
                    "app_id",
                    "entity_id",
                    "icon_url",
                    "channel_id",
                    "ts",
                    "full_size_preview_enabled",
                    "icon_name",
                    "reference_object_type",
                    "product_name",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            url: str,
            text: Optional[str] = None,
            app_id: Optional[str] = None,
            entity_id: Optional[str] = None,
            icon_url: Optional[str] = None,
            channel_id: Optional[str] = None,
            ts: Optional[str] = None,
            full_size_preview_enabled: Optional[bool] = None,
            icon_name: Optional[str] = None,
            reference_object_type: Optional[str] = None,
            product_name: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders a rich app attachment or entity reference.

            https://docs.slack.dev/reference/block-kit/block-elements/attachment-mention-element

            Args:
                url (required): The URL of the app attachment or entity to reference.
                text: Fallback text if attachment not found.
                app_id: The app ID that produced the unfurl. Used to fetch the app's profile for use in rendering.
                entity_id: The Work Object entity ID when the attachment is a Work Object.
                icon_url: An optional override of the icon URL. This will typically be used for adding the Work Object
                    product icon, which can be different from the app's icon.
                channel_id: The encoded channel ID where this attachment lives.
                ts: The encoded message timestamp where this attachment lives.
                full_size_preview_enabled: Whether the work object supports full size preview.
                icon_name: An optional icon name identifier for the attachment (e.g., sf-account, sf-record, sf-list
                    for Salesforce attachments).
                reference_object_type: An optional type identifier for the referenced object (e.g., list_view, record
                    for Salesforce attachments).
                product_name: The product name for the Work Object (e.g., Google Docs, Google Sheets). Used to
                    determine per-product click behavior preferences when the attachment is not available.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.url = url
            self.text = text
            self.app_id = app_id
            self.entity_id = entity_id
            self.icon_url = icon_url
            self.channel_id = channel_id
            self.ts = ts
            self.full_size_preview_enabled = full_size_preview_enabled
            self.icon_name = icon_name
            self.reference_object_type = reference_object_type
            self.product_name = product_name
            self.style = style

        @JsonValidator("url attribute must be specified")
        def _validate_url(self):
            return bool(self.url)

        @JsonValidator("style attribute cannot set code on an attachment_mention element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class Text(RichTextElement):
        type = "text"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"text", "style"})

        def __init__(
            self,
            *,
            text: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.text = text
            self.style = style

    class Canvas(RichTextElement):
        type = "canvas"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "file_id",
                    "label",
                    "hide_title",
                    "section_id",
                    "style",
                    "text",
                    "url",
                    "is_skill_invocation",
                }
            )

        def __init__(
            self,
            *,
            file_id: str,
            label: Optional[str] = None,
            hide_title: Optional[bool] = None,
            section_id: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            text: Optional[str] = None,
            url: Optional[str] = None,
            is_skill_invocation: Optional[bool] = None,
            **others: dict,
        ):
            """Renders as a link to a canvas.

            https://docs.slack.dev/reference/block-kit/block-elements/canvas-element

            Args:
                file_id (required): The ID of the canvas to link to.
                label: What the canvas is labeled.
                hide_title: Whether the title should be hidden.
                section_id: The section ID.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
                text: Title of the canvas.
                url: URL of the canvas.
                is_skill_invocation: True when this canvas element was inserted as a skill invocation.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.file_id = file_id
            self.label = label
            self.hide_title = hide_title
            self.section_id = section_id
            self.style = style
            self.text = text
            self.url = url
            self.is_skill_invocation = is_skill_invocation

        @JsonValidator("file_id attribute must be specified")
        def _validate_file_id(self):
            return bool(self.file_id)

        @JsonValidator("style attribute cannot set code on a canvas element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class CanvasMessageUnfurl(RichTextElement):
        type = "canvas_message_unfurl"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "root_message_ts",
                    "root_message_channel",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            root_message_ts: str,
            root_message_channel: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders as an inline preview of a message inside a canvas message.

            https://docs.slack.dev/reference/block-kit/block-elements/canvas-message-unfurl-element

            Args:
                root_message_ts (required): The timestamp of the root message.
                root_message_channel (required): The channel the root message was posted in.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, and underline.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.root_message_ts = root_message_ts
            self.root_message_channel = root_message_channel
            self.style = style

        @JsonValidator("root_message_ts attribute must be specified")
        def _validate_root_message_ts(self):
            return bool(self.root_message_ts)

        @JsonValidator("root_message_channel attribute must be specified")
        def _validate_root_message_channel(self):
            return bool(self.root_message_channel)

        @JsonValidator("style attribute cannot set code on a canvas_message_unfurl element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class CanvasUserMention(RichTextElement):
        type = "canvas_user_mention"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "user_id",
                    "thread_id",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            user_id: str,
            thread_id: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders as a user mention in canvas content.

            https://docs.slack.dev/reference/block-kit/block-elements/canvas-user-mention-element

            Args:
                user_id (required): The ID of the user to mention within canvas content.
                thread_id: The ID of the thread.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.user_id = user_id
            self.thread_id = thread_id
            self.style = style

        @JsonValidator("user_id attribute must be specified")
        def _validate_user_id(self):
            return bool(self.user_id)

        @JsonValidator("style attribute cannot set code on a canvas_user_mention element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class Channel(RichTextElement):
        type = "channel"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"channel_id", "style"})

        def __init__(
            self,
            *,
            channel_id: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.channel_id = channel_id
            self.style = style

    class Citation(RichTextElement):
        type = "citation"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "url",
                    "text",
                    "index",
                    "details",
                    "from_llm",
                    "is_slack_url",
                }
            )

        def __init__(
            self,
            *,
            url: str,
            text: str,
            index: Optional[int] = None,
            details: Union[
                dict,
                "RichTextElementParts.CitationExternalDetails",
                "RichTextElementParts.CitationFileDetails",
                "RichTextElementParts.CitationMemoryDetails",
                "RichTextElementParts.CitationMessageDetails",
                "RichTextElementParts.CitationWebDetails",
            ],
            from_llm: Optional[bool] = None,
            is_slack_url: Optional[bool] = None,
            **others: dict,
        ):
            """Renders as an AI citation (file, external, web, message, or memory).

            https://docs.slack.dev/reference/block-kit/block-elements/citation-element

            Args:
                url (required): The URL of the cited source.
                text (required): The display text for the citation.
                index: The index of the citation.
                details (required): Details about the cited source. This can be a `file`, `external`, `web`, `message`,
                    or `memory` object.
                from_llm: Indicates whether the citation was generated by the LLM itself.
                is_slack_url: Indicates whether the citation is a Slack URL.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.url = url
            self.text = text
            self.index = index
            self.details = details
            self.from_llm = from_llm
            self.is_slack_url = is_slack_url

        @JsonValidator("url attribute must be specified")
        def _validate_url(self):
            return bool(self.url)

        @JsonValidator("text attribute must be specified")
        def _validate_text(self):
            return bool(self.text)

        @JsonValidator("details attribute must be specified")
        def _validate_details(self):
            return bool(self.details)

    class CitationExternalDetails:
        """The `external` object for the details of a citation element."""

        citation_type = "external"

        def __init__(
            self,
            *,
            app_name: str,
            app_icon_url: str,
        ):
            self.app_name = app_name
            self.app_icon_url = app_icon_url

        def to_dict(self, *args) -> dict:
            return {
                "citation_type": self.citation_type,
                "app_name": self.app_name,
                "app_icon_url": self.app_icon_url,
            }

    class CitationFileDetails:
        """The `file` object for the details of a citation element."""

        citation_type = "file"

        def __init__(
            self,
            *,
            file_id: str,
            descriptor: Optional[str] = None,
        ):
            self.file_id = file_id
            self.descriptor = descriptor

        def to_dict(self, *args) -> dict:
            result = {
                "citation_type": self.citation_type,
                "descriptor": self.descriptor,
                "file_id": self.file_id,
            }
            return {k: v for k, v in result.items() if v is not None}

    class CitationMemoryDetails:
        """The `memory` object for the details of a citation element."""

        citation_type = "memory"

        def __init__(
            self,
            *,
            memory_id: str,
        ):
            self.memory_id = memory_id

        def to_dict(self, *args) -> dict:
            return {
                "citation_type": self.citation_type,
                "memory_id": self.memory_id,
            }

    class CitationMessageDetails:
        """The `message` object for the details of a citation element."""

        citation_type = "message"

        def __init__(
            self,
            *,
            channel: str,
            message_ts: str,
        ):
            self.channel = channel
            self.message_ts = message_ts

        def to_dict(self, *args) -> dict:
            return {
                "citation_type": self.citation_type,
                "channel": self.channel,
                "message_ts": self.message_ts,
            }

    class CitationWebDetails:
        """The `web` object for the details of a citation element."""

        citation_type = "web"

        def __init__(
            self,
            *,
            display_name: str,
            title: Optional[str] = None,
            snippet: Optional[str] = None,
        ):
            self.display_name = display_name
            self.title = title
            self.snippet = snippet

        def to_dict(self, *args) -> dict:
            result = {
                "citation_type": self.citation_type,
                "display_name": self.display_name,
                "title": self.title,
                "snippet": self.snippet,
            }
            return {k: v for k, v in result.items() if v is not None}

    class User(RichTextElement):
        type = "user"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"user_id", "style"})

        def __init__(
            self,
            *,
            user_id: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.user_id = user_id
            self.style = style

    class Emoji(RichTextElement):
        type = "emoji"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"name", "skin_tone", "unicode", "style"})

        def __init__(
            self,
            *,
            name: str,
            skin_tone: Optional[int] = None,
            unicode: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.name = name
            self.skin_tone = skin_tone
            self.unicode = unicode
            self.style = style

    class File(RichTextElement):
        type = "file"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "file_id",
                    "style",
                    "text",
                    "url",
                    "is_skill_invocation",
                }
            )

        def __init__(
            self,
            *,
            file_id: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            text: Optional[str] = None,
            url: Optional[str] = None,
            is_skill_invocation: Optional[bool] = None,
            **others: dict,
        ):
            """Renders as a link to a Slack file.

            https://docs.slack.dev/reference/block-kit/block-elements/file-element

            Args:
                file_id (required): The ID of the file to link to.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
                text: Title of the file.
                url: URL of the file.
                is_skill_invocation: Indicates whether this file element was inserted as a skill invocation.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.file_id = file_id
            self.style = style
            self.text = text
            self.url = url
            self.is_skill_invocation = is_skill_invocation

        @JsonValidator("file_id attribute must be specified")
        def _validate_file_id(self):
            return bool(self.file_id)

        @JsonValidator("style attribute cannot set code on a file element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class Link(RichTextElement):
        type = "link"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"url", "text", "style"})

        def __init__(
            self,
            *,
            url: str,
            text: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.url = url
            self.text = text
            self.style = style

    class ListRecord(RichTextElement):
        type = "list_record"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "file_id",
                    "record_id",
                    "view_id",
                    "style",
                    "text",
                    "url",
                }
            )

        def __init__(
            self,
            *,
            file_id: str,
            record_id: Optional[str] = None,
            view_id: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            text: Optional[str] = None,
            url: Optional[str] = None,
            **others: dict,
        ):
            """Renders as a link to a Slack list record.

            https://docs.slack.dev/reference/block-kit/block-elements/list-record-element

            Args:
                file_id (required): The ID of the Slack list record to link to.
                record_id: The record ID.
                view_id: View ID of the list record.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
                text: Title of the list record.
                url: URL of the list record.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.file_id = file_id
            self.record_id = record_id
            self.view_id = view_id
            self.style = style
            self.text = text
            self.url = url

        @JsonValidator("file_id attribute must be specified")
        def _validate_file_id(self):
            return bool(self.file_id)

        @JsonValidator("style attribute cannot set code on a list_record element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class MessageMention(RichTextElement):
        type = "message_mention"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "channel_id",
                    "message_ts",
                    "author_id",
                    "thread_ts",
                    "style",
                    "text",
                    "url",
                }
            )

        def __init__(
            self,
            *,
            channel_id: str,
            message_ts: str,
            author_id: Optional[str] = None,
            thread_ts: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            text: Optional[str] = None,
            url: Optional[str] = None,
            **others: dict,
        ):
            """Renders as a link to a Slack message.

            https://docs.slack.dev/reference/block-kit/block-elements/message-mention-element

            Args:
                channel_id (required): The ID of the channel containing the message.
                message_ts (required): The timestamp of the message to link to.
                author_id: ID of the author of the message.
                thread_ts: Timestamp of when the message mention occurred.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
                text: Text representing the message.
                url: URL of the message.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.channel_id = channel_id
            self.message_ts = message_ts
            self.author_id = author_id
            self.thread_ts = thread_ts
            self.style = style
            self.text = text
            self.url = url

        @JsonValidator("channel_id attribute must be specified")
        def _validate_channel_id(self):
            return bool(self.channel_id)

        @JsonValidator("message_ts attribute must be specified")
        def _validate_message_ts(self):
            return bool(self.message_ts)

        @JsonValidator("style attribute cannot set code on a message_mention element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class SalesforceDataField(RichTextElement):
        type = "salesforce_data_field"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "salesforce_record_id",
                    "salesforce_field_label",
                    "salesforce_field_api_name",
                    "salesforce_include_field_label",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            salesforce_record_id: str,
            salesforce_field_label: Optional[str] = None,
            salesforce_field_api_name: Optional[str] = None,
            salesforce_include_field_label: Optional[bool] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders as a Salesforce data field reference.

            https://docs.slack.dev/reference/block-kit/block-elements/salesforce-data-field-element

            Args:
                salesforce_record_id (required): The ID of the Salesforce record to reference.
                salesforce_field_label: The Salesforce field label.
                salesforce_field_api_name: The Salesforce field API name.
                salesforce_include_field_label: When true, display the field label before the field value.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.salesforce_record_id = salesforce_record_id
            self.salesforce_field_label = salesforce_field_label
            self.salesforce_field_api_name = salesforce_field_api_name
            self.salesforce_include_field_label = salesforce_include_field_label
            self.style = style

        @JsonValidator("salesforce_record_id attribute must be specified")
        def _validate_salesforce_record_id(self):
            return bool(self.salesforce_record_id)

        @JsonValidator("style attribute cannot set code on a salesforce_data_field element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class Tag(RichTextElement):
        type = "tag"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "text",
                    "color",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            text: str,
            color: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders as a colored tag or pill.

            https://docs.slack.dev/reference/block-kit/block-elements/tag-element

            Args:
                text (required): The text displayed in the tag.
                color: The color of the tag. The options for this value are: "gray", "brown", "purple", "indigo",
                    "blue", "green", "yellow", "orange", "red".
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, underline, and unlink.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.text = text
            self.color = color
            self.style = style

        @JsonValidator("text attribute must be specified")
        def _validate_text(self):
            return bool(self.text)

        @JsonValidator("style attribute cannot set code on a tag element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class Team(RichTextElement):
        type = "team"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"team_id", "style"})

        def __init__(
            self,
            *,
            team_id: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.team_id = team_id
            self.style = style

    class UserGroup(RichTextElement):
        type = "usergroup"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"usergroup_id", "style"})

        def __init__(
            self,
            *,
            usergroup_id: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.usergroup_id = usergroup_id
            self.style = style

    class Date(RichTextElement):
        type = "date"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"timestamp", "format", "url", "fallback", "style"})

        def __init__(
            self,
            *,
            timestamp: int,
            format: str,
            url: Optional[str] = None,
            fallback: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.timestamp = timestamp
            self.format = format
            self.url = url
            self.fallback = fallback
            self.style = style

    class Broadcast(RichTextElement):
        type = "broadcast"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"range", "style"})

        def __init__(
            self,
            *,
            range: str,  # channel, here, ..
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.range = range
            self.style = style

    class Color(RichTextElement):
        type = "color"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union({"value", "style"})

        def __init__(
            self,
            *,
            value: str,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.value = value
            self.style = style

    class WorkObjectMention(RichTextElement):
        type = "work_object_mention"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "entity_id",
                    "app_id",
                    "text",
                    "url",
                    "icon_url",
                    "full_size_preview_enabled",
                    "product_name",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            entity_id: str,
            app_id: str,
            text: str,
            url: str,
            icon_url: Optional[str] = None,
            full_size_preview_enabled: Optional[bool] = None,
            product_name: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders as a Work Object reference.

            https://docs.slack.dev/reference/block-kit/block-elements/work-object-mention-element

            Args:
                entity_id (required): The ID of the Work Object entity.
                app_id (required): The ID of the app associated with the Work Object.
                text (required): The display text for the Work Object reference.
                url (required): The URL of the Work Object.
                icon_url: Optional product icon URL for the Work Object.
                full_size_preview_enabled: Whether the Work Object supports full size preview.
                product_name: The product name for the Work Object. Used to determine per-product click behavior
                    preferences.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, unlink, and underline.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.entity_id = entity_id
            self.app_id = app_id
            self.text = text
            self.url = url
            self.icon_url = icon_url
            self.full_size_preview_enabled = full_size_preview_enabled
            self.product_name = product_name
            self.style = style

        @JsonValidator("entity_id attribute must be specified")
        def _validate_entity_id(self):
            return bool(self.entity_id)

        @JsonValidator("app_id attribute must be specified")
        def _validate_app_id(self):
            return bool(self.app_id)

        @JsonValidator("text attribute must be specified")
        def _validate_text(self):
            return bool(self.text)

        @JsonValidator("url attribute must be specified")
        def _validate_url(self):
            return bool(self.url)

        @JsonValidator("style attribute cannot set code on a work_object_mention element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code

    class WorkflowMention(RichTextElement):
        type = "workflow_mention"

        @property
        def attributes(self) -> Set[str]:  # type: ignore[override]
            return super().attributes.union(
                {
                    "workflow_id",
                    "function_trigger_id",
                    "text",
                    "url",
                    "channel_id",
                    "ts",
                    "style",
                }
            )

        def __init__(
            self,
            *,
            workflow_id: str,
            function_trigger_id: str,
            text: str,
            url: Optional[str] = None,
            channel_id: Optional[str] = None,
            ts: Optional[str] = None,
            style: Optional[Union[dict, "RichTextElementParts.TextStyle"]] = None,
            **others: dict,
        ):
            """Renders as a link to a workflow.

            https://docs.slack.dev/reference/block-kit/block-elements/workflow-mention-element

            Args:
                workflow_id (required): The ID of the workflow to link to.
                function_trigger_id (required): The ID of the function trigger for the workflow.
                text (required): The display text for the workflow link.
                url: URL of the workflow.
                channel_id: The encoded channel ID where this workflow mention lives.
                ts: The encoded message timestamp where this workflow mention lives.
                style: An object of optional boolean properties that dictate style: bold, italic, strike, highlight,
                    client_highlight, unlink, and underline.
            """
            super().__init__(type=self.type)
            show_unknown_key_warning(self, others)
            self.workflow_id = workflow_id
            self.function_trigger_id = function_trigger_id
            self.text = text
            self.url = url
            self.channel_id = channel_id
            self.ts = ts
            self.style = style

        @JsonValidator("workflow_id attribute must be specified")
        def _validate_workflow_id(self):
            return bool(self.workflow_id)

        @JsonValidator("function_trigger_id attribute must be specified")
        def _validate_function_trigger_id(self):
            return bool(self.function_trigger_id)

        @JsonValidator("text attribute must be specified")
        def _validate_text(self):
            return bool(self.text)

        @JsonValidator("style attribute cannot set code on a workflow_mention element")
        def _validate_style_code(self):
            code = self.style.get("code") if isinstance(self.style, dict) else getattr(self.style, "code", None)
            return not code
