"""Pagination helpers for the Audit Logs API client.

Refer to https://docs.slack.dev/tools/python-slack-sdk/audit-logs for details.
"""

from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterator, Optional, Set, Tuple

from .response import AuditLogsResponse

if TYPE_CHECKING:
    from .async_client import AsyncAuditLogsClient
    from .client import AuditLogsClient


def _next_cursor(response: AuditLogsResponse, seen_cursors: Set[str]) -> Optional[str]:
    """Return the cursor of the next page, or None if there is none.

    Iteration stops after yielding a page whose ``response_metadata`` has no
    ``next_cursor`` (which also covers error responses), or whose
    ``next_cursor`` was already used, so a repeated cursor cannot loop
    forever.
    """
    body = response.body
    if not isinstance(body, dict):
        return None
    response_metadata = body.get("response_metadata")
    if not isinstance(response_metadata, dict):
        return None
    next_cursor = response_metadata.get("next_cursor")
    if not isinstance(next_cursor, str) or len(next_cursor) == 0 or next_cursor in seen_cursors:
        return None
    return next_cursor


def _prepare_query_params(
    cursor: Optional[str],
    additional_query_params: Optional[Dict[str, Any]],
) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
    # The paginator owns the cursor: a "cursor" entry in
    # additional_query_params would override the paginator's cursor on every
    # request in AuditLogsClient.logs, so treat it as the initial cursor
    # (unless one was passed explicitly) and do not forward it.
    if additional_query_params is None or "cursor" not in additional_query_params:
        return cursor, additional_query_params
    remaining_params = dict(additional_query_params)
    initial_cursor = remaining_params.pop("cursor")
    if cursor is None and isinstance(initial_cursor, str):
        cursor = initial_cursor
    return cursor, remaining_params


