import copy
import logging
import warnings
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence, Set, Union

from slack_sdk.models import show_unknown_key_warning
from slack_sdk.models.basic_objects import JsonObject, JsonValidator
from slack_sdk.models.messages import Link

if TYPE_CHECKING:
    from .block_elements import ButtonElement

ButtonStyles = {"danger", "primary"}
DynamicSelectElementTypes = {"channels", "conversations", "users"}


class TextObject(JsonObject):
    """The interface for text objects (types: plain_text, mrkdwn)."""

    attributes = {"text", "type", "emoji"}
    logger = logging.getLogger(__name__)

    def _subtype_warning(self):
        warnings.warn(
            "subtype is deprecated since slackclient 2.6.0, use type instead",
            DeprecationWarning,
        )

    @property
    def subtype(self) -> Optional[str]:
        return self.type

    @classmethod
    def parse(
        cls,
        text: Optional[Union[str, Dict[str, Any], "TextObject"]],
        default_type: str = "mrkdwn",
    ) -> Optional["TextObject"]:
        if not text:
            return None
        elif isinstance(text, str):
            if default_type == PlainTextObject.type:
                return PlainTextObject.from_str(text)
            else:
                return MarkdownTextObject.from_str(text)
        elif isinstance(text, dict):
            d = copy.copy(text)
            t = d.pop("type")
            if t == PlainTextObject.type:
                return PlainTextObject(**d)
            else:
                return MarkdownTextObject(**d)
        elif isinstance(text, TextObject):
            return text
        else:
            cls.logger.warning(f"Unknown type ({type(text)}) detected when parsing a TextObject")
            return None

    def __init__(
        self,
        text: str,
        type: Optional[str] = None,
        subtype: Optional[str] = None,
        emoji: Optional[bool] = None,
        **kwargs,
    ):
        """Super class for new text "objects" used in Block kit."""
        if subtype:
            self._subtype_warning()

        self.text = text
        self.type = type if type else subtype
        self.emoji = emoji


class PlainTextObject(TextObject):
    """plain_text typed text object."""

    type = "plain_text"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"emoji"})

    def __init__(self, *, text: str, emoji: Optional[bool] = None):
        """A plain text object, meaning markdown characters will not be parsed as formatting information.

        https://docs.slack.dev/reference/block-kit/composition-objects/text-object

        Args:
            text (required): The text for the block. This field accepts any of the standard text formatting markup
                when type is mrkdwn.
            emoji: Indicates whether emojis in a text field should be escaped into the colon emoji format.
                This field is only usable when type is plain_text.
        """
        super().__init__(text=text, type=self.type)
        self.emoji = emoji

    @staticmethod
    def from_str(text: str) -> "PlainTextObject":
        return PlainTextObject(text=text, emoji=True)

    @staticmethod
    def direct_from_string(text: str) -> Dict[str, Any]:
        """Transforms a string into the required object shape to act as a PlainTextObject."""
        return PlainTextObject.from_str(text).to_dict()


class MarkdownTextObject(TextObject):
    """mrkdwn typed text object."""

    type = "mrkdwn"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return super().attributes.union({"verbatim"})

    def __init__(self, *, text: str, verbatim: Optional[bool] = None):
        """A Markdown text object, meaning markdown characters will be parsed as formatting information.

        https://docs.slack.dev/reference/block-kit/composition-objects/text-object

        Args:
            text (required): The text for the block. This field accepts any of the standard text formatting markup
                when type is mrkdwn.
            verbatim: When set to false (as is default) URLs will be auto-converted into links,
                conversation names will be link-ified, and certain mentions will be automatically parsed.
                Using a value of true will skip any preprocessing of this nature,
                although you can still include manual parsing strings. This field is only usable when type is mrkdwn.
        """
        super().__init__(text=text, type=self.type)
        self.verbatim = verbatim

    @staticmethod
    def from_str(text: str) -> "MarkdownTextObject":
        """Transforms a string into the required object shape to act as a MarkdownTextObject."""
        return MarkdownTextObject(text=text)

    @staticmethod
    def direct_from_string(text: str) -> Dict[str, Any]:
        """Transforms a string into the required object shape to act as a MarkdownTextObject."""
        return MarkdownTextObject.from_str(text).to_dict()

    @staticmethod
    def from_link(link: Link, title: str = "") -> "MarkdownTextObject":
        """Transform a Link object directly into the required object shape to act as a MarkdownTextObject."""
        if title:
            title = f": {title}"
        return MarkdownTextObject(text=f"{link}{title}")

    @staticmethod
    def direct_from_link(link: Link, title: str = "") -> Dict[str, Any]:
        """Transform a Link object directly into the required object shape to act as a MarkdownTextObject."""
        return MarkdownTextObject.from_link(link, title).to_dict()


