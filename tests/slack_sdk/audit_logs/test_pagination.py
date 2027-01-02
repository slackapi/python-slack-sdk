import json
import unittest
from typing import Dict, List, Optional

from slack_sdk.audit_logs import AuditLogsClientPaginator, AuditLogsResponse


def _logs_response(entry_ids: List[str], next_cursor: Optional[str] = None) -> AuditLogsResponse:
    body: Dict = {"entries": [{"id": entry_id} for entry_id in entry_ids]}
    if next_cursor is not None:
        body["response_metadata"] = {"next_cursor": next_cursor}
    return AuditLogsResponse(
        url="https://api.slack.com/audit/v1/logs",
        status_code=200,
        raw_body=json.dumps(body),
        headers={},
    )


class FakeAuditLogsClient:
    def __init__(self, pages: Dict[Optional[str], AuditLogsResponse]):
        self.pages = pages
        self.calls = []

    def logs(self, **kwargs) -> AuditLogsResponse:
        self.calls.append(kwargs)
        return self.pages[kwargs["cursor"]]


class TestAuditLogsClientPaginator(unittest.TestCase):
    def test_logs_iterates_all_pages(self):
        client = FakeAuditLogsClient(
            pages={
                None: _logs_response(["111", "222"], next_cursor="cursor-2"),
                "cursor-2": _logs_response(["333"], next_cursor="cursor-3"),
                "cursor-3": _logs_response(["444"]),
            }
        )
        paginator = AuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.logs(action="user_login", limit=2))

        self.assertEqual(
            [entry["id"] for page in pages for entry in page.body["entries"]],
            ["111", "222", "333", "444"],
        )
        self.assertEqual([call["cursor"] for call in client.calls], [None, "cursor-2", "cursor-3"])
        self.assertEqual([call["action"] for call in client.calls], ["user_login"] * 3)
        self.assertEqual([call["limit"] for call in client.calls], [2] * 3)

    def test_logs_stops_when_next_cursor_is_empty(self):
        client = FakeAuditLogsClient(pages={None: _logs_response(["111"], next_cursor="")})
        paginator = AuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.logs(limit=1))

        self.assertEqual(len(pages), 1)
        self.assertEqual(len(client.calls), 1)

    def test_logs_stops_when_next_cursor_repeats(self):
        client = FakeAuditLogsClient(
            pages={
                None: _logs_response(["111"], next_cursor="cursor-2"),
                "cursor-2": _logs_response(["222"], next_cursor="cursor-2"),
            }
        )
        paginator = AuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.logs(limit=1))

        self.assertEqual(len(pages), 2)
        self.assertEqual([call["cursor"] for call in client.calls], [None, "cursor-2"])

    def test_logs_stops_after_an_error_response(self):
        error_response = AuditLogsResponse(
            url="https://api.slack.com/audit/v1/logs",
            status_code=401,
            raw_body=json.dumps({"ok": False, "error": "invalid_auth"}),
            headers={},
        )
        client = FakeAuditLogsClient(pages={None: error_response})
        paginator = AuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.logs(limit=1))

        self.assertEqual(pages, [error_response])
        self.assertEqual(len(client.calls), 1)

    def test_logs_respects_the_initial_cursor(self):
        client = FakeAuditLogsClient(
            pages={
                "cursor-2": _logs_response(["333"], next_cursor="cursor-3"),
                "cursor-3": _logs_response(["444"]),
            }
        )
        paginator = AuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.logs(limit=1, cursor="cursor-2"))

        self.assertEqual(len(pages), 2)
        self.assertEqual([call["cursor"] for call in client.calls], ["cursor-2", "cursor-3"])

    def test_logs_treats_a_cursor_in_additional_query_params_as_the_initial_cursor(self):
        client = FakeAuditLogsClient(
            pages={
                "cursor-2": _logs_response(["333"], next_cursor="cursor-3"),
                "cursor-3": _logs_response(["444"]),
            }
        )
        paginator = AuditLogsClientPaginator(client)  # type: ignore[arg-type]
        additional_query_params = {"cursor": "cursor-2", "foo": "bar"}

        pages = list(paginator.logs(limit=1, additional_query_params=additional_query_params))

        self.assertEqual(len(pages), 2)
        self.assertEqual([call["cursor"] for call in client.calls], ["cursor-2", "cursor-3"])
        self.assertEqual(
            [call["additional_query_params"] for call in client.calls],
            [{"foo": "bar"}, {"foo": "bar"}],
        )
        # The caller's dict is not mutated.
        self.assertEqual(additional_query_params, {"cursor": "cursor-2", "foo": "bar"})
