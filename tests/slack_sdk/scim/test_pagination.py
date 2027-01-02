import json
import unittest
from typing import Dict, List, Optional

from slack_sdk.scim import SCIMClientPaginator, SCIMResponse, SearchGroupsResponse, SearchUsersResponse


def _search_users_response(user_ids: List[str], total_results: Optional[int], start_index: int) -> SearchUsersResponse:
    body = {
        "itemsPerPage": len(user_ids),
        "startIndex": start_index,
        "schemas": ["urn:scim:schemas:core:1.0"],
        "Resources": [{"id": user_id, "userName": user_id.lower()} for user_id in user_ids],
    }
    if total_results is not None:
        body["totalResults"] = total_results
    return SearchUsersResponse(
        SCIMResponse(
            url="https://api.slack.com/scim/v1/Users",
            status_code=200,
            raw_body=json.dumps(body),
            headers={},
        )
    )


def _search_groups_response(group_ids: List[str], total_results: int, start_index: int) -> SearchGroupsResponse:
    body = {
        "totalResults": total_results,
        "itemsPerPage": len(group_ids),
        "startIndex": start_index,
        "schemas": ["urn:scim:schemas:core:1.0"],
        "Resources": [{"id": group_id, "displayName": group_id.lower()} for group_id in group_ids],
    }
    return SearchGroupsResponse(
        SCIMResponse(
            url="https://api.slack.com/scim/v1/Groups",
            status_code=200,
            raw_body=json.dumps(body),
            headers={},
        )
    )


class FakeSCIMClient:
    def __init__(self, user_pages: Optional[Dict[int, SearchUsersResponse]] = None, group_pages=None):
        self.user_pages = user_pages or {}
        self.group_pages = group_pages or {}
        self.user_calls = []
        self.group_calls = []

    def search_users(self, *, count: int, start_index: int, filter: Optional[str] = None) -> SearchUsersResponse:
        self.user_calls.append({"count": count, "start_index": start_index, "filter": filter})
        return self.user_pages[start_index]

    def search_groups(self, *, count: int, start_index: int, filter: Optional[str] = None) -> SearchGroupsResponse:
        self.group_calls.append({"count": count, "start_index": start_index, "filter": filter})
        return self.group_pages[start_index]


class TestSCIMClientPaginator(unittest.TestCase):
    def test_search_users_iterates_all_pages(self):
        client = FakeSCIMClient(
            user_pages={
                1: _search_users_response(["W111", "W222"], total_results=5, start_index=1),
                3: _search_users_response(["W333", "W444"], total_results=5, start_index=3),
                5: _search_users_response(["W555"], total_results=5, start_index=5),
            }
        )
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=2, filter='userName Eq "Carly"'))

        self.assertEqual([user.id for page in pages for user in page.users], ["W111", "W222", "W333", "W444", "W555"])
        self.assertEqual(
            client.user_calls,
            [
                {"count": 2, "start_index": 1, "filter": 'userName Eq "Carly"'},
                {"count": 2, "start_index": 3, "filter": 'userName Eq "Carly"'},
                {"count": 2, "start_index": 5, "filter": 'userName Eq "Carly"'},
            ],
        )

    def test_search_users_stops_at_total_results_on_a_full_page(self):
        client = FakeSCIMClient(
            user_pages={
                1: _search_users_response(["W111", "W222"], total_results=4, start_index=1),
                3: _search_users_response(["W333", "W444"], total_results=4, start_index=3),
            }
        )
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=2))

        self.assertEqual(len(pages), 2)
        self.assertEqual([call["start_index"] for call in client.user_calls], [1, 3])

    def test_search_users_continues_past_a_short_page_when_total_results_is_known(self):
        # The server may return fewer resources than requested per page.
        client = FakeSCIMClient(
            user_pages={
                1: _search_users_response(["W111"], total_results=2, start_index=1),
                2: _search_users_response(["W222"], total_results=2, start_index=2),
            }
        )
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=100))

        self.assertEqual([user.id for page in pages for user in page.users], ["W111", "W222"])

    def test_search_users_stops_after_a_short_page_without_total_results(self):
        client = FakeSCIMClient(
            user_pages={
                1: _search_users_response(["W111", "W222"], total_results=None, start_index=1),
                3: _search_users_response(["W333"], total_results=None, start_index=3),
            }
        )
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=2))

        self.assertEqual(len(pages), 2)
        self.assertEqual([call["start_index"] for call in client.user_calls], [1, 3])

    def test_search_users_yields_an_empty_first_page_and_stops(self):
        client = FakeSCIMClient(user_pages={1: _search_users_response([], total_results=0, start_index=1)})
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=2))

        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0].users, [])
        self.assertEqual(len(client.user_calls), 1)

    def test_search_users_stops_after_an_error_response(self):
        error_response = SearchUsersResponse(
            SCIMResponse(
                url="https://api.slack.com/scim/v1/Users",
                status_code=401,
                raw_body=json.dumps({"Errors": {"code": 401, "description": "invalid_auth"}}),
                headers={},
            )
        )
        client = FakeSCIMClient(user_pages={1: error_response})
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=2))

        self.assertEqual(pages, [error_response])
        self.assertEqual(len(client.user_calls), 1)

    def test_search_users_respects_the_initial_start_index(self):
        client = FakeSCIMClient(
            user_pages={
                3: _search_users_response(["W333", "W444"], total_results=5, start_index=3),
                5: _search_users_response(["W555"], total_results=5, start_index=5),
            }
        )
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_users(count=2, start_index=3))

        self.assertEqual([user.id for page in pages for user in page.users], ["W333", "W444", "W555"])
        self.assertEqual([call["start_index"] for call in client.user_calls], [3, 5])

    def test_search_groups_iterates_all_pages(self):
        client = FakeSCIMClient(
            group_pages={
                1: _search_groups_response(["S111", "S222"], total_results=3, start_index=1),
                3: _search_groups_response(["S333"], total_results=3, start_index=3),
            }
        )
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        pages = list(paginator.search_groups(count=2))

        self.assertEqual([group.id for page in pages for group in page.groups], ["S111", "S222", "S333"])
        self.assertEqual([call["start_index"] for call in client.group_calls], [1, 3])

    def test_invalid_pagination_arguments_raise_before_any_request(self):
        client = FakeSCIMClient()
        paginator = SCIMClientPaginator(client)  # type: ignore[arg-type]

        with self.assertRaises(ValueError):
            paginator.search_users(count=0)
        with self.assertRaises(ValueError):
            paginator.search_users(start_index=0)
        with self.assertRaises(ValueError):
            paginator.search_groups(count=-1)
        self.assertEqual(client.user_calls, [])
        self.assertEqual(client.group_calls, [])