class ActionCellObject(JsonObject):
    """action_cell typed object."""

    type = "action_cell"
    attributes = {"element", "fallback", "type"}

    def __init__(
        self,
        *,
        element: Union[Dict[str, Any], "ButtonElement"],
        fallback: Optional[Union[Dict[str, Any], "RawNumberObject", "RawTextObject"]] = None,
        **others: dict,
    ):
        """Defines an object containing a button element. Action cells can only be used in the data table block.

        https://docs.slack.dev/reference/block-kit/blocks/data-table-block

        Args:
            element (required): A button element.
            fallback: A raw_text or raw_number cell.
        """
        show_unknown_key_warning(self, others)
        self.element = element
        self.fallback = fallback

    @JsonValidator("element attribute must be specified")
    def _validate_element(self):
        return self.element is not None


class RawNumberObject(JsonObject):
    """raw_number typed object."""

    type = "raw_number"
    attributes = {"value", "text", "type"}
    logger = logging.getLogger(__name__)

    def __init__(self, *, value: Union[int, float], text: str):
        """Defines an object containing a numeric value.

        Args:
            value (required): The numeric value.
            text (required): The text used to display the value. The minimum length is 1 character.
        """
        self.value = value
        self.text = text

    @JsonValidator("text attribute must have at least 1 character")
    def _validate_text_min_length(self):
        return len(self.text) >= 1


class RawTextObject(TextObject):
    """raw_text typed text object."""

    type = "raw_text"

    @property
    def attributes(self) -> Set[str]:  # type: ignore[override]
        return {"text", "type"}

    def __init__(self, *, text: str):
        """A raw text object used in table block cells.

        https://docs.slack.dev/reference/block-kit/composition-objects/text-object/
        https://docs.slack.dev/reference/block-kit/blocks/table-block

        Args:
            text (required): The text content for the table block cell.
        """
        super().__init__(text=text, type=self.type)

    @staticmethod
    def from_str(text: str) -> "RawTextObject":
        """Transforms a string into a RawTextObject."""
        return RawTextObject(text=text)

    @staticmethod
    def direct_from_string(text: str) -> Dict[str, Any]:
        """Transforms a string into the required object shape to act as a RawTextObject."""
        return RawTextObject.from_str(text).to_dict()

    @JsonValidator("text attribute must have at least 1 character")
    def _validate_text_min_length(self):
        return len(self.text) >= 1


class TableBlockColumnSettings(JsonObject):
    """Column settings for TableBlock columns."""

    @property
    def attributes(self) -> Set[str]:
        return {"align", "is_wrapped"}

    def __init__(
        self,
        *,
        align: Optional[str] = None,
        is_wrapped: Optional[bool] = None,
        **others: dict,
    ):
        """Settings for a single column in a table block.

        https://docs.slack.dev/reference/block-kit/blocks/table-block

        Args:
            align: The alignment for items in this column. Can be "left", "center", or "right".
                Defaults to "left" if not defined.
            is_wrapped: Whether the contents of this column should be wrapped or not.
                Defaults to false if not defined.
        """
        show_unknown_key_warning(self, others)
        self.align = align
        self.is_wrapped = is_wrapped

    @classmethod
    def parse(
        cls, settings: Optional[Union[Dict[str, Any], "TableBlockColumnSettings"]]
    ) -> Optional["TableBlockColumnSettings"]:
        if settings is None:
            return None
        if isinstance(settings, TableBlockColumnSettings):
            return settings
        if isinstance(settings, dict):
            return TableBlockColumnSettings(**settings)
        return None


class DataVisualizationAxisConfig(JsonObject):
    """Axis configuration for a bar, area, or line chart in a data visualization block."""

    attributes = {"categories", "x_label", "y_label"}
    category_max_length = 20
    label_max_length = 50

    def __init__(
        self,
        *,
        categories: Sequence[str],
        x_label: Optional[str] = None,
        y_label: Optional[str] = None,
        **others: dict,
    ):
        """X-axis categories and axis titles.

        https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block

        Args:
            categories (required): Category labels for the x-axis. Defines valid labels and their left-to-right
                display order. Each category label has a maximum of 20 characters.
            x_label: Descriptive title displayed below the x-axis (e.g., "Time of Day"). Maximum of 50 characters.
            y_label: Descriptive title displayed beside the y-axis (e.g., "Latency (ms)"). Maximum of 50 characters.
        """
        show_unknown_key_warning(self, others)
        self.categories = categories
        self.x_label = x_label
        self.y_label = y_label

    @JsonValidator(f"categories attribute cannot exceed {category_max_length} characters each")
    def _validate_categories_length(self):
        return all(len(c) <= self.category_max_length for c in self.categories)

    @JsonValidator(f"x_label attribute cannot exceed {label_max_length} characters")
    def _validate_x_label_length(self):
        return self.x_label is None or len(self.x_label) <= self.label_max_length

    @JsonValidator(f"y_label attribute cannot exceed {label_max_length} characters")
    def _validate_y_label_length(self):
        return self.y_label is None or len(self.y_label) <= self.label_max_length


