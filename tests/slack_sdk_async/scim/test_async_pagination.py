import unittest
from typing import Dict, Optional

from slack_sdk.scim.async_client import AsyncSCIMClientPaginator
from tests.helpers import async_test
from tests.slack_sdk.scim.test_pagination import _search_groups_response, _search_users_response


class FakeAsyncSCIMClient:
    def __init__(self, user_pages=None, group_pages=None):
        self.user_pages = user_pages or {}
        self.group_pages = group_pages or {}
        self.user_calls = []
        self.group_calls = []

    async def search_users(self, *, count: int, start_index: int, filter: Optional[str] = None):
        self.user_calls.append({"count": count, "start_index": start_index, "filter": filter})
        return self.user_pages[start_index]

    async def search_groups(self, *, count: int, start_index: int, filter: Optional[str] = None):
        self.group_calls.append({"count": count, "start_index": start_index, "filter": filter})
        return self.group_pages[start_index]


class TestAsyncSCIMClientPaginator(unittest.TestCase):
    @async_test
    async def test_search_users_iterates_all_pages(self):
        client = FakeAsyncSCIMClient(
            user_pages={
                1: _search_users_response(["W111", "W222"], total_results=3, start_index=1),
                3: _search_users_response(["W333"], total_results=3, start_index=3),
            }
        )
        paginator = AsyncSCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = [page async for page in paginator.search_users(count=2)]

        self.assertEqual([user.id for page in pages for user in page.users], ["W111", "W222", "W333"])
        self.assertEqual([call["start_index"] for call in client.user_calls], [1, 3])

    @async_test
    async def test_search_groups_iterates_all_pages(self):
        client = FakeAsyncSCIMClient(
            group_pages={
                1: _search_groups_response(["S111"], total_results=2, start_index=1),
                2: _search_groups_response(["S222"], total_results=2, start_index=2),
            }
        )
        paginator = AsyncSCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = [page async for page in paginator.search_groups(count=1)]

        self.assertEqual([group.id for page in pages for group in page.groups], ["S111", "S222"])
        self.assertEqual([call["start_index"] for call in client.group_calls], [1, 2])

    def test_invalid_pagination_arguments_raise_before_any_request(self):
        client = FakeAsyncSCIMClient()
        paginator = AsyncSCIMClientPaginator(client)  # type: ignore[arg-type]

        with self.assertRaises(ValueError):
            paginator.search_users(count=0)
        with self.assertRaises(ValueError):
            paginator.search_groups(start_index=0)
        self.assertEqual(client.user_calls, [])
        self.assertEqual(client.group_calls, [])
