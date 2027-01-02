"""Pagination helpers for the SCIM API client.

Refer to https://docs.slack.dev/tools/python-slack-sdk/scim for details.
"""

from typing import TYPE_CHECKING, AsyncIterator, Iterator, Optional, Union

from .response import SearchGroupsResponse, SearchUsersResponse

if TYPE_CHECKING:
    from .async_client import AsyncSCIMClient
    from .client import SCIMClient

SearchResponse = Union[SearchUsersResponse, SearchGroupsResponse]


def _validate_pagination_args(count: int, start_index: int) -> None:
    if count < 1:
        raise ValueError("count must be a positive integer")
    if start_index < 1:
        raise ValueError("start_index must be a positive integer")


def _next_start_index(response: SearchResponse, *, count: int, start_index: int) -> Optional[int]:
    """Return the start index of the next page, or None if there is none.

    The SCIM search response carries ``totalResults`` and ``Resources``.
    Iteration stops after yielding a page that has no resources (which also
    covers error responses), once the next start index would pass
    ``totalResults``, or — when the total is not reported — after a short
    page with fewer resources than requested.
    """
    body = response.body
    if not isinstance(body, dict):
        return None
    resources = body.get("Resources")
    if not isinstance(resources, list) or len(resources) == 0:
        return None
    next_start_index = start_index + len(resources)
    total_results = body.get("totalResults")
    if isinstance(total_results, int) and not isinstance(total_results, bool):
        return next_start_index if next_start_index <= total_results else None
    return next_start_index if len(resources) >= count else None


class SCIMClientPaginator:
    """Iterates over all pages of SCIM search results.

    This is a wrapper around `SCIMClient` that follows the ``startIndex`` /
    ``count`` pagination of the SCIM API, yielding one response per page
    until there are no more results:

    ```python
    import os
    from slack_sdk.scim import SCIMClient, SCIMClientPaginator

    client = SCIMClient(token=os.environ["SLACK_ORG_ADMIN_USER_TOKEN"])
    paginator = SCIMClientPaginator(client)

    for page in paginator.search_users(count=100, filter='userName Eq "Carly"'):
        print(page.users)
    ```
    """

    def __init__(self, client: "SCIMClient"):
        """Initialize the paginator with the client to paginate with.

        Args:
            client: The `SCIMClient` used to perform the search requests.
        """
        self.client = client

    def search_users(
        self,
        *,
        count: int = 100,
        start_index: int = 1,
        filter: Optional[str] = None,
    ) -> Iterator[SearchUsersResponse]:
        """Yield every page of `SCIMClient.search_users` results.

        Args:
            count: The number of users to request per page.
            start_index: The 1-based index of the first user to request.
            filter: A SCIM filter expression, as accepted by `search_users`.

        Returns:
            An iterator of search responses, one per page.
        """
        _validate_pagination_args(count, start_index)
        return self._search_users(count=count, start_index=start_index, filter=filter)

    def _search_users(
        self,
        *,
        count: int,
        start_index: int,
        filter: Optional[str],
    ) -> Iterator[SearchUsersResponse]:
        current_start_index: Optional[int] = start_index
        while current_start_index is not None:
            response = self.client.search_users(
                count=count,
                start_index=current_start_index,
                filter=filter,
            )
            yield response
            current_start_index = _next_start_index(response, count=count, start_index=current_start_index)

    def search_groups(
        self,
        *,
        count: int = 100,
        start_index: int = 1,
        filter: Optional[str] = None,
    ) -> Iterator[SearchGroupsResponse]:
        """Yield every page of `SCIMClient.search_groups` results.

        Args:
            count: The number of groups to request per page.
            start_index: The 1-based index of the first group to request.
            filter: A SCIM filter expression, as accepted by `search_groups`.

        Returns:
            An iterator of search responses, one per page.
        """
        _validate_pagination_args(count, start_index)
        return self._search_groups(count=count, start_index=start_index, filter=filter)

    def _search_groups(
        self,
        *,
        count: int,
        start_index: int,
        filter: Optional[str],
    ) -> Iterator[SearchGroupsResponse]:
        current_start_index: Optional[int] = start_index
        while current_start_index is not None:
            response = self.client.search_groups(
                count=count,
                start_index=current_start_index,
                filter=filter,
            )
            yield response
            current_start_index = _next_start_index(response, count=count, start_index=current_start_index)


class AsyncSCIMClientPaginator:
    """Iterates over all pages of SCIM search results with `AsyncSCIMClient`.

    ```python
    import os
    from slack_sdk.scim.async_client import AsyncSCIMClient, AsyncSCIMClientPaginator

    client = AsyncSCIMClient(token=os.environ["SLACK_ORG_ADMIN_USER_TOKEN"])
    paginator = AsyncSCIMClientPaginator(client)

    async for page in paginator.search_users(count=100):
        print(page.users)
    ```
    """

    def __init__(self, client: "AsyncSCIMClient"):
        """Initialize the paginator with the client to paginate with.

        Args:
            client: The `AsyncSCIMClient` used to perform the search requests.
        """
        self.client = client

    def search_users(
        self,
        *,
        count: int = 100,
        start_index: int = 1,
        filter: Optional[str] = None,
    ) -> AsyncIterator[SearchUsersResponse]:
        """Yield every page of `AsyncSCIMClient.search_users` results.

        Args:
            count: The number of users to request per page.
            start_index: The 1-based index of the first user to request.
            filter: A SCIM filter expression, as accepted by `search_users`.

        Returns:
            An async iterator of search responses, one per page.
        """
        _validate_pagination_args(count, start_index)
        return self._search_users(count=count, start_index=start_index, filter=filter)

    async def _search_users(
        self,
        *,
        count: int,
        start_index: int,
        filter: Optional[str],
    ) -> AsyncIterator[SearchUsersResponse]:
        current_start_index: Optional[int] = start_index
        while current_start_index is not None:
            response = await self.client.search_users(
                count=count,
                start_index=current_start_index,
                filter=filter,
            )
            yield response
            current_start_index = _next_start_index(response, count=count, start_index=current_start_index)

    def search_groups(
        self,
        *,
        count: int = 100,
        start_index: int = 1,
        filter: Optional[str] = None,
    ) -> AsyncIterator[SearchGroupsResponse]:
        """Yield every page of `AsyncSCIMClient.search_groups` results.

        Args:
            count: The number of groups to request per page.
            start_index: The 1-based index of the first group to request.
            filter: A SCIM filter expression, as accepted by `search_groups`.

        Returns:
            An async iterator of search responses, one per page.
        """
        _validate_pagination_args(count, start_index)
        return self._search_groups(count=count, start_index=start_index, filter=filter)

    async def _search_groups(
        self,
        *,
        count: int,
        start_index: int,
        filter: Optional[str],
    ) -> AsyncIterator[SearchGroupsResponse]:
        current_start_index: Optional[int] = start_index
        while current_start_index is not None:
            response = await self.client.search_groups(
                count=count,
                start_index=current_start_index,
                filter=filter,
            )
            yield response
            current_start_index = _next_start_index(response, count=count, start_index=current_start_index)