class DataVisualizationChart(JsonObject):
    """Chart for a data visualization block."""

    attributes = {"type", "segments", "series", "axis_config"}
    valid_types = {"pie", "bar", "area", "line"}
    segments_max_length = 12
    series_max_length = 12

    def __init__(
        self,
        *,
        type: str,
        segments: Optional[Sequence[Union[Dict[str, Any], "DataVisualizationSegment"]]] = None,
        series: Optional[Sequence[Union[Dict[str, Any], "DataVisualizationSeries"]]] = None,
        axis_config: Optional[Union[Dict[str, Any], "DataVisualizationAxisConfig"]] = None,
        **others: dict,
    ):
        """The chart-specific payload. Must be one of the following: pie, bar, area, or line.

        https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block

        Args:
            type (required): The type of chart: pie, bar, area, or line.
            segments: Labeled slices that make up the pie. Min 1, max 12. Required for a pie chart.
            series: Series to plot as bar groups, filled areas, or lines. Min 1, max 12.
                Required for a bar, area, or line chart.
            axis_config: X-axis categories and axis titles. Required for a bar, area, or line chart.
        """
        show_unknown_key_warning(self, others)
        self.type = type
        self.segments = (
            [DataVisualizationSegment(**s) if isinstance(s, dict) else s for s in segments] if segments is not None else None
        )
        self.series = (
            [DataVisualizationSeries(**s) if isinstance(s, dict) else s for s in series] if series is not None else None
        )
        self.axis_config = DataVisualizationAxisConfig(**axis_config) if isinstance(axis_config, dict) else axis_config

    @JsonValidator("type must be a valid value (pie, bar, area, line)")
    def _validate_type(self):
        return self.type in self.valid_types

    @JsonValidator(f"a pie chart requires 1 to {segments_max_length} segments")
    def _validate_segments(self):
        if self.type != "pie":
            return True
        return self.segments is not None and 1 <= len(self.segments) <= self.segments_max_length

    @JsonValidator(f"a bar, area, or line chart requires 1 to {series_max_length} series")
    def _validate_series(self):
        if self.type == "pie":
            return True
        return self.series is not None and 1 <= len(self.series) <= self.series_max_length

    @JsonValidator("a bar, area, or line chart requires axis_config")
    def _validate_axis_config(self):
        return self.type == "pie" or self.axis_config is not None

    @JsonValidator("series names must be unique")
    def _validate_series_names_unique(self):
        names = [s.name for s in self.series or []]
        return len(names) == len(set(names))

    @JsonValidator("each series must have exactly one data point for every axis_config category")
    def _validate_series_labels_match_categories(self):
        if not self.series or self.axis_config is None:
            return True
        categories = list(self.axis_config.categories)
        return all(sorted(d.label for d in s.data) == sorted(categories) for s in self.series)


class DataVisualizationDataPoint(JsonObject):
    """Data point in a data series of a data visualization block."""

    attributes = {"label", "value"}
    label_max_length = 20

    def __init__(self, *, label: str, value: Union[int, float], **others: dict):
        """A single data point of a data series.

        https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block

        Args:
            label (required): The x-axis category this point belongs to. Must match one of the values in
                axis_config.categories. Maximum of 20 characters.
            value (required): Numeric y-axis value. Negative values are permitted.
        """
        show_unknown_key_warning(self, others)
        self.label = label
        self.value = value

    @JsonValidator("label attribute must be specified")
    def _validate_label(self):
        return bool(self.label)

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self):
        return self.label is None or len(self.label) <= self.label_max_length

    @JsonValidator("value attribute must be specified")
    def _validate_value_specified(self):
        return self.value is not None


class DataVisualizationSegment(JsonObject):
    """Segment of a pie chart in a data visualization block."""

    attributes = {"label", "value"}
    label_max_length = 20

    def __init__(self, *, label: str, value: Union[int, float], **others: dict):
        """A single labeled slice of a pie chart.

        https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block

        Args:
            label (required): Display name for this slice, shown in the legend and on hover. Maximum of 20 characters.
            value (required): Numeric weight of this slice. Must be greater than 0. Rendered percentage is the value
                divided by the sum of all segment values.
        """
        show_unknown_key_warning(self, others)
        self.label = label
        self.value = value

    @JsonValidator("label attribute must be specified")
    def _validate_label(self):
        return bool(self.label)

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self):
        return self.label is None or len(self.label) <= self.label_max_length

    @JsonValidator("value attribute must be specified")
    def _validate_value_specified(self):
        return self.value is not None

    @JsonValidator("value attribute must be greater than 0")
    def _validate_value(self):
        return self.value is None or self.value > 0


