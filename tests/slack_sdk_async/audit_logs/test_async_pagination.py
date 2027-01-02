import unittest
from typing import Dict, Optional

from slack_sdk.audit_logs.async_client import AsyncAuditLogsClientPaginator
from tests.helpers import async_test
from tests.slack_sdk.audit_logs.test_pagination import _logs_response


class FakeAsyncAuditLogsClient:
    def __init__(self, pages: Dict[Optional[str], object]):
        self.pages = pages
        self.calls = []

    async def logs(self, **kwargs):
        self.calls.append(kwargs)
        return self.pages[kwargs["cursor"]]


class TestAsyncAuditLogsClientPaginator(unittest.TestCase):
    @async_test
    async def test_logs_iterates_all_pages(self):
        client = FakeAsyncAuditLogsClient(
            pages={
                None: _logs_response(["111", "222"], next_cursor="cursor-2"),
                "cursor-2": _logs_response(["333"]),
            }
        )
        paginator = AsyncAuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = [page async for page in paginator.logs(action="user_login", limit=2)]

        self.assertEqual(
            [entry["id"] for page in pages for entry in page.body["entries"]],
            ["111", "222", "333"],
        )
        self.assertEqual([call["cursor"] for call in client.calls], [None, "cursor-2"])

    @async_test
    async def test_logs_stops_when_next_cursor_repeats(self):
        client = FakeAsyncAuditLogsClient(
            pages={
                None: _logs_response(["111"], next_cursor="cursor-2"),
                "cursor-2": _logs_response(["222"], next_cursor="cursor-2"),
            }
        )
        paginator = AsyncAuditLogsClientPaginator(client)  # type: ignore[arg-type]

        pages = [page async for page in paginator.logs(limit=1)]

        self.assertEqual(len(pages), 2)
        self.assertEqual([call["cursor"] for call in client.calls], [None, "cursor-2"])