class AuditLogsClientPaginator:
    """Iterates over all pages of Audit Logs results.

    This is a wrapper around `AuditLogsClient` that follows the
    ``response_metadata.next_cursor`` pagination of the Audit Logs API,
    yielding one response per page until there are no more results:

    ```python
    import os
    from slack_sdk.audit_logs import AuditLogsClient, AuditLogsClientPaginator

    client = AuditLogsClient(token=os.environ["SLACK_ORG_ADMIN_USER_TOKEN"])
    paginator = AuditLogsClientPaginator(client)

    for page in paginator.logs(action="user_login", limit=100):
        print(page.typed_body.entries)
    ```
    """

    def __init__(self, client: "AuditLogsClient"):
        """Initialize the paginator with the client to paginate with.

        Args:
            client: The `AuditLogsClient` used to perform the log requests.
        """
        self.client = client

    def logs(
        self,
        *,
        latest: Optional[int] = None,
        oldest: Optional[int] = None,
        limit: Optional[int] = None,
        action: Optional[str] = None,
        actor: Optional[str] = None,
        entity: Optional[str] = None,
        cursor: Optional[str] = None,
        additional_query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Iterator[AuditLogsResponse]:
        """Yield every page of `AuditLogsClient.logs` results.

        The arguments are the same as `AuditLogsClient.logs`; ``cursor`` is
        the cursor of the first page to request, and the paginator advances
        it from each response's ``next_cursor`` from there.

        Args:
            latest: Unix timestamp of the most recent audit event to include (inclusive).
            oldest: Unix timestamp of the least recent audit event to include (inclusive).
            limit: Number of results to optimistically return per page, maximum 9999.
            action: Name of the action.
            actor: User ID who initiated the action.
            entity: ID of the target entity of the action.
            cursor: The cursor of the first page to request.
            additional_query_params: Add anything else if you need to use the ones this library does not support.
                A ``cursor`` entry here is treated as the initial cursor unless ``cursor`` is also passed.
            headers: Additional request headers.

        Returns:
            An iterator of log responses, one per page.
        """
        return self._logs(
            latest=latest,
            oldest=oldest,
            limit=limit,
            action=action,
            actor=actor,
            entity=entity,
            cursor=cursor,
            additional_query_params=additional_query_params,
            headers=headers,
        )

    def _logs(
        self,
        *,
        latest: Optional[int],
        oldest: Optional[int],
        limit: Optional[int],
        action: Optional[str],
        actor: Optional[str],
        entity: Optional[str],
        cursor: Optional[str],
        additional_query_params: Optional[Dict[str, Any]],
        headers: Optional[Dict[str, str]],
    ) -> Iterator[AuditLogsResponse]:
        current_cursor, query_params = _prepare_query_params(cursor, additional_query_params)
        seen_cursors: Set[str] = set()
        while True:
            if current_cursor is not None:
                seen_cursors.add(current_cursor)
            response = self.client.logs(
                latest=latest,
                oldest=oldest,
                limit=limit,
                action=action,
                actor=actor,
                entity=entity,
                cursor=current_cursor,
                additional_query_params=dict(query_params) if query_params is not None else None,
                headers=dict(headers) if headers is not None else None,
            )
            yield response
            current_cursor = _next_cursor(response, seen_cursors)
            if current_cursor is None:
                break


class AsyncAuditLogsClientPaginator:
    """Iterates over all pages of Audit Logs results with `AsyncAuditLogsClient`.

    ```python
    import os
    from slack_sdk.audit_logs.async_client import AsyncAuditLogsClient, AsyncAuditLogsClientPaginator

    client = AsyncAuditLogsClient(token=os.environ["SLACK_ORG_ADMIN_USER_TOKEN"])
    paginator = AsyncAuditLogsClientPaginator(client)

    async for page in paginator.logs(action="user_login", limit=100):
        print(page.typed_body.entries)
    ```
    """

    def __init__(self, client: "AsyncAuditLogsClient"):
        """Initialize the paginator with the client to paginate with.

        Args:
            client: The `AsyncAuditLogsClient` used to perform the log requests.
        """
        self.client = client

    def logs(
        self,
        *,
        latest: Optional[int] = None,
        oldest: Optional[int] = None,
        limit: Optional[int] = None,
        action: Optional[str] = None,
        actor: Optional[str] = None,
        entity: Optional[str] = None,
        cursor: Optional[str] = None,
        additional_query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> AsyncIterator[AuditLogsResponse]:
        """Yield every page of `AsyncAuditLogsClient.logs` results.

        The arguments are the same as `AsyncAuditLogsClient.logs`; ``cursor``
        is the cursor of the first page to request, and the paginator
        advances it from each response's ``next_cursor`` from there.

        Args:
            latest: Unix timestamp of the most recent audit event to include (inclusive).
            oldest: Unix timestamp of the least recent audit event to include (inclusive).
            limit: Number of results to optimistically return per page, maximum 9999.
            action: Name of the action.
            actor: User ID who initiated the action.
            entity: ID of the target entity of the action.
            cursor: The cursor of the first page to request.
            additional_query_params: Add anything else if you need to use the ones this library does not support.
                A ``cursor`` entry here is treated as the initial cursor unless ``cursor`` is also passed.
            headers: Additional request headers.

        Returns:
            An async iterator of log responses, one per page.
        """
        return self._logs(
            latest=latest,
            oldest=oldest,
            limit=limit,
            action=action,
            actor=actor,
            entity=entity,
            cursor=cursor,
            additional_query_params=additional_query_params,
            headers=headers,
        )

    async def _logs(
        self,
        *,
        latest: Optional[int],
        oldest: Optional[int],
        limit: Optional[int],
        action: Optional[str],
        actor: Optional[str],
        entity: Optional[str],
        cursor: Optional[str],
        additional_query_params: Optional[Dict[str, Any]],
        headers: Optional[Dict[str, str]],
    ) -> AsyncIterator[AuditLogsResponse]:
        current_cursor, query_params = _prepare_query_params(cursor, additional_query_params)
        seen_cursors: Set[str] = set()
        while True:
            if current_cursor is not None:
                seen_cursors.add(current_cursor)
            response = await self.client.logs(
                latest=latest,
                oldest=oldest,
                limit=limit,
                action=action,
                actor=actor,
                entity=entity,
                cursor=current_cursor,
                additional_query_params=dict(query_params) if query_params is not None else None,
                headers=dict(headers) if headers is not None else None,
            )
            yield response
            current_cursor = _next_cursor(response, seen_cursors)
            if current_cursor is None:
                break