class DataVisualizationSeries(JsonObject):
    """Data series of a bar, area, or line chart in a data visualization block."""

    attributes = {"name", "data"}
    name_max_length = 20
    data_max_length = 20

    def __init__(
        self,
        *,
        name: str,
        data: Sequence[Union[Dict[str, Any], "DataVisualizationDataPoint"]],
        **others: dict,
    ):
        """A single data series of a bar, area, or line chart.

        https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block

        Args:
            name (required): Human-readable identifier displayed in the chart legend. Must be unique across all series
                in the same chart. Maximum 20 characters.
            data (required): Ordered data points. Min 1, max 20. Must contain exactly one entry for every label in
                axis_config.categories.
        """
        show_unknown_key_warning(self, others)
        self.name = name
        self.data = [DataVisualizationDataPoint(**d) if isinstance(d, dict) else d for d in data]

    @JsonValidator("name attribute must be specified")
    def _validate_name(self):
        return bool(self.name)

    @JsonValidator(f"name attribute cannot exceed {name_max_length} characters")
    def _validate_name_length(self):
        return self.name is None or len(self.name) <= self.name_max_length

    @JsonValidator(f"data attribute must have 1 to {data_max_length} data points")
    def _validate_data(self):
        return 1 <= len(self.data) <= self.data_max_length


class QuestionBlockAnswer(JsonObject):
    """The answer to a question that Slack records on a question block once a user submits."""

    attributes = {"question", "answer", "header", "selected_options", "other_text"}

    def __init__(
        self,
        *,
        question: Optional[str] = None,
        answer: Optional[str] = None,
        header: Optional[str] = None,
        selected_options: Optional[Sequence[str]] = None,
        other_text: Optional[str] = None,
        **others: dict,
    ):
        """An answer Slack records when a user submits a question block. Send it back unchanged.

        https://docs.slack.dev/reference/block-kit/blocks/question-block#after-submit

        Args:
            question (required): The text of the question this answers.
            answer (required): The user's answer: the chosen option's label, the chosen labels joined with a comma and
                a space, or Other: followed by the user's text. A skipped question has an empty string.
            header: The header of the question this answers.
            selected_options: The label of each chosen option.
            other_text: The answer the user typed in the Other option.
        """
        show_unknown_key_warning(self, others)
        self.question = question
        self.answer = answer
        self.header = header
        self.selected_options = selected_options
        self.other_text = other_text

    def to_dict(self, *args) -> Dict[str, Any]:
        self.validate_json()
        json = {key: getattr(self, key) for key in sorted(self.attributes) if getattr(self, key) is not None}
        if self.selected_options is not None:
            json["selected_options"] = list(self.selected_options)
        return json


class QuestionBlockOption(JsonObject):
    """A choice for a question in a question block."""

    attributes = {"label", "description", "preview"}
    label_max_length = 75
    description_max_length = 200
    preview_max_length = 2000

    def __init__(
        self,
        *,
        label: str,
        description: Optional[str] = None,
        preview: Optional[str] = None,
        **others: dict,
    ):
        """A choice the user can select for a question.

        https://docs.slack.dev/reference/block-kit/blocks/question-block#option-fields

        Args:
            label (required): The text of the option, up to 75 characters.
            description: A second line of text under the label that explains the option, up to 200 characters.
            preview: Text shown in a code-style panel under the option while selected, such as a snippet of the
                change, up to 2000 characters.
        """
        show_unknown_key_warning(self, others)
        self.label = label
        self.description = description
        self.preview = preview

    @JsonValidator("label attribute must be specified")
    def _validate_label(self):
        return bool(self.label)

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self):
        return self.label is None or len(self.label) <= self.label_max_length

    @JsonValidator(f"description attribute cannot exceed {description_max_length} characters")
    def _validate_description_length(self):
        return self.description is None or len(self.description) <= self.description_max_length

    @JsonValidator(f"preview attribute cannot exceed {preview_max_length} characters")
    def _validate_preview_length(self):
        return self.preview is None or len(self.preview) <= self.preview_max_length


class QuestionBlockQuestion(JsonObject):
    """A multiple-choice question in a question block."""

    attributes = {"question", "header", "options", "multi_select"}
    question_max_length = 500
    header_max_length = 30
    options_min_length = 2
    options_max_length = 10

    def __init__(
        self,
        *,
        question: str,
        header: str,
        options: Sequence[Union[Dict[str, Any], "QuestionBlockOption"]],
        multi_select: Optional[bool] = None,
        **others: dict,
    ):
        """A question the user answers in a question block.

        https://docs.slack.dev/reference/block-kit/blocks/question-block#question-fields

        Args:
            question (required): The question to ask, up to 500 characters. Each question must be unique within the
                block, since your app receives the answers keyed by question text.
            header (required): A short label shown above the question, up to 30 characters, e.g., Environment. Each
                header must be unique within the block.
            options (required): An array of 2-10 options. Each option's label must be unique within the question. The
                user can also type their own answer in an Other option that's added to every question.
            multi_select: Whether the user can choose more than one option. Defaults to false.
        """
        show_unknown_key_warning(self, others)
        self.question = question
        self.header = header
        self.options = [QuestionBlockOption(**o) if isinstance(o, dict) else o for o in options]
        self.multi_select = multi_select

    @JsonValidator("question attribute must be specified")
    def _validate_question(self):
        return bool(self.question)

    @JsonValidator(f"question attribute cannot exceed {question_max_length} characters")
    def _validate_question_length(self):
        return self.question is None or len(self.question) <= self.question_max_length

    @JsonValidator("header attribute must be specified")
    def _validate_header(self):
        return bool(self.header)

    @JsonValidator(f"header attribute cannot exceed {header_max_length} characters")
    def _validate_header_length(self):
        return self.header is None or len(self.header) <= self.header_max_length

    @JsonValidator(f"options attribute must have {options_min_length} to {options_max_length} options")
    def _validate_options(self):
        return self.options_min_length <= len(self.options) <= self.options_max_length


class Option(JsonObject):
    """Option object used in dialogs, legacy message actions (interactivity in attachments), and blocks.

    JSON must be retrieved with an explicit option_type - the Slack API has
    different required formats in different situations
    """

    attributes: Set[str] = set()
    logger = logging.getLogger(__name__)

    label_max_length = 75
    value_max_length = 150

    def __init__(
        self,
        *,
        value: str,
        label: Optional[str] = None,
        text: Optional[Union[str, Dict[str, Any], TextObject]] = None,  # Block Kit
        description: Optional[Union[str, Dict[str, Any], TextObject]] = None,
        url: Optional[str] = None,
        **others: Dict[str, Any],
    ):
        """An object that represents a single selectable item in a block or dialog element.

        Usable in a block element (SelectElement, OverflowMenuElement) or a dialog element
        (StaticDialogSelectElement).

        Blocks:
        https://docs.slack.dev/reference/block-kit/composition-objects/option-object

        Dialogs:
        https://docs.slack.dev/legacy/legacy-dialogs/#select_elements

        Legacy interactive attachments:
        https://docs.slack.dev/legacy/legacy-messaging/legacy-interactive-message-field-guide/#option_fields

        Args:
            label: A short, user-facing string to label this option to users.
                Cannot exceed 75 characters.
            value: A short string that identifies this particular option to your
                application. It will be part of the payload when this option is selected
                . Cannot exceed 150 characters.
            description: A user-facing string that provides more details about
                this option. Only supported in legacy message actions, not in blocks or
                dialogs.
        """
        if text:
            # For better compatibility with Block Kit ("mrkdwn" does not work for it),
            # we've changed the default text object type to plain_text since version 3.10.0
            self._text: Optional[TextObject] = TextObject.parse(
                text=text,  # "text" here can be either a str or a TextObject
                default_type=PlainTextObject.type,
            )
            self._label: Optional[str] = None
        else:
            self._text = None
            self._label = label

        # for backward-compatibility with version 2.0-2.5, the following fields return str values
        self.text: Optional[str] = self._text.text if self._text else None
        self.label: Optional[str] = self._label

        self.value: str = value

        # for backward-compatibility with version 2.0-2.5, the following fields return str values
        if isinstance(description, str):
            self.description = description
            self._block_description = PlainTextObject.from_str(description)
        elif isinstance(description, dict):
            self.description = description["text"]
            self._block_description = TextObject.parse(description)  # type: ignore[assignment]
        elif isinstance(description, TextObject):
            self.description = description.text
            self._block_description = description  # type: ignore[assignment]
        else:
            self.description = None  # type: ignore[assignment]
            self._block_description = None  # type: ignore[assignment]

        # A URL to load in the user's browser when the option is clicked.
        # The url attribute is only available in overflow menus.
        # Maximum length for this field is 3000 characters.
        # If you're using url, you'll still receive an interaction payload
        # and will need to send an acknowledgement response.
        self.url: Optional[str] = url
        show_unknown_key_warning(self, others)

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self) -> bool:
        return self._label is None or len(self._label) <= self.label_max_length

    @JsonValidator(f"text attribute cannot exceed {label_max_length} characters")
    def _validate_text_length(self) -> bool:
        return self._text is None or self._text.text is None or len(self._text.text) <= self.label_max_length

    @JsonValidator(f"value attribute cannot exceed {value_max_length} characters")
    def _validate_value_length(self) -> bool:
        return len(self.value) <= self.value_max_length

    @classmethod
    def parse_all(cls, options: Optional[Sequence[Union[Dict[str, Any], "Option"]]]) -> Optional[List["Option"]]:
        if options is None:
            return None
        option_objects: List[Option] = []
        for o in options:
            if isinstance(o, dict):
                d = copy.copy(o)
                option_objects.append(Option(**d))
            elif isinstance(o, Option):
                option_objects.append(o)
            else:
                cls.logger.warning(f"Unknown option object detected and skipped ({o})")
        return option_objects

    def to_dict(self, option_type: str = "block") -> Dict[str, Any]:
        """Different parent classes must call this with a valid value from OptionTypes.

        It must be either "dialog", "action", or "block", so that JSON is returned in the
        correct shape.
        """
        self.validate_json()
        if option_type == "dialog":
            return {"label": self.label, "value": self.value}
        elif option_type == "action" or option_type == "attachment":
            # "action" can be confusing but it means a legacy message action in attachments
            # we don't remove the type name for backward compatibility though
            json: Dict[str, Any] = {"text": self.label, "value": self.value}
            if self.description is not None:
                json["description"] = self.description
            return json
        else:  # if option_type == "block"; this should be the most common case
            text: TextObject = self._text or PlainTextObject.from_str(self.label)  # type: ignore[arg-type]
            json = {
                "text": text.to_dict(),
                "value": self.value,
            }
            if self._block_description:
                json["description"] = self._block_description.to_dict()
            if self.url:
                json["url"] = self.url
            return json

    @staticmethod
    def from_single_value(value_and_label: str):
        """Creates a simple Option instance with the same value and label."""
        return Option(value=value_and_label, label=value_and_label)


class OptionGroup(JsonObject):
    """JSON must be retrieved with an explicit option_type.

    The Slack API has different required formats in different situations.
    """

    attributes: Set[str] = set()
    label_max_length = 75
    options_max_length = 100
    logger = logging.getLogger(__name__)

    def __init__(
        self,
        *,
        label: Optional[Union[str, Dict[str, Any], TextObject]] = None,
        options: Sequence[Union[Dict[str, Any], Option]],
        **others: Dict[str, Any],
    ):
        """Create a group of Option objects.

        Pass in a label (that will be part of the UI) and a list of Option objects.

        Blocks:
        https://docs.slack.dev/reference/block-kit/composition-objects/option-group-object

        Dialogs:
        https://docs.slack.dev/legacy/legacy-dialogs/#select_elements

        Legacy interactive attachments:
        https://docs.slack.dev/legacy/legacy-messaging/legacy-interactive-message-field-guide/#option_groups

        Args:
            label: Text to display at the top of this group of options.
            options: A list of no more than 100 Option objects.
        """  # noqa prevent flake8 blowing up on the long URL
        # default_type=PlainTextObject.type is for backward-compatibility
        self._label: Optional[TextObject] = TextObject.parse(label, default_type=PlainTextObject.type)
        self.label: Optional[str] = self._label.text if self._label else None
        self.options = Option.parse_all(options)  # compatible with version 2.5
        show_unknown_key_warning(self, others)

    @JsonValidator(f"label attribute cannot exceed {label_max_length} characters")
    def _validate_label_length(self):
        return self.label is None or len(self.label) <= self.label_max_length

    @JsonValidator(f"options attribute cannot exceed {options_max_length} elements")
    def _validate_options_length(self):
        return self.options is None or len(self.options) <= self.options_max_length

    @classmethod
    def parse_all(
        cls, option_groups: Optional[Sequence[Union[Dict[str, Any], "OptionGroup"]]]
    ) -> Optional[List["OptionGroup"]]:
        if option_groups is None:
            return None
        option_group_objects = []
        for o in option_groups:
            if isinstance(o, dict):
                d = copy.copy(o)
                option_group_objects.append(OptionGroup(**d))
            elif isinstance(o, OptionGroup):
                option_group_objects.append(o)
            else:
                cls.logger.warning(f"Unknown option group object detected and skipped ({o})")
        return option_group_objects

    def to_dict(self, option_type: str = "block") -> Dict[str, Any]:
        self.validate_json()
        dict_options = [o.to_dict(option_type) for o in self.options]  # type: ignore[union-attr]
        if option_type == "dialog":
            return {
                "label": self.label,
                "options": dict_options,
            }
        elif option_type == "action":
            return {
                "text": self.label,
                "options": dict_options,
            }
        else:  # if option_type == "block"; this should be the most common case
            dict_label: Dict[str, Any] = self._label.to_dict()  # type: ignore[union-attr]
            return {
                "label": dict_label,
                "options": dict_options,
            }


class ConfirmObject(JsonObject):
    attributes: Set[str] = set()

    title_max_length = 100
    text_max_length = 300
    confirm_max_length = 30
    deny_max_length = 30

    @classmethod
    def parse(cls, confirm: Optional[Union["ConfirmObject", Dict[str, Any]]]):
        if confirm:
            if isinstance(confirm, ConfirmObject):
                return confirm
            elif isinstance(confirm, dict):
                return ConfirmObject(**confirm)
            else:
                # Not yet implemented: show some warning here
                return None
        return None

    def __init__(
        self,
        *,
        title: Union[str, Dict[str, Any], PlainTextObject],
        text: Union[str, Dict[str, Any], TextObject],
        confirm: Union[str, Dict[str, Any], PlainTextObject] = "Yes",
        deny: Union[str, Dict[str, Any], PlainTextObject] = "No",
        style: Optional[str] = None,
    ):
        """An object that defines a dialog that provides a confirmation step to any interactive element.

        This dialog will ask the user to confirm their action by
        offering a confirm and deny button.
        https://docs.slack.dev/reference/block-kit/composition-objects/confirmation-dialog-object/
        """
        self._title = TextObject.parse(title, default_type=PlainTextObject.type)
        self._text = TextObject.parse(text, default_type=MarkdownTextObject.type)
        self._confirm = TextObject.parse(confirm, default_type=PlainTextObject.type)
        self._deny = TextObject.parse(deny, default_type=PlainTextObject.type)
        self._style = style

        # for backward-compatibility with version 2.0-2.5, the following fields return str values
        self.title = self._title.text if self._title else None
        self.text = self._text.text if self._text else None
        self.confirm = self._confirm.text if self._confirm else None
        self.deny = self._deny.text if self._deny else None
        self.style = self._style

    @JsonValidator(f"title attribute cannot exceed {title_max_length} characters")
    def title_length(self) -> bool:
        return self._title is None or len(self._title.text) <= self.title_max_length

    @JsonValidator(f"text attribute cannot exceed {text_max_length} characters")
    def text_length(self) -> bool:
        return self._text is None or len(self._text.text) <= self.text_max_length

    @JsonValidator(f"confirm attribute cannot exceed {confirm_max_length} characters")
    def confirm_length(self) -> bool:
        return self._confirm is None or len(self._confirm.text) <= self.confirm_max_length

    @JsonValidator(f"deny attribute cannot exceed {deny_max_length} characters")
    def deny_length(self) -> bool:
        return self._deny is None or len(self._deny.text) <= self.deny_max_length

    @JsonValidator('style for confirm must be either "primary" or "danger"')
    def _validate_confirm_style(self) -> bool:
        return self._style is None or self._style in ["primary", "danger"]

    def to_dict(self, option_type: str = "block") -> Dict[str, Any]:
        if option_type == "action":
            # deliberately skipping JSON validators here - can't find documentation
            # on actual limits here
            json: Dict[str, Union[str, dict]] = {
                "ok_text": self._confirm.text if self._confirm and self._confirm.text != "Yes" else "Okay",
                "dismiss_text": self._deny.text if self._deny and self._deny.text != "No" else "Cancel",
            }
            if self._title:
                json["title"] = self._title.text
            if self._text:
                json["text"] = self._text.text
            return json

        else:
            self.validate_json()
            json = {}
            if self._title:
                json["title"] = self._title.to_dict()
            if self._text:
                json["text"] = self._text.to_dict()
            if self._confirm:
                json["confirm"] = self._confirm.to_dict()
            if self._deny:
                json["deny"] = self._deny.to_dict()
            if self._style:
                json["style"] = self._style
            return json


class DispatchActionConfig(JsonObject):
    attributes = {"trigger_actions_on"}

    @classmethod
    def parse(cls, config: Optional[Union["DispatchActionConfig", Dict[str, Any]]]):
        if config:
            if isinstance(config, DispatchActionConfig):
                return config
            elif isinstance(config, dict):
                return DispatchActionConfig(**config)
            else:
                # Not yet implemented: show some warning here
                return None
        return None

    def __init__(
        self,
        *,
        trigger_actions_on: Optional[List[Any]] = None,
    ):
        """Determines when a plain-text input element will return a block_actions interaction payload.

        https://docs.slack.dev/reference/block-kit/composition-objects/dispatch-action-configuration-object
        """
        self._trigger_actions_on = trigger_actions_on or []

    def to_dict(self) -> Dict[str, Any]:
        self.validate_json()
        json = {}
        if self._trigger_actions_on:
            json["trigger_actions_on"] = self._trigger_actions_on
        return json


class FeedbackButtonObject(JsonObject):
    attributes: Set[str] = set()

    text_max_length = 75
    value_max_length = 2000

    @classmethod
    def parse(cls, feedback_button: Optional[Union["FeedbackButtonObject", Dict[str, Any]]]):
        if feedback_button:
            if isinstance(feedback_button, FeedbackButtonObject):
                return feedback_button
            elif isinstance(feedback_button, dict):
                return FeedbackButtonObject(**feedback_button)
            else:
                # Not yet implemented: show some warning here
                return None
        return None

    def __init__(
        self,
        *,
        text: Union[str, Dict[str, Any], PlainTextObject],
        accessibility_label: Optional[str] = None,
        value: str,
        **others: Dict[str, Any],
    ):
        """A feedback button element object for either positive or negative feedback.

        https://docs.slack.dev/reference/block-kit/block-elements/feedback-buttons-element#button-object-fields

        Args:
            text (required): An object containing some text. Maximum length for this field is 75 characters.
            accessibility_label: A label for longer descriptive text about a button element. This label will be read out by
                screen readers instead of the button `text` object.
            value (required): The button value. Maximum length for this field is 2000 characters.
        """
        self._text: Optional[TextObject] = PlainTextObject.parse(text, default_type=PlainTextObject.type)
        self._accessibility_label: Optional[str] = accessibility_label
        self._value: Optional[str] = value
        show_unknown_key_warning(self, others)

    @JsonValidator(f"text attribute cannot exceed {text_max_length} characters")
    def text_length(self) -> bool:
        return self._text is None or len(self._text.text) <= self.text_max_length

    @JsonValidator(f"value attribute cannot exceed {value_max_length} characters")
    def value_length(self) -> bool:
        return self._value is None or len(self._value) <= self.value_max_length

    def to_dict(self) -> Dict[str, Any]:
        self.validate_json()
        json: Dict[str, Union[str, dict]] = {}
        if self._text:
            json["text"] = self._text.to_dict()
        if self._accessibility_label:
            json["accessibility_label"] = self._accessibility_label
        if self._value:
            json["value"] = self._value
        return json


class WorkflowTrigger(JsonObject):
    attributes = {"trigger"}

    def __init__(self, *, url: str, customizable_input_parameters: Optional[List[Dict[str, str]]] = None):
        self._url = url
        self._customizable_input_parameters = customizable_input_parameters

    def to_dict(self) -> Dict[str, Any]:
        self.validate_json()
        json = {"url": self._url}
        if self._customizable_input_parameters is not None:
            json.update({"customizable_input_parameters": self._customizable_input_parameters})  # type: ignore[dict-item]
        return json


class Workflow(JsonObject):
    attributes = {"trigger"}

    def __init__(
        self,
        *,
        trigger: Union[WorkflowTrigger, dict],
    ):
        self._trigger = trigger

    def to_dict(self) -> Dict[str, Any]:
        self.validate_json()
        json = {}
        if isinstance(self._trigger, WorkflowTrigger):
            json["trigger"] = self._trigger.to_dict()
        else:
            json["trigger"] = self._trigger
        return json


class SlackFile(JsonObject):
    attributes = {"id", "url"}

    def __init__(
        self,
        *,
        id: Optional[str] = None,
        url: Optional[str] = None,
    ):
        """An object containing Slack file information to be used in an image block or image element.

        https://docs.slack.dev/reference/block-kit/composition-objects/slack-file-object

        Args:
            id: Slack ID of the file.
            url: This URL can be the url_private or the permalink of the Slack file.
        """
        self._id = id
        self._url = url

    def to_dict(self) -> Dict[str, Any]:
        self.validate_json()
        json = {}
        if self._id is not None:
            json["id"] = self._id
        if self._url is not None:
            json["url"] = self._url
        return json


class SlackIconObject(JsonObject):
    """icon typed object."""

    type = "icon"
    attributes = {"name", "type"}

    def __init__(self, *, name: str, **others: dict):
        """Defines an object containing Slack icon information to be used in a card block or task card block.

        https://docs.slack.dev/reference/block-kit/composition-objects/slack-icon-object

        Args:
            name (required): One of the following: archive, book, bookmark, bot, bug, calendar, call, caret-left,
                caret-right, check, clipboard, code, comment, compass, copy, cube, download, edit, email, eye-closed,
                eye-open, file, flag, folder, gear, globe, heart, help, image, info, key, lightbulb, link, map, mobile,
                new-window, pin, plus, refine, refresh, rocket, save, screen, share, sparkle, star, star-filled, tag,
                thumbs-down, thumbs-up, trash, upload, user, warning
        """
        show_unknown_key_warning(self, others)
        self.name = name

    @JsonValidator("name attribute must be specified")
    def _validate_name(self):
        return bool(self.name)
