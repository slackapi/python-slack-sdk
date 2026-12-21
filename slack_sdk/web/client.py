"""A Python module for interacting with Slack's Web API."""

import json
import os
import warnings
from io import IOBase
from typing import Any, Dict, List, Optional, Sequence, Union

import slack_sdk.errors as e
from slack_sdk.models.messages.chunk import Chunk
from slack_sdk.models.views import View
from slack_sdk.web.chat_stream import ChatStream

from ..models.attachments import Attachment
from ..models.blocks import Block, RichTextBlock
from ..models.metadata import EntityMetadata, EventAndEntityMetadata, Metadata
from .base_client import BaseClient, SlackResponse
from .internal_utils import (
    _parse_web_class_objects,
    _print_files_upload_v2_suggestion,
    _remove_none_values,
    _to_v2_file_upload_item,
    _update_call_participants,
    _validate_for_legacy_client,
    _warn_if_message_text_content_is_missing,
)


class WebClient(BaseClient):
    """A WebClient allows apps to communicate with the Slack Platform's Web API.

    https://docs.slack.dev/reference/methods

    The Slack Web API is an interface for querying information from
    and enacting change in a Slack workspace.

    This client handles constructing and sending HTTP requests to Slack
    as well as parsing any responses received into a `SlackResponse`.

    Attributes:
        token (str): A string specifying an `xoxp-*` or `xoxb-*` token.
        base_url (str): A string representing the Slack API base URL.
            Default is `'https://slack.com/api/'`
        timeout (int): The maximum number of seconds the client will wait
            to connect and receive a response from Slack.
            Default is 30 seconds.
        ssl (SSLContext): An [`ssl.SSLContext`][1] instance, helpful for specifying
            your own custom certificate chain.
        proxy (str): String representing a fully-qualified URL to a proxy through
            which to route all requests to the Slack API. Even if this parameter
            is not specified, if any of the following environment variables are
            present, they will be loaded into this parameter: `HTTPS_PROXY`,
            `https_proxy`, `HTTP_PROXY` or `http_proxy`.
        headers (dict): Additional request headers to attach to all requests.

    Methods:
        `api_call`: Constructs a request and executes the API call to Slack.

    Example of recommended usage:
    ```python
        import os
        from slack_sdk import WebClient

        client = WebClient(token=os.environ['SLACK_API_TOKEN'])
        response = client.chat_postMessage(
            channel='#random',
            text="Hello world!")
        assert response["ok"]
        assert response["message"]["text"] == "Hello world!"
    ```

    Example manually creating an API request:
    ```python
        import os
        from slack_sdk import WebClient

        client = WebClient(token=os.environ['SLACK_API_TOKEN'])
        response = client.api_call(
            api_method='chat.postMessage',
            json={'channel': '#random','text': "Hello world!"}
        )
        assert response["ok"]
        assert response["message"]["text"] == "Hello world!"
    ```

    Note:
        Any attributes or methods prefixed with _underscores are
        intended to be "private" internal use only. They may be changed or
        removed at anytime.

    [1]: https://docs.python.org/3/library/ssl.html#ssl.SSLContext
    """

    def admin_analytics_channels_activity(
        self,
        *,
        date: Optional[str] = None,
        team_id: Optional[str] = None,
        privacy: Optional[str] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves activity metrics for each channel of an organization or workspace for one day.

        Returns the same metrics as the channel analytics dashboard, sorted by channel ID.

        https://docs.slack.dev/reference/methods/admin.analytics.channels.activity

        Args:
            date: The day to report on, as `YYYY-MM-DD` in UTC. Each metric counts that day's activity. Defaults to the
              most recent day with data. The response's `available_date_range` gives the earliest and latest days you
              can request.
            team_id: Workspace ID to scope the results to. With an organization-level token, omit it for
              organization-wide results. A workspace-level token may only pass its own workspace.
            privacy: Which channels to include: `public` (the default), `private`, or `all`. `private` and `all` need
              permission to view private channel analytics.
            channel_ids: Comma-separated list of channel IDs to return, up to 500. Use
              `admin.analytics.channels.metadata`, which supports searching by name, to find them. Slack Connect
              channels count as channels of each organization connected to them. IDs that are not channels of the
              token's organization or workspace, such as a channel of another organization, a group direct message, or
              an ID that is not a channel, are left out of the results, as are channels outside `team_id` or `privacy`.
              If none of the IDs is a channel of the token's organization or workspace, the method returns
              `invalid_arguments`. Omit to return every channel.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection.
            limit: Maximum number of channels to return. Max allowed is 500. A page can hold fewer, even none, before
              the last one; keep paging while `response_metadata.next_cursor` is present.
        """
        kwargs.update(
            {
                "date": date,
                "team_id": team_id,
                "privacy": privacy,
                "cursor": cursor,
                "limit": limit,
            }
        )
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.analytics.channels.activity", http_verb="GET", params=kwargs)

    def admin_analytics_channels_metadata(
        self,
        *,
        team_id: Optional[str] = None,
        privacy: Optional[str] = None,
        query: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves name, sharing, and member count metadata for each channel of an organization or workspace.

        Retrieves metadata for each channel of an organization or workspace: name, topic, purpose, sharing, and member
        counts as of the latest day with analytics data. Sorted by channel ID, with optional search by name.

        https://docs.slack.dev/reference/methods/admin.analytics.channels.metadata

        Args:
            team_id: Workspace ID to scope the results to. With an organization-level token, omit it for
              organization-wide results. A workspace-level token may only pass its own workspace.
            privacy: Which channels to include: `public` (the default), `private`, or `all`. `private` and `all` need
              permission to view private channel analytics.
            query: Space-delimited search terms matched against channel names. Only matching channels are returned.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection.
            limit: Maximum number of channels to return. Max allowed is 500. A page can hold fewer, even none, before
              the last one; keep paging while `response_metadata.next_cursor` is present.
        """
        kwargs.update(
            {
                "team_id": team_id,
                "privacy": privacy,
                "query": query,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.analytics.channels.metadata", http_verb="GET", params=kwargs)

    def admin_analytics_getFile(
        self,
        *,
        type: str,
        date: Optional[str] = None,
        metadata_only: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve analytics data for a given date, presented as a compressed JSON file.

        https://docs.slack.dev/reference/methods/admin.analytics.getFile
        """
        kwargs.update({"type": type})
        if date is not None:
            kwargs.update({"date": date})
        if metadata_only is not None:
            kwargs.update({"metadata_only": metadata_only})
        return self.api_call("admin.analytics.getFile", params=kwargs)

    def admin_analytics_members_activity(
        self,
        *,
        date: Optional[str] = None,
        team_id: Optional[str] = None,
        member_types: Optional[Union[str, Sequence[str]]] = None,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves activity metrics for each member of an organization or workspace for one day.

        https://docs.slack.dev/reference/methods/admin.analytics.members.activity

        Args:
            date: The day to report on, as `YYYY-MM-DD` in UTC. Defaults to the most recent day with data.
            team_id: Workspace ID to scope the results to.
            member_types: Comma-separated list of member types to include.
            user_ids: Comma-separated list of user IDs to return.
            cursor: Set `cursor` to `next_cursor` returned by the previous call to list items in the next page
            limit: Maximum number of members to return. Max allowed is 500.
        """
        kwargs.update(
            {
                "date": date,
                "team_id": team_id,
                "cursor": cursor,
                "limit": limit,
            }
        )
        if isinstance(member_types, (list, tuple)):
            kwargs.update({"member_types": ",".join(member_types)})
        else:
            kwargs.update({"member_types": member_types})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.analytics.members.activity", http_verb="GET", params=kwargs)

    def admin_analytics_members_metadata(
        self,
        *,
        include_deactivated_since: Optional[str] = None,
        team_id: Optional[str] = None,
        member_types: Optional[Union[str, Sequence[str]]] = None,
        query: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves profile metadata for each member of an organization or workspace.

        https://docs.slack.dev/reference/methods/admin.analytics.members.metadata

        Args:
            include_deactivated_since: Also return members deactivated on or after this day, as `YYYY-MM-DD` in UTC.
              Without it, only active members are returned.
            team_id: Workspace ID to scope the results to. With an organization-level token, omit it for
              organization-wide results. A workspace-level token may only pass its own workspace.
            member_types: Comma-separated list of member types to include. Omit to include every member type.
            query: Space-delimited search terms matched against member names, and against email addresses when the
              organization shows them. When the organization hides email addresses, or hides guest email addresses,
              the search does not match on email at all, so a hidden address cannot be recovered by searching for it.
              Only matching members are returned.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection.
            limit: Maximum number of members to return. Max allowed is 500.
        """
        kwargs.update(
            {
                "include_deactivated_since": include_deactivated_since,
                "team_id": team_id,
                "query": query,
                "cursor": cursor,
                "limit": limit,
            }
        )
        if isinstance(member_types, (list, tuple)):
            kwargs.update({"member_types": ",".join(member_types)})
        else:
            kwargs.update({"member_types": member_types})
        return self.api_call("admin.analytics.members.metadata", http_verb="GET", params=kwargs)

    def admin_analytics_messages_activity(
        self,
        *,
        channel: str,
        oldest_ts: Optional[str] = None,
        latest_ts: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves activity metrics for messages from a given channel, created between oldest_ts and latest_ts.

        https://docs.slack.dev/reference/methods/admin.analytics.messages.activity

        Args:
            channel: Channel ID for channel of the message activity to query.
            oldest_ts: Oldest timestamp to include in the results. Defaults to 7 days before current time. If not passed
              while still passing the `latest_ts` parameter, defaults to 7 days before `latest_ts`.
            latest_ts: Most recent timestamp to include in results. Defaults to current time. If not passed while still
              passing the `oldest_ts` parameter, defaults to 7 days after `oldest_ts`.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection.
            limit: Maximum number of entries to return. Defaults to 50 if not passed. Max allowed is 100.
        """
        kwargs.update(
            {
                "channel": channel,
                "oldest_ts": oldest_ts,
                "latest_ts": latest_ts,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.analytics.messages.activity", http_verb="GET", params=kwargs)

    def admin_analytics_messages_metadata(
        self,
        *,
        channel: str,
        oldest_ts: Optional[str] = None,
        latest_ts: Optional[str] = None,
        cursor: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves metadata for a list of messages from a given channel.

        https://docs.slack.dev/reference/methods/admin.analytics.messages.metadata

        Args:
            channel: Channel ID for channel containing the messages to query.
            oldest_ts: Oldest timestamp to include in the results
            latest_ts: Most recent timestamp to include in the results. If not passed, defaults to current time.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection. See [pagination](https://docs.slack.dev/apis/web-api/pagination) for more detail.
        """
        kwargs.update(
            {
                "channel": channel,
                "oldest_ts": oldest_ts,
                "latest_ts": latest_ts,
                "cursor": cursor,
            }
        )
        return self.api_call("admin.analytics.messages.metadata", http_verb="GET", params=kwargs)

    def admin_analytics_slackbot_skills(
        self,
        *,
        date: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve per-user Slackbot skill usage for an Enterprise organization on a single date.

        Retrieve per-user Slackbot skill usage for an Enterprise organization on a single date, returned as paginated
        JSON.

        https://docs.slack.dev/reference/methods/admin.analytics.slackbot.skills

        Args:
            date: The date to retrieve the analytics data for, expressed as `YYYY-MM-DD` in UTC. If not provided, defaults
              to the latest date with available data. The response's `available_date_range` gives the earliest and latest
              dates you can request.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection.
            limit: Maximum number of skill entries to return per page, counted across all rows. Defaults to 500. Max
              allowed is 1000.
        """
        kwargs.update(
            {
                "date": date,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.analytics.slackbot.skills", http_verb="GET", params=kwargs)

    def admin_analytics_slackbot_tools(
        self,
        *,
        date: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve per-user Slackbot tool usage for an Enterprise organization on a single date.

        Retrieve per-user Slackbot tool usage for an Enterprise organization on a single date, returned as paginated
        JSON.

        https://docs.slack.dev/reference/methods/admin.analytics.slackbot.tools

        Args:
            date: The date to retrieve the analytics data for, expressed as `YYYY-MM-DD` in UTC. If not provided, defaults
              to the latest date with available data. The response's `available_date_range` gives the earliest and latest
              dates you can request.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor`
              attribute returned by a previous request's `response_metadata`. Default value fetches the first "page"
              of the collection.
            limit: Maximum number of tool entries to return per page, counted across all rows. Defaults to 500. Max
              allowed is 1000.
        """
        kwargs.update(
            {
                "date": date,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.analytics.slackbot.tools", http_verb="GET", params=kwargs)

    def admin_apps_approve(
        self,
        *,
        app_id: Optional[str] = None,
        request_id: Optional[str] = None,
        enterprise_id: Optional[str] = None,
        team_id: Optional[str] = None,
        allow_child_auto_install: Optional[bool] = None,
        bot_scopes: Optional[Union[str, Sequence[str]]] = None,
        user_scopes: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Approve an app for installation on a workspace.

        Either app_id or request_id is required.
        These IDs can be obtained either directly via the app_requested event,
        or by the admin.apps.requests.list method.
        https://docs.slack.dev/reference/methods/admin.apps.approve
        """
        if app_id:
            kwargs.update({"app_id": app_id})
        elif request_id:
            kwargs.update({"request_id": request_id})
        else:
            raise e.SlackRequestError("The app_id or request_id argument must be specified.")

        kwargs.update(
            {
                "enterprise_id": enterprise_id,
                "team_id": team_id,
                "allow_child_auto_install": allow_child_auto_install,
            }
        )
        if isinstance(bot_scopes, (list, tuple)):
            kwargs.update({"bot_scopes": ",".join(bot_scopes)})
        else:
            kwargs.update({"bot_scopes": bot_scopes})
        if isinstance(user_scopes, (list, tuple)):
            kwargs.update({"user_scopes": ",".join(user_scopes)})
        else:
            kwargs.update({"user_scopes": user_scopes})
        return self.api_call("admin.apps.approve", params=kwargs)

    def admin_apps_approved_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        enterprise_id: Optional[str] = None,
        team_id: Optional[str] = None,
        certified: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """List approved apps for an org or workspace.

        https://docs.slack.dev/reference/methods/admin.apps.approved.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "enterprise_id": enterprise_id,
                "team_id": team_id,
                "certified": certified,
            }
        )
        return self.api_call("admin.apps.approved.list", http_verb="GET", params=kwargs)

    def admin_apps_clearResolution(
        self,
        *,
        app_id: str,
        enterprise_id: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Clear an app resolution.

        https://docs.slack.dev/reference/methods/admin.apps.clearResolution
        """
        kwargs.update(
            {
                "app_id": app_id,
                "enterprise_id": enterprise_id,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.apps.clearResolution", http_verb="POST", params=kwargs)

    def admin_apps_requests_cancel(
        self,
        *,
        request_id: str,
        enterprise_id: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Cancel app request for team.

        https://docs.slack.dev/reference/methods/admin.apps.requests.cancel
        """
        kwargs.update(
            {
                "request_id": request_id,
                "enterprise_id": enterprise_id,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.apps.requests.cancel", http_verb="POST", params=kwargs)

    def admin_apps_requests_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        certified: Optional[bool] = None,
        enterprise_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List app requests for a team/workspace.

        https://docs.slack.dev/reference/methods/admin.apps.requests.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "team_id": team_id,
                "certified": certified,
                "enterprise_id": enterprise_id,
            }
        )
        return self.api_call("admin.apps.requests.list", http_verb="GET", params=kwargs)

    def admin_apps_restrict(
        self,
        *,
        app_id: Optional[str] = None,
        request_id: Optional[str] = None,
        enterprise_id: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Restrict an app for installation on a workspace.

        Exactly one of the team_id or enterprise_id arguments is required, not both.
        Either app_id or request_id is required. These IDs can be obtained either directly
        via the app_requested event, or by the admin.apps.requests.list method.
        https://docs.slack.dev/reference/methods/admin.apps.restrict
        """
        if app_id:
            kwargs.update({"app_id": app_id})
        elif request_id:
            kwargs.update({"request_id": request_id})
        else:
            raise e.SlackRequestError("The app_id or request_id argument must be specified.")

        kwargs.update(
            {
                "enterprise_id": enterprise_id,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.apps.restrict", params=kwargs)

    def admin_apps_restricted_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        enterprise_id: Optional[str] = None,
        team_id: Optional[str] = None,
        certified: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """List restricted apps for an org or workspace.

        https://docs.slack.dev/reference/methods/admin.apps.restricted.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "enterprise_id": enterprise_id,
                "team_id": team_id,
                "certified": certified,
            }
        )
        return self.api_call("admin.apps.restricted.list", http_verb="GET", params=kwargs)

    def admin_apps_uninstall(
        self,
        *,
        app_id: str,
        enterprise_id: Optional[str] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Uninstall an app from one or many workspaces, or an entire enterprise organization.

        With an org-level token, enterprise_id or team_ids is required.
        https://docs.slack.dev/reference/methods/admin.apps.uninstall
        """
        kwargs.update({"app_id": app_id})
        if enterprise_id is not None:
            kwargs.update({"enterprise_id": enterprise_id})
        if team_ids is not None:
            if isinstance(team_ids, (list, tuple)):
                kwargs.update({"team_ids": ",".join(team_ids)})
            else:
                kwargs.update({"team_ids": team_ids})
        return self.api_call("admin.apps.uninstall", http_verb="POST", params=kwargs)

    def admin_apps_activities_list(
        self,
        *,
        app_id: Optional[str] = None,
        component_id: Optional[str] = None,
        component_type: Optional[str] = None,
        log_event_type: Optional[str] = None,
        max_date_created: Optional[int] = None,
        min_date_created: Optional[int] = None,
        min_log_level: Optional[str] = None,
        sort_direction: Optional[str] = None,
        source: Optional[str] = None,
        team_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get logs for a specified team/org.

        https://docs.slack.dev/reference/methods/admin.apps.activities.list
        """
        kwargs.update(
            {
                "app_id": app_id,
                "component_id": component_id,
                "component_type": component_type,
                "log_event_type": log_event_type,
                "max_date_created": max_date_created,
                "min_date_created": min_date_created,
                "min_log_level": min_log_level,
                "sort_direction": sort_direction,
                "source": source,
                "team_id": team_id,
                "trace_id": trace_id,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.apps.activities.list", params=kwargs)

    def admin_apps_config_lookup(
        self,
        *,
        app_ids: Union[str, Sequence[str]],
        rich_link_preview_types: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Look up the app config for connectors by their IDs.

        https://docs.slack.dev/reference/methods/admin.apps.config.lookup
        """
        if isinstance(app_ids, (list, tuple)):
            kwargs.update({"app_ids": ",".join(app_ids)})
        else:
            kwargs.update({"app_ids": app_ids})
        if isinstance(rich_link_preview_types, (list, tuple)):
            kwargs.update({"rich_link_preview_types": ",".join(rich_link_preview_types)})
        else:
            kwargs.update({"rich_link_preview_types": rich_link_preview_types})
        return self.api_call("admin.apps.config.lookup", params=kwargs)

    def admin_apps_config_set(
        self,
        *,
        app_id: str,
        domain_restrictions: Optional[Dict[str, Any]] = None,
        workflow_auth_strategy: Optional[str] = None,
        rich_link_preview_type: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the app config for a connector.

        https://docs.slack.dev/reference/methods/admin.apps.config.set
        """
        kwargs.update(
            {
                "app_id": app_id,
                "workflow_auth_strategy": workflow_auth_strategy,
                "rich_link_preview_type": rich_link_preview_type,
            }
        )
        if domain_restrictions is not None:
            kwargs.update({"domain_restrictions": json.dumps(domain_restrictions)})
        return self.api_call("admin.apps.config.set", params=kwargs)

    def admin_apps_mcp_servers_list(
        self,
        *,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List third-party app MCP servers approved for an organization.

        Entries reflect allowlist state, not install/scope liveness: servers of apps that are uninstalled (but not deleted)
        are still listed.

        https://docs.slack.dev/reference/methods/admin.apps.mcp.servers.list

        Args:
            limit: The maximum number of items to return. Must be between 1 - 1000 both inclusive.
            cursor: Set `cursor` to `next_cursor` returned by the previous call to list items in the next page
        """
        kwargs.update(
            {
                "limit": limit,
                "cursor": cursor,
            }
        )
        return self.api_call("admin.apps.mcp.servers.list", params=kwargs)

    def admin_apps_mcp_servers_permissions_list(
        self,
        *,
        app_id: str,
        **kwargs,
    ) -> SlackResponse:
        """List MCP servers for an app with their access control permissions.

        https://docs.slack.dev/reference/methods/admin.apps.mcp.servers.permissions.list

        Args:
            app_id: Encoded ID of the app
        """
        kwargs.update({"app_id": app_id})
        return self.api_call("admin.apps.mcp.servers.permissions.list", params=kwargs)

    def admin_apps_mcp_servers_permissions_set(
        self,
        *,
        app_id: str,
        server_id: str,
        permission_type: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        usergroup_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the access control permission for who can use an MCP server.

        https://docs.slack.dev/reference/methods/admin.apps.mcp.servers.permissions.set

        Args:
            app_id: Encoded ID of the app
            server_id: Encoded ID of the MCP server
            permission_type: The type of permission that defines who can use this MCP server
            user_ids: List of user IDs to set for named_entities or named_entities_exclude
            usergroup_ids: List of encoded usergroup IDs
        """
        kwargs.update({"app_id": app_id, "server_id": server_id, "permission_type": permission_type})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(usergroup_ids, (list, tuple)):
            kwargs.update({"usergroup_ids": ",".join(usergroup_ids)})
        else:
            kwargs.update({"usergroup_ids": usergroup_ids})
        return self.api_call("admin.apps.mcp.servers.permissions.set", params=kwargs)

    def admin_apps_permissions_add(
        self,
        *,
        app_id: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        usergroup_ids: Optional[Union[str, Sequence[str]]] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Grant permission for entities to access an app that has its permission type set to named_entities.

        https://docs.slack.dev/reference/methods/admin.apps.permissions.add

        Args:
            app_id: Encoded ID of the app
            user_ids: List of user IDs to allow for named_entities visibility
            usergroup_ids: List of encoded usergroup IDs
            channel_ids: List of encoded channel IDs to add to the channel restriction list. Interpretation depends on the
              app's `channel_restriction_mode`, which is configured via the `admin.apps.permissions.set` method.
        """
        kwargs.update({"app_id": app_id})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(usergroup_ids, (list, tuple)):
            kwargs.update({"usergroup_ids": ",".join(usergroup_ids)})
        else:
            kwargs.update({"usergroup_ids": usergroup_ids})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.apps.permissions.add", params=kwargs)

    def admin_apps_permissions_list(
        self,
        *,
        app_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Returns the permission type of an app and if applicable, includes the entities that have been granted access.

        https://docs.slack.dev/reference/methods/admin.apps.permissions.list

        Args:
            app_id: Encoded ID of the app
        """
        kwargs.update({"app_id": app_id})
        return self.api_call("admin.apps.permissions.list", params=kwargs)

    def admin_apps_permissions_remove(
        self,
        *,
        app_id: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        usergroup_ids: Optional[Union[str, Sequence[str]]] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revoke an entity's access to an app that has its permission type set to named_entities.

        https://docs.slack.dev/reference/methods/admin.apps.permissions.remove

        Args:
            app_id: Encoded ID of the app
            user_ids: List of user IDs whose named_entities access will be revoked
            usergroup_ids: List of encoded usergroup IDs
            channel_ids: List of encoded channel IDs to remove from the channel restriction list. Interpretation depends on
              the app's `channel_restriction_mode`, which is configured via the `admin.apps.permissions.set` method.
        """
        kwargs.update({"app_id": app_id})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(usergroup_ids, (list, tuple)):
            kwargs.update({"usergroup_ids": ",".join(usergroup_ids)})
        else:
            kwargs.update({"usergroup_ids": usergroup_ids})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.apps.permissions.remove", params=kwargs)

    def admin_apps_permissions_set(
        self,
        *,
        app_id: str,
        permission_type: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        usergroup_ids: Optional[Union[str, Sequence[str]]] = None,
        channel_restriction_mode: Optional[str] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the permission type for who can access an app.

        https://docs.slack.dev/reference/methods/admin.apps.permissions.set

        Args:
            app_id: Encoded ID of the app
            permission_type: The type of permission that defines who can access the app
            user_ids: List of user IDs to allow for named_entities visibility
            usergroup_ids: List of encoded usergroup IDs the permission applies to. With named_entities the listed groups
              may access the app; with named_entities_exclude they may not
            channel_restriction_mode: The mode that defines where the app can be used in channels
            channel_ids: List of encoded channel IDs for channel restrictions. Semantics depend on channel_restriction_mode:
              allowlist for specific_channels, exclusion list for all_channels_except
        """
        kwargs.update(
            {
                "app_id": app_id,
                "permission_type": permission_type,
                "channel_restriction_mode": channel_restriction_mode,
            }
        )
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(usergroup_ids, (list, tuple)):
            kwargs.update({"usergroup_ids": ",".join(usergroup_ids)})
        else:
            kwargs.update({"usergroup_ids": usergroup_ids})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.apps.permissions.set", params=kwargs)

    def admin_audit_anomaly_allow_getItem(
        self,
        **kwargs,
    ) -> SlackResponse:
        """API to allow Enterprise org admins to read the allow list of IP blocks and ASNs from the enterprise configuration.

        https://docs.slack.dev/reference/methods/admin.audit.anomaly.allow.getItem
        """
        return self.api_call("admin.audit.anomaly.allow.getItem", params=kwargs)

    def admin_audit_anomaly_allow_updateItem(
        self,
        *,
        trusted_cidr: Optional[Union[str, Sequence[str]]] = None,
        trusted_asns: Optional[Union[str, Sequence[int]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """API to allow Enterprise org admins to write/overwrite the allow list of IP blocks and ASNs from the enterprise configuration.

        https://docs.slack.dev/reference/methods/admin.audit.anomaly.allow.updateItem

        Args:
            trusted_cidr: allow list of IPv4 addresses using cidr notation in the Enterprise organization configuration
            trusted_asns: allow list of Autonomous System Numbers (ASN) in the Enterprise organization configuration
        """  # noqa: E501
        if isinstance(trusted_cidr, (list, tuple)):
            kwargs.update({"trusted_cidr": json.dumps(trusted_cidr)})
        else:
            kwargs.update({"trusted_cidr": trusted_cidr})
        if isinstance(trusted_asns, (list, tuple)):
            kwargs.update({"trusted_asns": json.dumps(trusted_asns)})
        else:
            kwargs.update({"trusted_asns": trusted_asns})
        return self.api_call("admin.audit.anomaly.allow.updateItem", params=kwargs)

    def admin_auth_policy_getEntities(
        self,
        *,
        policy_name: str,
        cursor: Optional[str] = None,
        entity_type: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Fetch all the entities assigned to a particular authentication policy by name.

        https://docs.slack.dev/reference/methods/admin.auth.policy.getEntities
        """
        kwargs.update({"policy_name": policy_name})
        if cursor is not None:
            kwargs.update({"cursor": cursor})
        if entity_type is not None:
            kwargs.update({"entity_type": entity_type})
        if limit is not None:
            kwargs.update({"limit": limit})
        return self.api_call("admin.auth.policy.getEntities", http_verb="POST", params=kwargs)

    def admin_auth_policy_assignEntities(
        self,
        *,
        entity_ids: Union[str, Sequence[str]],
        policy_name: str,
        entity_type: str,
        **kwargs,
    ) -> SlackResponse:
        """Assign entities to a particular authentication policy.

        https://docs.slack.dev/reference/methods/admin.auth.policy.assignEntities
        """
        if isinstance(entity_ids, (list, tuple)):
            kwargs.update({"entity_ids": ",".join(entity_ids)})
        else:
            kwargs.update({"entity_ids": entity_ids})
        kwargs.update({"policy_name": policy_name})
        kwargs.update({"entity_type": entity_type})
        return self.api_call("admin.auth.policy.assignEntities", http_verb="POST", params=kwargs)

    def admin_auth_policy_removeEntities(
        self,
        *,
        entity_ids: Union[str, Sequence[str]],
        policy_name: str,
        entity_type: str,
        **kwargs,
    ) -> SlackResponse:
        """Remove specified entities from a specified authentication policy.

        https://docs.slack.dev/reference/methods/admin.auth.policy.removeEntities
        """
        if isinstance(entity_ids, (list, tuple)):
            kwargs.update({"entity_ids": ",".join(entity_ids)})
        else:
            kwargs.update({"entity_ids": entity_ids})
        kwargs.update({"policy_name": policy_name})
        kwargs.update({"entity_type": entity_type})
        return self.api_call("admin.auth.policy.removeEntities", http_verb="POST", params=kwargs)

    def admin_conversations_createForObjects(
        self,
        *,
        object_id: str,
        salesforce_org_id: str,
        invite_object_team: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a Salesforce channel for the corresponding object provided.

        https://docs.slack.dev/reference/methods/admin.conversations.createForObjects
        """
        kwargs.update(
            {"object_id": object_id, "salesforce_org_id": salesforce_org_id, "invite_object_team": invite_object_team}
        )
        return self.api_call("admin.conversations.createForObjects", params=kwargs)

    def admin_conversations_linkObjects(
        self,
        *,
        channel: str,
        record_id: str,
        salesforce_org_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Link a Salesforce record to a channel.

        https://docs.slack.dev/reference/methods/admin.conversations.linkObjects
        """
        kwargs.update(
            {
                "channel": channel,
                "record_id": record_id,
                "salesforce_org_id": salesforce_org_id,
            }
        )
        return self.api_call("admin.conversations.linkObjects", params=kwargs)

    def admin_conversations_unlinkObjects(
        self,
        *,
        channel: str,
        new_name: str,
        **kwargs,
    ) -> SlackResponse:
        """Unlink a Salesforce record from a channel.

        https://docs.slack.dev/reference/methods/admin.conversations.unlinkObjects
        """
        kwargs.update(
            {
                "channel": channel,
                "new_name": new_name,
            }
        )
        return self.api_call("admin.conversations.unlinkObjects", params=kwargs)

    def admin_barriers_create(
        self,
        *,
        barriered_from_usergroup_ids: Union[str, Sequence[str]],
        primary_usergroup_id: str,
        restricted_subjects: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Create an Information Barrier.

        https://docs.slack.dev/reference/methods/admin.barriers.create
        """
        kwargs.update({"primary_usergroup_id": primary_usergroup_id})
        if isinstance(barriered_from_usergroup_ids, (list, tuple)):
            kwargs.update({"barriered_from_usergroup_ids": ",".join(barriered_from_usergroup_ids)})
        else:
            kwargs.update({"barriered_from_usergroup_ids": barriered_from_usergroup_ids})
        if isinstance(restricted_subjects, (list, tuple)):
            kwargs.update({"restricted_subjects": ",".join(restricted_subjects)})
        else:
            kwargs.update({"restricted_subjects": restricted_subjects})
        return self.api_call("admin.barriers.create", http_verb="POST", params=kwargs)

    def admin_barriers_delete(
        self,
        *,
        barrier_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Delete an existing Information Barrier.

        https://docs.slack.dev/reference/methods/admin.barriers.delete
        """
        kwargs.update({"barrier_id": barrier_id})
        return self.api_call("admin.barriers.delete", http_verb="POST", params=kwargs)

    def admin_barriers_update(
        self,
        *,
        barrier_id: str,
        barriered_from_usergroup_ids: Union[str, Sequence[str]],
        primary_usergroup_id: str,
        restricted_subjects: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Update an existing Information Barrier.

        https://docs.slack.dev/reference/methods/admin.barriers.update
        """
        kwargs.update({"barrier_id": barrier_id, "primary_usergroup_id": primary_usergroup_id})
        if isinstance(barriered_from_usergroup_ids, (list, tuple)):
            kwargs.update({"barriered_from_usergroup_ids": ",".join(barriered_from_usergroup_ids)})
        else:
            kwargs.update({"barriered_from_usergroup_ids": barriered_from_usergroup_ids})
        if isinstance(restricted_subjects, (list, tuple)):
            kwargs.update({"restricted_subjects": ",".join(restricted_subjects)})
        else:
            kwargs.update({"restricted_subjects": restricted_subjects})
        return self.api_call("admin.barriers.update", http_verb="POST", params=kwargs)

    def admin_barriers_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get all Information Barriers for your organization.

        https://docs.slack.dev/reference/methods/admin.barriers.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.barriers.list", http_verb="GET", params=kwargs)

    def admin_conversations_create(
        self,
        *,
        is_private: bool,
        name: str,
        description: Optional[str] = None,
        org_wide: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a public or private channel-based conversation.

        https://docs.slack.dev/reference/methods/admin.conversations.create
        """
        kwargs.update(
            {
                "is_private": is_private,
                "name": name,
                "description": description,
                "org_wide": org_wide,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.conversations.create", params=kwargs)

    def admin_conversations_delete(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Delete a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.delete
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.delete", params=kwargs)

    def admin_conversations_invite(
        self,
        *,
        channel_id: str,
        user_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Invite a user to a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.invite
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        # NOTE: the endpoint is unable to handle Content-Type: application/json as of Sep 3, 2020.
        return self.api_call("admin.conversations.invite", params=kwargs)

    def admin_conversations_kick(
        self,
        *,
        channel_id: str,
        user_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Remove multiple users from a conversation. Admin version of conversations.kick with support for bulk user removal.

        https://docs.slack.dev/reference/methods/admin.conversations.kick

        Args:
            channel_id: ID of conversation to remove users from.
            user_ids: The users to remove from the channel.
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.conversations.kick", params=kwargs)

    def admin_conversations_archive(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Archive a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.archive
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.archive", params=kwargs)

    def admin_conversations_unarchive(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Unarchive a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.archive
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.unarchive", params=kwargs)

    def admin_conversations_rename(
        self,
        *,
        channel_id: str,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Rename a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.rename
        """
        kwargs.update({"channel_id": channel_id, "name": name})
        return self.api_call("admin.conversations.rename", params=kwargs)

    def admin_conversations_search(
        self,
        *,
        connected_team_ids: Optional[Union[str, Sequence[str]]] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        query: Optional[str] = None,
        search_channel_types: Optional[Union[str, Sequence[str]]] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        total_count_only: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Search for public or private channels in an Enterprise organization.

        https://docs.slack.dev/reference/methods/admin.conversations.search
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "query": query,
                "sort": sort,
                "sort_dir": sort_dir,
                "total_count_only": total_count_only,
            }
        )

        if isinstance(connected_team_ids, (list, tuple)):
            kwargs.update({"connected_team_ids": ",".join(connected_team_ids)})
        else:
            kwargs.update({"connected_team_ids": connected_team_ids})

        if isinstance(search_channel_types, (list, tuple)):
            kwargs.update({"search_channel_types": ",".join(search_channel_types)})
        else:
            kwargs.update({"search_channel_types": search_channel_types})

        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})

        return self.api_call("admin.conversations.search", params=kwargs)

    def admin_conversations_convertToPrivate(
        self,
        *,
        channel_id: str,
        name: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Convert a public channel to a private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.convertToPrivate
        """
        kwargs.update({"channel_id": channel_id, "name": name})
        return self.api_call("admin.conversations.convertToPrivate", params=kwargs)

    def admin_conversations_convertToPublic(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Convert a private channel to a public channel.

        https://docs.slack.dev/reference/methods/admin.conversations.convertToPublic
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.convertToPublic", params=kwargs)

    def admin_conversations_setConversationPrefs(
        self,
        *,
        channel_id: str,
        prefs: Union[str, Dict[str, str]],
        **kwargs,
    ) -> SlackResponse:
        """Set the posting permissions for a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.setConversationPrefs
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(prefs, dict):
            kwargs.update({"prefs": json.dumps(prefs)})
        else:
            kwargs.update({"prefs": prefs})
        return self.api_call("admin.conversations.setConversationPrefs", params=kwargs)

    def admin_conversations_getConversationPrefs(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Get conversation preferences for a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.getConversationPrefs
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.getConversationPrefs", params=kwargs)

    def admin_conversations_disconnectShared(
        self,
        *,
        channel_id: str,
        leaving_team_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Disconnect a connected channel from one or more workspaces.

        https://docs.slack.dev/reference/methods/admin.conversations.disconnectShared
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(leaving_team_ids, (list, tuple)):
            kwargs.update({"leaving_team_ids": ",".join(leaving_team_ids)})
        else:
            kwargs.update({"leaving_team_ids": leaving_team_ids})
        return self.api_call("admin.conversations.disconnectShared", params=kwargs)

    def admin_conversations_lookup(
        self,
        *,
        last_message_activity_before: int,
        team_ids: Union[str, Sequence[str]],
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        max_member_count: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Returns channels on the given team using the filters.

        https://docs.slack.dev/reference/methods/admin.conversations.lookup
        """
        kwargs.update(
            {
                "last_message_activity_before": last_message_activity_before,
                "cursor": cursor,
                "limit": limit,
                "max_member_count": max_member_count,
            }
        )
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        return self.api_call("admin.conversations.lookup", params=kwargs)

    def admin_conversations_ekm_listOriginalConnectedChannelInfo(
        self,
        *,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all disconnected channels and the corresponding original channel IDs for key revocation with EKM.

        Disconnected channels are those that were once connected to other workspaces and then disconnected.
        https://docs.slack.dev/reference/methods/admin.conversations.ekm.listOriginalConnectedChannelInfo
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
            }
        )
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        return self.api_call("admin.conversations.ekm.listOriginalConnectedChannelInfo", params=kwargs)

    def admin_conversations_restrictAccess_addGroup(
        self,
        *,
        channel_id: str,
        group_id: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Add an allowlist of IDP groups for accessing a channel.

        https://docs.slack.dev/reference/methods/admin.conversations.restrictAccess.addGroup
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "group_id": group_id,
                "team_id": team_id,
            }
        )
        return self.api_call(
            "admin.conversations.restrictAccess.addGroup",
            http_verb="GET",
            params=kwargs,
        )

    def admin_conversations_restrictAccess_listGroups(
        self,
        *,
        channel_id: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all IDP Groups linked to a channel.

        https://docs.slack.dev/reference/methods/admin.conversations.restrictAccess.listGroups
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "team_id": team_id,
            }
        )
        return self.api_call(
            "admin.conversations.restrictAccess.listGroups",
            http_verb="GET",
            params=kwargs,
        )

    def admin_conversations_restrictAccess_removeGroup(
        self,
        *,
        channel_id: str,
        group_id: str,
        team_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Remove a linked IDP group linked from a private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.restrictAccess.removeGroup
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "group_id": group_id,
                "team_id": team_id,
            }
        )
        return self.api_call(
            "admin.conversations.restrictAccess.removeGroup",
            http_verb="GET",
            params=kwargs,
        )

    def admin_conversations_setTeams(
        self,
        *,
        channel_id: str,
        org_channel: Optional[bool] = None,
        target_team_ids: Optional[Union[str, Sequence[str]]] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the workspaces in an Enterprise org that connect to a public or private channel.

        https://docs.slack.dev/reference/methods/admin.conversations.setTeams
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "org_channel": org_channel,
                "team_id": team_id,
            }
        )
        if isinstance(target_team_ids, (list, tuple)):
            kwargs.update({"target_team_ids": ",".join(target_team_ids)})
        else:
            kwargs.update({"target_team_ids": target_team_ids})
        return self.api_call("admin.conversations.setTeams", params=kwargs)

    def admin_conversations_getTeams(
        self,
        *,
        channel_id: str,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get all the workspaces a given public or private channel is connected to within this Enterprise org.

        https://docs.slack.dev/reference/methods/admin.conversations.getTeams
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("admin.conversations.getTeams", params=kwargs)

    def admin_conversations_getCustomRetention(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """This API endpoint can be used by any admin to get a conversation's retention policy.

        https://docs.slack.dev/reference/methods/admin.conversations.getCustomRetention
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.getCustomRetention", params=kwargs)

    def admin_conversations_removeCustomRetention(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """This API endpoint can be used by any admin to remove a conversation's retention policy.

        https://docs.slack.dev/reference/methods/admin.conversations.removeCustomRetention
        """
        kwargs.update({"channel_id": channel_id})
        return self.api_call("admin.conversations.removeCustomRetention", params=kwargs)

    def admin_conversations_setCustomRetention(
        self,
        *,
        channel_id: str,
        duration_days: int,
        **kwargs,
    ) -> SlackResponse:
        """This API endpoint can be used by any admin to set a conversation's retention policy.

        https://docs.slack.dev/reference/methods/admin.conversations.setCustomRetention
        """
        kwargs.update({"channel_id": channel_id, "duration_days": duration_days})
        return self.api_call("admin.conversations.setCustomRetention", params=kwargs)

    def admin_conversations_bulkArchive(
        self,
        *,
        channel_ids: Union[Sequence[str], str],
        **kwargs,
    ) -> SlackResponse:
        """Archive public or private channels in bulk.

        https://docs.slack.dev/reference/methods/admin.conversations.bulkArchive
        """
        kwargs.update({"channel_ids": ",".join(channel_ids) if isinstance(channel_ids, (list, tuple)) else channel_ids})
        return self.api_call("admin.conversations.bulkArchive", params=kwargs)

    def admin_conversations_bulkDelete(
        self,
        *,
        channel_ids: Union[Sequence[str], str],
        **kwargs,
    ) -> SlackResponse:
        """Delete public or private channels in bulk.

        https://slack.com/api/admin.conversations.bulkDelete
        """
        kwargs.update({"channel_ids": ",".join(channel_ids) if isinstance(channel_ids, (list, tuple)) else channel_ids})
        return self.api_call("admin.conversations.bulkDelete", params=kwargs)

    def admin_conversations_bulkMove(
        self,
        *,
        channel_ids: Union[Sequence[str], str],
        target_team_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Move public or private channels in bulk.

        https://docs.slack.dev/reference/methods/admin.conversations.bulkMove
        """
        kwargs.update(
            {
                "target_team_id": target_team_id,
                "channel_ids": ",".join(channel_ids) if isinstance(channel_ids, (list, tuple)) else channel_ids,
            }
        )
        return self.api_call("admin.conversations.bulkMove", params=kwargs)

    def admin_conversations_bulkSetExcludeFromSlackAi(
        self,
        *,
        channel_ids: Union[str, Sequence[str]],
        exclude: bool,
        **kwargs,
    ) -> SlackResponse:
        """Exclude channels from Slack AI in bulk.

        https://docs.slack.dev/reference/methods/admin.conversations.bulkSetExcludeFromSlackAi

        Args:
            channel_ids: An array of channel IDs to exclude from Slack AI.
            exclude: Whether the channels should be excluded from Slack AI.
        """
        kwargs.update({"exclude": exclude})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.conversations.bulkSetExcludeFromSlackAi", http_verb="GET", params=kwargs)

    def admin_conversations_bulkSetProperties(
        self,
        *,
        channel_ids: Union[Sequence[str], str],
        property: Union[str, Dict[str, Any]],
        **kwargs,
    ) -> SlackResponse:
        """Set properties on channels in bulk.

        https://docs.slack.dev/reference/methods/admin.conversations.bulkSetProperties
        """
        kwargs.update({"channel_ids": ",".join(channel_ids) if isinstance(channel_ids, (list, tuple)) else channel_ids})
        if isinstance(property, dict):
            kwargs.update({"property": json.dumps(property)})
        else:
            kwargs.update({"property": property})
        return self.api_call("admin.conversations.bulkSetProperties", params=kwargs)

    def admin_emoji_add(
        self,
        *,
        name: str,
        url: str,
        **kwargs,
    ) -> SlackResponse:
        """Add an emoji.

        https://docs.slack.dev/reference/methods/admin.emoji.add
        """
        kwargs.update({"name": name, "url": url})
        return self.api_call("admin.emoji.add", http_verb="GET", params=kwargs)

    def admin_emoji_addAlias(
        self,
        *,
        alias_for: str,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Add an emoji alias.

        https://docs.slack.dev/reference/methods/admin.emoji.addAlias
        """
        kwargs.update({"alias_for": alias_for, "name": name})
        return self.api_call("admin.emoji.addAlias", http_verb="GET", params=kwargs)

    def admin_emoji_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """List emoji for an Enterprise organization.

        https://docs.slack.dev/reference/methods/admin.emoji.list
        """
        kwargs.update({"cursor": cursor, "limit": limit})
        return self.api_call("admin.emoji.list", http_verb="GET", params=kwargs)

    def admin_emoji_remove(
        self,
        *,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Remove an emoji across an Enterprise organization.

        https://docs.slack.dev/reference/methods/admin.emoji.remove
        """
        kwargs.update({"name": name})
        return self.api_call("admin.emoji.remove", http_verb="GET", params=kwargs)

    def admin_emoji_rename(
        self,
        *,
        name: str,
        new_name: str,
        **kwargs,
    ) -> SlackResponse:
        """Rename an emoji.

        https://docs.slack.dev/reference/methods/admin.emoji.rename
        """
        kwargs.update({"name": name, "new_name": new_name})
        return self.api_call("admin.emoji.rename", http_verb="GET", params=kwargs)

    def admin_functions_list(
        self,
        *,
        app_ids: Union[str, Sequence[str]],
        team_id: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        include_non_distributed_functions: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Look up functions by a set of apps.

        https://docs.slack.dev/reference/methods/admin.functions.list
        """
        if isinstance(app_ids, (list, tuple)):
            kwargs.update({"app_ids": ",".join(app_ids)})
        else:
            kwargs.update({"app_ids": app_ids})
        kwargs.update(
            {
                "team_id": team_id,
                "cursor": cursor,
                "limit": limit,
                "include_non_distributed_functions": include_non_distributed_functions,
            }
        )
        return self.api_call("admin.functions.list", params=kwargs)

    def admin_functions_permissions_lookup(
        self,
        *,
        function_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Lookup the visibility of multiple Slack functions.

        Include the users if the visibility is limited to particular named entities.
        https://docs.slack.dev/reference/methods/admin.functions.permissions.lookup
        """
        if isinstance(function_ids, (list, tuple)):
            kwargs.update({"function_ids": ",".join(function_ids)})
        else:
            kwargs.update({"function_ids": function_ids})
        return self.api_call("admin.functions.permissions.lookup", params=kwargs)

    def admin_functions_permissions_set(
        self,
        *,
        function_id: str,
        visibility: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the visibility of a Slack function and define the users or workspaces if it is set to named_entities.

        https://docs.slack.dev/reference/methods/admin.functions.permissions.set
        """
        kwargs.update(
            {
                "function_id": function_id,
                "visibility": visibility,
            }
        )
        if user_ids is not None:
            if isinstance(user_ids, (list, tuple)):
                kwargs.update({"user_ids": ",".join(user_ids)})
            else:
                kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.functions.permissions.set", params=kwargs)

    def admin_roles_addAssignments(
        self,
        *,
        role_id: str,
        entity_ids: Union[str, Sequence[str]],
        user_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Adds members to the specified role with the specified scopes.

        https://docs.slack.dev/reference/methods/admin.roles.addAssignments
        """
        kwargs.update({"role_id": role_id})
        if isinstance(entity_ids, (list, tuple)):
            kwargs.update({"entity_ids": ",".join(entity_ids)})
        else:
            kwargs.update({"entity_ids": entity_ids})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.roles.addAssignments", params=kwargs)

    def admin_roles_listAssignments(
        self,
        *,
        role_ids: Optional[Union[str, Sequence[str]]] = None,
        entity_ids: Optional[Union[str, Sequence[str]]] = None,
        cursor: Optional[str] = None,
        limit: Optional[Union[str, int]] = None,
        sort_dir: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists assignments for all roles across entities.

            Options to scope results by any combination of roles or entities
        https://docs.slack.dev/reference/methods/admin.roles.listAssignments
        """
        kwargs.update({"cursor": cursor, "limit": limit, "sort_dir": sort_dir})
        if isinstance(entity_ids, (list, tuple)):
            kwargs.update({"entity_ids": ",".join(entity_ids)})
        else:
            kwargs.update({"entity_ids": entity_ids})
        if isinstance(role_ids, (list, tuple)):
            kwargs.update({"role_ids": ",".join(role_ids)})
        else:
            kwargs.update({"role_ids": role_ids})
        return self.api_call("admin.roles.listAssignments", params=kwargs)

    def admin_roles_removeAssignments(
        self,
        *,
        role_id: str,
        entity_ids: Union[str, Sequence[str]],
        user_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Removes a set of users from a role for the given scopes and entities.

        https://docs.slack.dev/reference/methods/admin.roles.removeAssignments
        """
        kwargs.update({"role_id": role_id})
        if isinstance(entity_ids, (list, tuple)):
            kwargs.update({"entity_ids": ",".join(entity_ids)})
        else:
            kwargs.update({"entity_ids": entity_ids})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.roles.removeAssignments", params=kwargs)

    def admin_slackbot_skills_list(
        self,
        *,
        category: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        creator_ids: Optional[Union[str, Sequence[str]]] = None,
        publish_status: Optional[str] = None,
        auto_enabled_status: Optional[str] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        custom_category_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists metadata for Slackbot skills owned by an organization.

        https://docs.slack.dev/reference/methods/admin.slackbot.skills.list

        Args:
            category: Only return skills in this built-in category. Cannot be combined with `custom_category_id`.
            cursor: Continuation from the previous page. Keep all filters and sorting unchanged. Pages can be empty while a
              continuation remains; continue until next_cursor is empty. Changes during traversal may move results;
              pagination is not a snapshot.
            limit: The maximum number of skills to return. Fewer may be returned even when more remain.
            creator_ids: Only return skills created by these users. Accepts U or W user IDs.
            publish_status: Filter by publication to the org catalog.
            auto_enabled_status: Filter by org deployment, independently of publication.
            sort: Sort across the inventory. Name uses case-insensitive ordering. Unedited skills use their creation date
              for date_updated sorting.
            sort_dir: Sort direction; file ID breaks ties.
            custom_category_id: Only return skills in this custom category from the caller's organization. Requires custom
              categories to be enabled for the caller. Cannot be combined with `category`.
        """
        kwargs.update(
            {
                "category": category,
                "cursor": cursor,
                "limit": limit,
                "publish_status": publish_status,
                "auto_enabled_status": auto_enabled_status,
                "sort": sort,
                "sort_dir": sort_dir,
                "custom_category_id": custom_category_id,
            }
        )
        if isinstance(creator_ids, (list, tuple)):
            kwargs.update({"creator_ids": ",".join(creator_ids)})
        else:
            kwargs.update({"creator_ids": creator_ids})
        return self.api_call("admin.slackbot.skills.list", params=kwargs)

    def admin_slackbot_skills_publish(
        self,
        *,
        skill_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Publishes Slackbot skills to an organization's catalog.

        https://docs.slack.dev/reference/methods/admin.slackbot.skills.publish

        Args:
            skill_ids: One to 50 skill IDs. Successful items are not rolled back if other items fail.
        """
        if isinstance(skill_ids, (list, tuple)):
            kwargs.update({"skill_ids": ",".join(skill_ids)})
        else:
            kwargs.update({"skill_ids": skill_ids})
        return self.api_call("admin.slackbot.skills.publish", params=kwargs)

    def admin_slackbot_skills_setAutoEnabled(
        self,
        *,
        skill_id: str,
        permission_type: str,
        usergroup_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Sets who a Slackbot skill is automatically turned on for.

        https://docs.slack.dev/reference/methods/admin.slackbot.skills.setAutoEnabled

        Args:
            skill_id: Canvas skill to deploy.
            permission_type: Deployment audience.
            usergroup_ids: One to 100 user groups for named_entities. Duplicates count toward the input limit and are
              stored once. Omit for other permission types.
        """
        kwargs.update({"skill_id": skill_id, "permission_type": permission_type})
        if isinstance(usergroup_ids, (list, tuple)):
            kwargs.update({"usergroup_ids": ",".join(usergroup_ids)})
        else:
            kwargs.update({"usergroup_ids": usergroup_ids})
        return self.api_call("admin.slackbot.skills.setAutoEnabled", params=kwargs)

    def admin_slackbot_skills_unpublish(
        self,
        *,
        skill_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Removes Slackbot skills from the org catalog, preserving access, libraries, and deployments.

        https://docs.slack.dev/reference/methods/admin.slackbot.skills.unpublish

        Args:
            skill_ids: One to 50 skill IDs. Successful items are not rolled back if other items fail.
        """
        if isinstance(skill_ids, (list, tuple)):
            kwargs.update({"skill_ids": ",".join(skill_ids)})
        else:
            kwargs.update({"skill_ids": skill_ids})
        return self.api_call("admin.slackbot.skills.unpublish", params=kwargs)

    def admin_users_session_reset(
        self,
        *,
        user_id: str,
        mobile_only: Optional[bool] = None,
        web_only: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Wipes all valid sessions on all devices for a given user.

        https://docs.slack.dev/reference/methods/admin.users.session.reset
        """
        kwargs.update(
            {
                "user_id": user_id,
                "mobile_only": mobile_only,
                "web_only": web_only,
            }
        )
        return self.api_call("admin.users.session.reset", params=kwargs)

    def admin_users_session_resetBulk(
        self,
        *,
        user_ids: Union[str, Sequence[str]],
        mobile_only: Optional[bool] = None,
        web_only: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Enqueues an asynchronous job to wipe all valid sessions on all devices for a given list of users.

        https://docs.slack.dev/reference/methods/admin.users.session.resetBulk
        """
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        kwargs.update(
            {
                "mobile_only": mobile_only,
                "web_only": web_only,
            }
        )
        return self.api_call("admin.users.session.resetBulk", params=kwargs)

    def admin_users_session_invalidate(
        self,
        *,
        session_id: str,
        team_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revoke a single session for a user. The user will be forced to login to Slack.

        https://docs.slack.dev/reference/methods/admin.users.session.invalidate

        Args:
            session_id: ID of the session to invalidate.
            team_id: Deprecated. No longer listed in the method reference. Use `user_id` instead.
            user_id: ID of the user that the session belongs to.
        """
        if team_id is not None:
            warnings.warn("The team_id parameter is no longer supported. Please use user_id instead.", stacklevel=2)
        kwargs.update({"session_id": session_id, "team_id": team_id, "user_id": user_id})
        return self.api_call("admin.users.session.invalidate", params=kwargs)

    def admin_users_session_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List active user sessions for an organization.

        https://docs.slack.dev/reference/methods/admin.users.session.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "team_id": team_id,
                "user_id": user_id,
            }
        )
        return self.api_call("admin.users.session.list", params=kwargs)

    def admin_teams_settings_setDefaultChannels(
        self,
        *,
        team_id: str,
        channel_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Set the default channels of a workspace.

        https://docs.slack.dev/reference/methods/admin.teams.settings.setDefaultChannels
        """
        kwargs.update({"team_id": team_id})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.teams.settings.setDefaultChannels", http_verb="GET", params=kwargs)

    def admin_users_session_getSettings(
        self,
        *,
        user_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Get user-specific session settings for a given list of users.

        The settings include the session duration and what happens when the client closes.
        https://docs.slack.dev/reference/methods/admin.users.session.getSettings
        """
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.users.session.getSettings", params=kwargs)

    def admin_users_session_setSettings(
        self,
        *,
        user_ids: Union[str, Sequence[str]],
        desktop_app_browser_quit: Optional[bool] = None,
        duration: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Configure the user-level session settings for one or more users.

        The settings include the session duration and what happens when the client closes.
        https://docs.slack.dev/reference/methods/admin.users.session.setSettings
        """
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        kwargs.update(
            {
                "desktop_app_browser_quit": desktop_app_browser_quit,
                "duration": duration,
            }
        )
        return self.api_call("admin.users.session.setSettings", params=kwargs)

    def admin_users_session_clearSettings(
        self,
        *,
        user_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Clear user-specific session settings for a list of users.

        The settings include the session duration and what happens when the client closes.
        https://docs.slack.dev/reference/methods/admin.users.session.clearSettings
        """
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.users.session.clearSettings", params=kwargs)

    def admin_users_unsupportedVersions_export(
        self,
        *,
        date_end_of_support: Optional[Union[str, int]] = None,
        date_sessions_started: Optional[Union[str, int]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Ask Slackbot to send you an export listing all workspace members using unsupported software.

        The export is presented as a zipped CSV file.
        https://docs.slack.dev/reference/methods/admin.users.unsupportedVersions.export
        """
        kwargs.update(
            {
                "date_end_of_support": date_end_of_support,
                "date_sessions_started": date_sessions_started,
            }
        )
        return self.api_call("admin.users.unsupportedVersions.export", params=kwargs)

    def admin_inviteRequests_approve(
        self,
        *,
        invite_request_id: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Approve a workspace invite request.

        https://docs.slack.dev/reference/methods/admin.inviteRequests.approve
        """
        kwargs.update({"invite_request_id": invite_request_id, "team_id": team_id})
        return self.api_call("admin.inviteRequests.approve", params=kwargs)

    def admin_inviteRequests_approved_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all approved workspace invite requests.

        https://docs.slack.dev/reference/methods/admin.inviteRequests.approved.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.inviteRequests.approved.list", params=kwargs)

    def admin_inviteRequests_denied_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all denied workspace invite requests.

        https://docs.slack.dev/reference/methods/admin.inviteRequests.denied.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.inviteRequests.denied.list", params=kwargs)

    def admin_inviteRequests_deny(
        self,
        *,
        invite_request_id: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Deny a workspace invite request.

        https://docs.slack.dev/reference/methods/admin.inviteRequests.deny
        """
        kwargs.update({"invite_request_id": invite_request_id, "team_id": team_id})
        return self.api_call("admin.inviteRequests.deny", params=kwargs)

    def admin_inviteRequests_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all pending workspace invite requests."""
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.inviteRequests.list", params=kwargs)

    def admin_teams_admins_list(
        self,
        *,
        team_id: str,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all of the admins on a given workspace.

        https://docs.slack.dev/reference/methods/admin.inviteRequests.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "limit": limit,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.teams.admins.list", http_verb="GET", params=kwargs)

    def admin_teams_create(
        self,
        *,
        team_domain: str,
        team_name: str,
        team_description: Optional[str] = None,
        team_discoverability: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create an Enterprise team.

        https://docs.slack.dev/reference/methods/admin.teams.create
        """
        kwargs.update(
            {
                "team_domain": team_domain,
                "team_name": team_name,
                "team_description": team_description,
                "team_discoverability": team_discoverability,
            }
        )
        return self.api_call("admin.teams.create", params=kwargs)

    def admin_teams_list(
        self,
        *,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all teams in an Enterprise organization.

        https://docs.slack.dev/reference/methods/admin.teams.list
        """
        kwargs.update({"cursor": cursor, "limit": limit})
        return self.api_call("admin.teams.list", params=kwargs)

    def admin_teams_owners_list(
        self,
        *,
        team_id: str,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all of the owners on a given workspace.

        https://docs.slack.dev/reference/methods/admin.teams.owners.list
        """
        kwargs.update({"team_id": team_id, "cursor": cursor, "limit": limit})
        return self.api_call("admin.teams.owners.list", http_verb="GET", params=kwargs)

    def admin_teams_settings_info(
        self,
        *,
        team_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Fetch information about settings in a workspace.

        https://docs.slack.dev/reference/methods/admin.teams.settings.info
        """
        kwargs.update({"team_id": team_id})
        return self.api_call("admin.teams.settings.info", params=kwargs)

    def admin_teams_settings_setDescription(
        self,
        *,
        team_id: str,
        description: str,
        **kwargs,
    ) -> SlackResponse:
        """Set the description of a given workspace.

        https://docs.slack.dev/reference/methods/admin.teams.settings.setDescription
        """
        kwargs.update({"team_id": team_id, "description": description})
        return self.api_call("admin.teams.settings.setDescription", params=kwargs)

    def admin_teams_settings_setDiscoverability(
        self,
        *,
        team_id: str,
        discoverability: str,
        **kwargs,
    ) -> SlackResponse:
        """An API method that allows admins to set the discoverability of a given workspace.

        https://docs.slack.dev/reference/methods/admin.teams.settings.setDiscoverability
        """
        kwargs.update({"team_id": team_id, "discoverability": discoverability})
        return self.api_call("admin.teams.settings.setDiscoverability", params=kwargs)

    def admin_teams_settings_setIcon(
        self,
        *,
        team_id: str,
        image_url: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the icon of a workspace.

        https://docs.slack.dev/reference/methods/admin.teams.settings.setIcon
        """
        kwargs.update({"team_id": team_id, "image_url": image_url})
        return self.api_call("admin.teams.settings.setIcon", http_verb="GET", params=kwargs)

    def admin_teams_settings_setName(
        self,
        *,
        team_id: str,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Set the name of a given workspace.

        https://docs.slack.dev/reference/methods/admin.teams.settings.setName
        """
        kwargs.update({"team_id": team_id, "name": name})
        return self.api_call("admin.teams.settings.setName", params=kwargs)

    def admin_usergroups_addChannels(
        self,
        *,
        channel_ids: Union[str, Sequence[str]],
        usergroup_id: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Add up to one hundred default channels to an IDP group.

        https://docs.slack.dev/reference/methods/admin.usergroups.addChannels
        """
        kwargs.update({"team_id": team_id, "usergroup_id": usergroup_id})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.usergroups.addChannels", params=kwargs)

    def admin_usergroups_addTeams(
        self,
        *,
        usergroup_id: str,
        team_ids: Union[str, Sequence[str]],
        auto_provision: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Associate one or more default workspaces with an organization-wide IDP group.

        https://docs.slack.dev/reference/methods/admin.usergroups.addTeams
        """
        kwargs.update({"usergroup_id": usergroup_id, "auto_provision": auto_provision})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        return self.api_call("admin.usergroups.addTeams", params=kwargs)

    def admin_usergroups_addUsers(
        self,
        *,
        id: str,
        users: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Add members to an existing organizational usergroup.

        This method is only available to Enterprise Grid organizations and to Enterprise+ workspaces with Admin API access.

        https://docs.slack.dev/reference/methods/admin.usergroups.addUsers

        Args:
            id: ID of the usergroup to add users to
            users: The encoded user IDs to add to the usergroup, provided as a JSON array or a comma-separated string.
        """
        kwargs.update({"id": id})
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        return self.api_call("admin.usergroups.addUsers", params=kwargs)

    def admin_usergroups_create(
        self,
        *,
        name: str,
        handle: Optional[str] = None,
        purpose: Optional[str] = None,
        is_visible: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a new organizational usergroup.

        This method is only available to Enterprise Grid organizations and to Enterprise+ workspaces with Admin API access.

        https://docs.slack.dev/reference/methods/admin.usergroups.create

        Args:
            name: Unique name for the usergroup
            handle: Optional handle used to mention the usergroup in channel, must be unique
            purpose: Optional purpose that describes what the usergroup is about
            is_visible: Configure whether or not this usergroup should be visible in the client. On an Enterprise+
              workspace usergroups are always visible, so `false` is rejected with `restricted_action`.
        """
        kwargs.update(
            {
                "name": name,
                "handle": handle,
                "purpose": purpose,
                "is_visible": is_visible,
            }
        )
        return self.api_call("admin.usergroups.create", params=kwargs)

    def admin_usergroups_fetch(
        self,
        *,
        id: str,
        **kwargs,
    ) -> SlackResponse:
        """Fetch an organizational usergroup.

        https://docs.slack.dev/reference/methods/admin.usergroups.fetch

        Args:
            id: ID of the usergroup to fetch
        """
        kwargs.update({"id": id})
        return self.api_call("admin.usergroups.fetch", params=kwargs)

    def admin_usergroups_listChannels(
        self,
        *,
        usergroup_id: str,
        include_num_members: Optional[bool] = None,
        team_id: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """List the channels linked to an org-level IDP group (user group).

        https://docs.slack.dev/reference/methods/admin.usergroups.listChannels
        """
        kwargs.update(
            {
                "usergroup_id": usergroup_id,
                "include_num_members": include_num_members,
                "team_id": team_id,
            }
        )
        return self.api_call("admin.usergroups.listChannels", params=kwargs)

    def admin_usergroups_removeChannels(
        self,
        *,
        usergroup_id: str,
        channel_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Remove one or more default channels from an org-level IDP group (user group).

        https://docs.slack.dev/reference/methods/admin.usergroups.removeChannels
        """
        kwargs.update({"usergroup_id": usergroup_id})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.usergroups.removeChannels", params=kwargs)

    def admin_usergroups_removeTeams(
        self,
        *,
        usergroup_id: str,
        team_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Remove one or more default workspaces from an organization-wide IDP Group or Admin Group.

        https://docs.slack.dev/reference/methods/admin.usergroups.removeTeams

        Args:
            usergroup_id: An encoded usergroup (IDP Group) ID.
            team_ids: A comma separated list of encoded team (workspace) IDs. Each workspace _MUST_ belong to the
              organization associated with the token.
        """
        kwargs.update({"usergroup_id": usergroup_id})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        return self.api_call("admin.usergroups.removeTeams", params=kwargs)

    def admin_usergroups_removeUsers(
        self,
        *,
        id: str,
        users: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Remove members from an existing organizational usergroup.

        This method is only available to Enterprise Grid organizations and to Enterprise+ workspaces with Admin API access.

        https://docs.slack.dev/reference/methods/admin.usergroups.removeUsers

        Args:
            id: ID of the usergroup to remove users from
            users: The encoded user IDs to remove from the usergroup, provided as a JSON array or a comma-separated
              string.
        """
        kwargs.update({"id": id})
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        return self.api_call("admin.usergroups.removeUsers", params=kwargs)

    def admin_usergroups_update(
        self,
        *,
        id: str,
        name: Optional[str] = None,
        handle: Optional[str] = None,
        description: Optional[str] = None,
        is_visible: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Update one or more properties of an existing organizational usergroup.

        https://docs.slack.dev/reference/methods/admin.usergroups.update

        Args:
            id: ID of the usergroup to update
            name: The name of the group.
            handle: The handle used for mentioning the group in a channel, must be unique.
            description: The usergroup's purpose or description.
            is_visible: Configure whether or not this usergroup should be visible in the client. On an Enterprise+
              workspace usergroups are always visible, so `false` is rejected with `restricted_action`.
        """
        kwargs.update(
            {
                "id": id,
                "name": name,
                "handle": handle,
                "description": description,
                "is_visible": is_visible,
            }
        )
        return self.api_call("admin.usergroups.update", params=kwargs)

    def admin_usergroups_uploadUsers(
        self,
        *,
        id: str,
        file: Optional[Union[str, bytes, IOBase]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Add members to an existing organizational usergroup in bulk via CSV upload.

        This method is only available to Enterprise Grid organizations and to Enterprise+ workspaces with Admin API access.

        https://docs.slack.dev/reference/methods/admin.usergroups.uploadUsers

        Args:
            id: ID of the usergroup to upload users to
            file: Csv of users to upload in format member id, email
        """
        kwargs.update({"id": id})
        if file is not None:
            return self.api_call("admin.usergroups.uploadUsers", files={"file": file}, data=kwargs)
        return self.api_call("admin.usergroups.uploadUsers", params=kwargs)

    def admin_users_access_pause(
        self,
        *,
        user_ids: Union[str, Sequence[str]],
        reason: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Pause access across the organization for up to 1,000 frontline members.

        Success means the request was queued, not that all updates have completed.

        https://docs.slack.dev/reference/methods/admin.users.access.pause

        Args:
            user_ids: IDs of frontline members in the authenticated organization. Valid users are queued; rejected IDs
              are returned in invalid_users.
            reason: Optional explanation for the access change.
        """
        kwargs.update({"reason": reason})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.users.access.pause", params=kwargs)

    def admin_users_access_resume(
        self,
        *,
        user_ids: Union[str, Sequence[str]],
        reason: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Resume access across the organization for up to 1,000 frontline members.

        Success means the request was queued, not that all updates have completed.

        https://docs.slack.dev/reference/methods/admin.users.access.resume

        Args:
            user_ids: IDs of frontline members in the authenticated organization. Valid users are queued; rejected IDs
              are returned in invalid_users.
            reason: Optional explanation for the access change.
        """
        kwargs.update({"reason": reason})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("admin.users.access.resume", params=kwargs)

    def admin_users_assign(
        self,
        *,
        team_id: str,
        user_id: str,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        is_restricted: Optional[bool] = None,
        is_ultra_restricted: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Add an Enterprise user to a workspace.

        https://docs.slack.dev/reference/methods/admin.users.assign
        """
        kwargs.update(
            {
                "team_id": team_id,
                "user_id": user_id,
                "is_restricted": is_restricted,
                "is_ultra_restricted": is_ultra_restricted,
            }
        )
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.users.assign", params=kwargs)

    def admin_users_deactivate(
        self,
        *,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Deactivate a user from an enterprise organization and all its workspaces.

        https://docs.slack.dev/reference/methods/admin.users.deactivate

        Args:
            user_id: The ID of the user to deactivate.
        """
        kwargs.update({"user_id": user_id})
        return self.api_call("admin.users.deactivate", params=kwargs)

    def admin_users_invite(
        self,
        *,
        team_id: str,
        email: str,
        channel_ids: Union[str, Sequence[str]],
        custom_message: Optional[str] = None,
        email_password_policy_enabled: Optional[bool] = None,
        guest_expiration_ts: Optional[Union[str, float]] = None,
        is_restricted: Optional[bool] = None,
        is_ultra_restricted: Optional[bool] = None,
        real_name: Optional[str] = None,
        resend: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Invite a user to a workspace.

        https://docs.slack.dev/reference/methods/admin.users.invite
        """
        kwargs.update(
            {
                "team_id": team_id,
                "email": email,
                "custom_message": custom_message,
                "email_password_policy_enabled": email_password_policy_enabled,
                "guest_expiration_ts": str(guest_expiration_ts) if guest_expiration_ts is not None else None,
                "is_restricted": is_restricted,
                "is_ultra_restricted": is_ultra_restricted,
                "real_name": real_name,
                "resend": resend,
            }
        )
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("admin.users.invite", params=kwargs)

    def admin_users_getExpiration(
        self,
        *,
        user_id: str,
        target_team: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Fetches the expiration timestamp for a guest.

        https://docs.slack.dev/reference/methods/admin.users.getExpiration
        """
        kwargs.update({"user_id": user_id, "target_team": target_team})
        return self.api_call("admin.users.getExpiration", http_verb="GET", params=kwargs)

    def admin_users_list(
        self,
        *,
        team_id: Optional[str] = None,
        include_deactivated_user_workspaces: Optional[bool] = None,
        is_active: Optional[bool] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        include_admins: Optional[bool] = None,
        include_owners: Optional[bool] = None,
        only_guests: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """List users on a workspace.

        https://docs.slack.dev/reference/methods/admin.users.list
        """
        kwargs.update(
            {
                "team_id": team_id,
                "include_deactivated_user_workspaces": include_deactivated_user_workspaces,
                "is_active": is_active,
                "cursor": cursor,
                "limit": limit,
                "include_admins": include_admins,
                "include_owners": include_owners,
                "only_guests": only_guests,
            }
        )
        return self.api_call("admin.users.list", params=kwargs)

    def admin_users_remove(
        self,
        *,
        team_id: str,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Remove a user from a workspace.

        https://docs.slack.dev/reference/methods/admin.users.remove
        """
        kwargs.update({"team_id": team_id, "user_id": user_id})
        return self.api_call("admin.users.remove", params=kwargs)

    def admin_users_setAdmin(
        self,
        *,
        team_id: str,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Set an existing regular user or owner to be a workspace or org admin.

        https://docs.slack.dev/reference/methods/admin.users.setAdmin
        """
        kwargs.update({"team_id": team_id, "user_id": user_id})
        return self.api_call("admin.users.setAdmin", params=kwargs)

    def admin_users_setExpiration(
        self,
        *,
        expiration_ts: int,
        user_id: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set an expiration for a guest user.

        https://docs.slack.dev/reference/methods/admin.users.setExpiration
        """
        kwargs.update({"expiration_ts": expiration_ts, "team_id": team_id, "user_id": user_id})
        return self.api_call("admin.users.setExpiration", params=kwargs)

    def admin_users_setOwner(
        self,
        *,
        team_id: str,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Set an existing regular user or admin to be a workspace or org owner.

        https://docs.slack.dev/reference/methods/admin.users.setOwner
        """
        kwargs.update({"team_id": team_id, "user_id": user_id})
        return self.api_call("admin.users.setOwner", params=kwargs)

    def admin_users_setRegular(
        self,
        *,
        team_id: str,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Set an existing guest user, admin user, or owner to be a regular user.

        https://docs.slack.dev/reference/methods/admin.users.setRegular
        """
        kwargs.update({"team_id": team_id, "user_id": user_id})
        return self.api_call("admin.users.setRegular", params=kwargs)

    def admin_workflows_search(
        self,
        *,
        app_id: Optional[str] = None,
        collaborator_ids: Optional[Union[str, Sequence[str]]] = None,
        cursor: Optional[str] = None,
        is_sales_elevate: Optional[bool] = None,
        limit: Optional[int] = None,
        no_collaborators: Optional[bool] = None,
        num_trigger_ids: Optional[int] = None,
        publish_status: Optional[str] = None,
        query: Optional[str] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        source: Optional[str] = None,
        step_function_ids: Optional[Union[str, Sequence[str]]] = None,
        trigger_type_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Search workflows within the team or enterprise.

        https://docs.slack.dev/reference/methods/admin.workflows.search
        """
        if collaborator_ids is not None:
            if isinstance(collaborator_ids, (list, tuple)):
                kwargs.update({"collaborator_ids": ",".join(collaborator_ids)})
            else:
                kwargs.update({"collaborator_ids": collaborator_ids})
        if step_function_ids is not None:
            if isinstance(step_function_ids, (list, tuple)):
                kwargs.update({"step_function_ids": ",".join(step_function_ids)})
            else:
                kwargs.update({"step_function_ids": step_function_ids})
        kwargs.update(
            {
                "app_id": app_id,
                "cursor": cursor,
                "is_sales_elevate": is_sales_elevate,
                "limit": limit,
                "no_collaborators": no_collaborators,
                "num_trigger_ids": num_trigger_ids,
                "publish_status": publish_status,
                "query": query,
                "sort": sort,
                "sort_dir": sort_dir,
                "source": source,
                "trigger_type_id": trigger_type_id,
            }
        )
        return self.api_call("admin.workflows.search", params=kwargs)

    def admin_workflows_permissions_lookup(
        self,
        *,
        workflow_ids: Union[str, Sequence[str]],
        max_workflow_triggers: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Look up the permissions for a set of workflows.

        https://docs.slack.dev/reference/methods/admin.workflows.permissions.lookup
        """
        if isinstance(workflow_ids, (list, tuple)):
            kwargs.update({"workflow_ids": ",".join(workflow_ids)})
        else:
            kwargs.update({"workflow_ids": workflow_ids})
        kwargs.update(
            {
                "max_workflow_triggers": max_workflow_triggers,
            }
        )
        return self.api_call("admin.workflows.permissions.lookup", params=kwargs)

    def admin_workflows_collaborators_add(
        self,
        *,
        collaborator_ids: Union[str, Sequence[str]],
        workflow_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Add collaborators to workflows within the team or enterprise.

        https://docs.slack.dev/reference/methods/admin.workflows.collaborators.add
        """
        if isinstance(collaborator_ids, (list, tuple)):
            kwargs.update({"collaborator_ids": ",".join(collaborator_ids)})
        else:
            kwargs.update({"collaborator_ids": collaborator_ids})
        if isinstance(workflow_ids, (list, tuple)):
            kwargs.update({"workflow_ids": ",".join(workflow_ids)})
        else:
            kwargs.update({"workflow_ids": workflow_ids})
        return self.api_call("admin.workflows.collaborators.add", params=kwargs)

    def admin_workflows_collaborators_remove(
        self,
        *,
        collaborator_ids: Union[str, Sequence[str]],
        workflow_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Remove collaborators from workflows within the team or enterprise.

        https://docs.slack.dev/reference/methods/admin.workflows.collaborators.remove
        """
        if isinstance(collaborator_ids, (list, tuple)):
            kwargs.update({"collaborator_ids": ",".join(collaborator_ids)})
        else:
            kwargs.update({"collaborator_ids": collaborator_ids})
        if isinstance(workflow_ids, (list, tuple)):
            kwargs.update({"workflow_ids": ",".join(workflow_ids)})
        else:
            kwargs.update({"workflow_ids": workflow_ids})
        return self.api_call("admin.workflows.collaborators.remove", params=kwargs)

    def admin_workflows_triggers_types_permissions_lookup(
        self,
        *,
        trigger_type_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """List the permissions for using each trigger type.

        https://docs.slack.dev/reference/methods/admin.workflows.triggers.types.permissions.lookup

        Args:
            trigger_type_ids: The trigger type IDs for which to get the permissions.
        """
        if isinstance(trigger_type_ids, (list, tuple)):
            kwargs.update({"trigger_type_ids": ",".join(trigger_type_ids)})
        else:
            kwargs.update({"trigger_type_ids": trigger_type_ids})
        return self.api_call("admin.workflows.triggers.types.permissions.lookup", params=kwargs)

    def admin_workflows_unpublish(
        self,
        *,
        workflow_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Unpublish workflows within the team or enterprise.

        https://docs.slack.dev/reference/methods/admin.workflows.unpublish
        """
        if isinstance(workflow_ids, (list, tuple)):
            kwargs.update({"workflow_ids": ",".join(workflow_ids)})
        else:
            kwargs.update({"workflow_ids": workflow_ids})
        return self.api_call("admin.workflows.unpublish", params=kwargs)

    def agents_conversations_archive(
        self,
        *,
        channel_id: str,
        summary_message_ts: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Archive a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.archive
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "summary_message_ts": summary_message_ts,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.archive", json=kwargs)

    def agents_conversations_create(
        self,
        *,
        name: str,
        team_id: Optional[str] = None,
        session_id: Optional[str] = None,
        is_private: Optional[bool] = None,
        origin_channel_id: Optional[str] = None,
        origin_message_ts: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a dedicated code channel for an agent session.

        https://docs.slack.dev/reference/methods/agents.conversations.create
        """
        kwargs.update(
            {
                "team_id": team_id,
                "session_id": session_id,
                "name": name,
                "is_private": is_private,
                "origin_channel_id": origin_channel_id,
                "origin_message_ts": origin_message_ts,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.create", json=kwargs)

    def agents_conversations_getCanvas(
        self,
        *,
        channel: str,
        canvas_id: str,
        content_format: Optional[str] = None,
        include_resolved: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Fetch a canvas attached to a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.getCanvas
        """
        kwargs.update(
            {
                "channel": channel,
                "canvas_id": canvas_id,
                "content_format": content_format,
                "include_resolved": include_resolved,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.getCanvas", json=kwargs)

    def agents_conversations_listViews(
        self,
        *,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """List the views currently attached to a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.listViews
        """
        kwargs.update({"channel_id": channel_id})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.listViews", json=kwargs)

    def agents_conversations_removeView(
        self,
        *,
        channel_id: str,
        view_key: Optional[str] = None,
        view_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Remove a view from a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.removeView
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "view_key": view_key,
                "view_id": view_id,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.removeView", json=kwargs)

    def agents_conversations_setCanvasContent(
        self,
        *,
        channel: str,
        canvas_id: str,
        content: str,
        **kwargs,
    ) -> SlackResponse:
        """Replace the full markdown content of a plan canvas attached to a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.setCanvasContent
        """
        kwargs.update(
            {
                "channel": channel,
                "canvas_id": canvas_id,
                "content": content,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.setCanvasContent", json=kwargs)

    def agents_conversations_setCommands(
        self,
        *,
        channel_id: str,
        commands: Sequence[Dict],
        **kwargs,
    ) -> SlackResponse:
        """Register the set of agent-defined slash commands for the calling agent in a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.setCommands
        """
        kwargs.update(
            {
                "commands": commands,
                "channel_id": channel_id,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.setCommands", json=kwargs)

    def agents_conversations_setProperties(
        self,
        *,
        channel_id: str,
        code_channel: Optional[Dict] = None,
        agent_resource: Optional[Dict] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set properties on a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.setProperties
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "code_channel": code_channel,
                "agent_resource": agent_resource,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.setProperties", json=kwargs)

    def agents_conversations_setView(
        self,
        *,
        channel_id: str,
        type: Optional[str] = None,
        view_key: Optional[str] = None,
        content: Optional[str] = None,
        file_id: Optional[str] = None,
        blocks: Optional[Sequence[Union[Dict, Block]]] = None,
        canvas_id: Optional[str] = None,
        list_id: Optional[str] = None,
        access_level: Optional[str] = None,
        agent_content_hash: Optional[str] = None,
        pr_url: Optional[str] = None,
        base_branch: Optional[str] = None,
        head_branch: Optional[str] = None,
        name: Optional[str] = None,
        csp: Optional[Dict] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create or update a view in a code channel.

        https://docs.slack.dev/reference/methods/agents.conversations.setView
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "type": type,
                "view_key": view_key,
                "content": content,
                "file_id": file_id,
                "blocks": blocks,
                "canvas_id": canvas_id,
                "list_id": list_id,
                "access_level": access_level,
                "agent_content_hash": agent_content_hash,
                "pr_url": pr_url,
                "base_branch": base_branch,
                "head_branch": head_branch,
                "name": name,
                "csp": csp,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.conversations.setView", json=kwargs)

    def agents_sessions_rename(
        self,
        *,
        channel_id: str,
        title: str,
        thread_ts: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Rename an agent session.

        https://docs.slack.dev/reference/methods/agents.sessions.rename
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "title": title,
                "thread_ts": thread_ts,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.sessions.rename", json=kwargs)

    def agents_sessions_setStatus(
        self,
        *,
        channel_id: str,
        status: str,
        thread_ts: Optional[str] = None,
        title: Optional[str] = None,
        initiator_user_id: Optional[str] = None,
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        username: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set an agent session's lifecycle status, creating the session if needed.

        https://docs.slack.dev/reference/methods/agents.sessions.setStatus
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "status": status,
                "thread_ts": thread_ts,
                "title": title,
                "initiator_user_id": initiator_user_id,
                "icon_emoji": icon_emoji,
                "icon_url": icon_url,
                "username": username,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("agents.sessions.setStatus", json=kwargs)

    def api_test(
        self,
        *,
        error: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Checks API calling code.

        https://docs.slack.dev/reference/methods/api.test
        """
        kwargs.update({"error": error})
        return self.api_call("api.test", params=kwargs)

    def apps_auth_external_delete(
        self,
        *,
        app_id: Optional[str] = None,
        provider_key: Optional[str] = None,
        external_token_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Delete external auth tokens only on the Slack side.

        https://docs.slack.dev/reference/methods/apps.auth.external.delete

        Args:
            app_id: The id of the app whose tokens you want to delete
            provider_key: The provider key of the provider whose tokens you want to delete
            external_token_id: The id of the token that you want to delete
        """
        kwargs.update(
            {
                "app_id": app_id,
                "provider_key": provider_key,
                "external_token_id": external_token_id,
            }
        )
        return self.api_call("apps.auth.external.delete", params=kwargs)

    def apps_auth_external_get(
        self,
        *,
        external_token_id: str,
        force_refresh: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get the access token for the provided token ID.

        https://docs.slack.dev/reference/methods/apps.auth.external.get

        Args:
            external_token_id: The id of the token you want to get the token for
            force_refresh: Always refresh existing token before returning even when the token has not expired
        """
        kwargs.update(
            {
                "external_token_id": external_token_id,
                "force_refresh": force_refresh,
            }
        )
        return self.api_call("apps.auth.external.get", params=kwargs)

    def apps_collaborators_add(
        self,
        *,
        app_id: str,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Add a collaborator to a managed app.

        https://docs.slack.dev/reference/methods/apps.collaborators.add

        Args:
            app_id: The ID of the app to add the collaborator to.
            user_id: The ID of the user to add as a collaborator.
        """
        kwargs.update(
            {
                "app_id": app_id,
                "user_id": user_id,
            }
        )
        return self.api_call("apps.collaborators.add", params=kwargs)

    def apps_collaborators_list(
        self,
        *,
        app_id: str,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List collaborators for a managed app.

        https://docs.slack.dev/reference/methods/apps.collaborators.list

        Args:
            app_id: The ID of the app to list collaborators for.
            limit: The maximum number of items to return. Must be between 1 - 1000 both inclusive.
            cursor: Set `cursor` to `next_cursor` returned by the previous call to list items in the next page
        """
        kwargs.update(
            {
                "app_id": app_id,
                "limit": limit,
                "cursor": cursor,
            }
        )
        return self.api_call("apps.collaborators.list", params=kwargs)

    def apps_collaborators_remove(
        self,
        *,
        app_id: str,
        user_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Remove a collaborator from a managed app.

        https://docs.slack.dev/reference/methods/apps.collaborators.remove

        Args:
            app_id: The ID of the app the user is a collaborator on.
            user_id: The ID of the user to remove as a collaborator.
        """
        kwargs.update(
            {
                "app_id": app_id,
                "user_id": user_id,
            }
        )
        return self.api_call("apps.collaborators.remove", params=kwargs)

    def apps_connectManager(
        self,
        *,
        app_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Connect an existing app to the calling manager app so the manager app can configure it.

        The calling user must be an owner of the app being connected.

        https://docs.slack.dev/reference/methods/apps.connectManager

        Args:
            app_id: The ID of the app to connect to the calling manager app.
        """
        kwargs.update({"app_id": app_id})
        return self.api_call("apps.connectManager", params=kwargs)

    def apps_connections_open(
        self,
        *,
        app_token: str,
        **kwargs,
    ) -> SlackResponse:
        """Generate a temporary Socket Mode WebSocket URL for your app.

        Your app connects to this URL to receive events and interactive payloads.
        https://docs.slack.dev/reference/methods/apps.connections.open
        """
        kwargs.update({"token": app_token})
        return self.api_call("apps.connections.open", http_verb="POST", params=kwargs)

    def apps_disconnectManager(
        self,
        *,
        app_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Disconnect the manager app from a managed app so it is no longer managed.

        The managed app's developer regains full control.

        https://docs.slack.dev/reference/methods/apps.disconnectManager

        Args:
            app_id: The ID of the managed app to disconnect from its manager.
        """
        kwargs.update({"app_id": app_id})
        return self.api_call("apps.disconnectManager", params=kwargs)

    def apps_event_authorizations_list(
        self,
        *,
        event_context: str,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get a list of authorizations for the given event context.

        Each authorization represents an app installation that the event is visible to.
        https://docs.slack.dev/reference/methods/apps.event.authorizations.list
        """
        kwargs.update({"event_context": event_context, "cursor": cursor, "limit": limit})
        return self.api_call("apps.event.authorizations.list", params=kwargs)

    def apps_icon_set(
        self,
        *,
        app_id: str,
        file: Optional[Union[str, bytes, IOBase]] = None,
        url: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Sets the app icon.

        https://docs.slack.dev/reference/methods/apps.icon.set

        Args:
            app_id: The ID of the app whose icon you want to set.
            file: File contents via `multipart/form-data`
            url: URL of a publicly hosted image
        """
        if file is None and url is None:
            raise e.SlackRequestError("Either file or url must be provided.")
        kwargs.update({"app_id": app_id, "url": url})
        if file is not None:
            return self.api_call("apps.icon.set", files={"file": file}, data=kwargs)
        return self.api_call("apps.icon.set", params=kwargs)

    def apps_managed_permissions_set(
        self,
        *,
        app_id: str,
        permissions: str,
        **kwargs,
    ) -> SlackResponse:
        """Set who can interact with a managed app.

        https://docs.slack.dev/reference/methods/apps.managed.permissions.set

        Args:
            app_id: Encoded ID of the managed app to configure
            permissions: Who can interact with the app. Use everyone to allow all members, or app_owner to restrict access
                to the app's owner.
        """
        kwargs.update({"app_id": app_id, "permissions": permissions})
        return self.api_call("apps.managed.permissions.set", params=kwargs)

    def apps_managed_teamAccess_revoke(
        self,
        *,
        app_id: str,
        team_ids: Union[str, Sequence[str]],
        exclude_future_workspaces: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revoke a managed app's access to workspaces in an org.

        The app stays installed on the org, and only the workspace grants named in `team_ids` are removed.

        https://docs.slack.dev/reference/methods/apps.managed.teamAccess.revoke

        Args:
            app_id: Encoded ID of the managed app to revoke workspace access from. Must be an app the calling manager app
                manages.
            team_ids: The workspaces to revoke the app's access on. Workspace IDs only: an enterprise ID is rejected, so this
                method can never revoke the app across the whole org, and it never clears the org-wide install or the setting
                that grants workspaces created later. A workspace the app has no grant on is accepted and ignored, so the
                same request can safely be sent again.
            exclude_future_workspaces: Set to `true` to also stop the app being granted automatically on workspaces created
                later. An org-wide `apps.managedInstall` marks the app for that, and revoking workspaces does not undo it, so
                an app revoked everywhere otherwise comes back on the next workspace the org creates. Applied before any
                grant is removed, so a failed request leaves the app's current grants untouched and is safe to retry.
        """
        kwargs.update({"app_id": app_id, "exclude_future_workspaces": exclude_future_workspaces})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        return self.api_call("apps.managed.teamAccess.revoke", params=kwargs)

    def apps_managedInstall(
        self,
        *,
        app_id: str,
        team_id: Optional[str] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        exclude_future_workspaces: Optional[bool] = None,
        bot_scopes: Optional[Union[str, Sequence[str]]] = None,
        user_scopes: Optional[Union[str, Sequence[str]]] = None,
        request_approval: Optional[bool] = None,
        approval_request_reason: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Install a managed app on behalf of a manager app.

        https://docs.slack.dev/reference/methods/apps.managedInstall

        Args:
            team_id: When called with an org token, one can specify a single workspace within that org to create a grant on,
                or provide the enterprise ID to grant to all workspaces. Mutually exclusive with `team_ids`. This field will
                be ignored if the API call is sent using a workspace-level token.
            team_ids: When called with an org token, the workspaces within that org to create grants on. Workspace IDs only:
                unlike `team_id`, an enterprise ID is rejected, so this argument can never fan the install out to the whole
                org and never marks the app for future workspaces. Mutually exclusive with `team_id`. Ignored if the API call
                is sent using a workspace-level token.
            exclude_future_workspaces: Only applies when the install grants the app to every workspace in the org (an org
                token with no `team_id`, or the enterprise ID passed as `team_id`). By default such an install also marks the
                app to be granted automatically on workspaces created later. Set to `true` to grant only the workspaces that
                exist now, leaving later ones to a subsequent `apps.managedInstall` call. Ignored when `team_id` names a
                single workspace or when `team_ids` is used, neither of which grants future workspaces.
            bot_scopes: List of bot scopes to request for the managed app. Must be a subset of the app's configured bot
                scopes. Defaults to all configured bot scopes if omitted.
            user_scopes: List of user scopes to request for the managed app, for a user token issued to the calling user.
                Must be a subset of the app's configured user scopes. Defaults to all configured user scopes if omitted. Only
                for manager apps enabled for user scopes, and only with a user token: rejected with
                `user_scopes_not_allowed_for_bot_token` on a bot token.
            request_approval: Set to `true` to file an admin approval request for the calling user when the install would
                return `app_approval_request_eligible`; returns `app_approval_request_pending` with `request_id` instead.
                Scope and app errors are checked first. User tokens only.
            approval_request_reason: Reason shown to admins on the request filed by `request_approval`. Plain text: `<` and
                `>` are rejected. Defaults to one naming the manager app and the user.
        """
        kwargs.update(
            {
                "app_id": app_id,
                "team_id": team_id,
                "exclude_future_workspaces": exclude_future_workspaces,
                "request_approval": request_approval,
                "approval_request_reason": approval_request_reason,
            }
        )
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        if isinstance(bot_scopes, (list, tuple)):
            kwargs.update({"bot_scopes": ",".join(bot_scopes)})
        else:
            kwargs.update({"bot_scopes": bot_scopes})
        if isinstance(user_scopes, (list, tuple)):
            kwargs.update({"user_scopes": ",".join(user_scopes)})
        else:
            kwargs.update({"user_scopes": user_scopes})
        return self.api_call("apps.managedInstall", params=kwargs)

    def apps_uninstall(
        self,
        *,
        client_id: str,
        client_secret: str,
        **kwargs,
    ) -> SlackResponse:
        """Uninstalls your app from a workspace.

        https://docs.slack.dev/reference/methods/apps.uninstall
        """
        kwargs.update({"client_id": client_id, "client_secret": client_secret})
        return self.api_call("apps.uninstall", params=kwargs)

    def apps_manifest_create(
        self,
        *,
        manifest: Union[str, Dict[str, Any]],
        **kwargs,
    ) -> SlackResponse:
        """Create an app from an app manifest.

        https://docs.slack.dev/reference/methods/apps.manifest.create
        """
        if isinstance(manifest, str):
            kwargs.update({"manifest": manifest})
        else:
            kwargs.update({"manifest": json.dumps(manifest)})
        return self.api_call("apps.manifest.create", params=kwargs)

    def apps_manifest_delete(
        self,
        *,
        app_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Permanently deletes an app created through app manifests.

        https://docs.slack.dev/reference/methods/apps.manifest.delete
        """
        kwargs.update({"app_id": app_id})
        return self.api_call("apps.manifest.delete", params=kwargs)

    def apps_manifest_export(
        self,
        *,
        app_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Export an app manifest from an existing app.

        https://docs.slack.dev/reference/methods/apps.manifest.export
        """
        kwargs.update({"app_id": app_id})
        return self.api_call("apps.manifest.export", params=kwargs)

    def apps_manifest_update(
        self,
        *,
        app_id: str,
        manifest: Union[str, Dict[str, Any]],
        **kwargs,
    ) -> SlackResponse:
        """Update an app from an app manifest.

        https://docs.slack.dev/reference/methods/apps.manifest.update
        """
        if isinstance(manifest, str):
            kwargs.update({"manifest": manifest})
        else:
            kwargs.update({"manifest": json.dumps(manifest)})
        kwargs.update({"app_id": app_id})
        return self.api_call("apps.manifest.update", params=kwargs)

    def apps_manifest_validate(
        self,
        *,
        manifest: Union[str, Dict[str, Any]],
        app_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Validate an app manifest.

        https://docs.slack.dev/reference/methods/apps.manifest.validate
        """
        if isinstance(manifest, str):
            kwargs.update({"manifest": manifest})
        else:
            kwargs.update({"manifest": json.dumps(manifest)})
        kwargs.update({"app_id": app_id})
        return self.api_call("apps.manifest.validate", params=kwargs)

    def apps_user_connection_update(
        self,
        *,
        user_id: str,
        status: str,
        **kwargs,
    ) -> SlackResponse:
        """Updates the connection status between a user and an app.

        https://docs.slack.dev/reference/methods/apps.user.connection.update
        """
        kwargs.update({"user_id": user_id, "status": status})
        return self.api_call("apps.user.connection.update", params=kwargs)

    def apps_user_connection_bulkUpdate(
        self,
        *,
        connected_user_ids: Optional[Union[str, Sequence[str]]] = None,
        disconnected_user_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Updates the connection status between an app and many users in one call, for backfilling an existing user base.

        https://docs.slack.dev/reference/methods/apps.user.connection.bulkUpdate
        """
        if isinstance(connected_user_ids, (list, tuple)):
            kwargs.update({"connected_user_ids": ",".join(connected_user_ids)})
        else:
            kwargs.update({"connected_user_ids": connected_user_ids})
        if isinstance(disconnected_user_ids, (list, tuple)):
            kwargs.update({"disconnected_user_ids": ",".join(disconnected_user_ids)})
        else:
            kwargs.update({"disconnected_user_ids": disconnected_user_ids})
        return self.api_call("apps.user.connection.bulkUpdate", params=kwargs)

    def apps_user_connection_requestAuth(
        self,
        *,
        primary_provider: Union[str, Dict[str, Any]],
        trigger_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Opens or updates a standardized authentication modal for the calling app.

        https://docs.slack.dev/reference/methods/apps.user.connection.requestAuth
        """
        kwargs.update({"trigger_id": trigger_id, "user_id": user_id})
        if isinstance(primary_provider, str):
            kwargs.update({"primary_provider": primary_provider})
        else:
            kwargs.update({"primary_provider": json.dumps(primary_provider)})
        return self.api_call("apps.user.connection.requestAuth", params=kwargs)

    def tooling_tokens_rotate(
        self,
        *,
        refresh_token: str,
        **kwargs,
    ) -> SlackResponse:
        """Exchanges a refresh token for a new app configuration token.

        https://docs.slack.dev/reference/methods/tooling.tokens.rotate
        """
        kwargs.update({"refresh_token": refresh_token})
        return self.api_call("tooling.tokens.rotate", params=kwargs)

    def assistant_search_context(
        self,
        *,
        query: str,
        action_token: Optional[str] = None,
        channel_types: Optional[Union[str, Sequence[str]]] = None,
        content_types: Optional[Union[str, Sequence[str]]] = None,
        include_bots: Optional[bool] = None,
        include_deleted_users: Optional[bool] = None,
        before: Optional[int] = None,
        after: Optional[int] = None,
        include_context_messages: Optional[bool] = None,
        context_channel_id: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        include_message_blocks: Optional[bool] = None,
        highlight: Optional[bool] = None,
        term_clauses: Optional[Sequence[str]] = None,
        modifiers: Optional[str] = None,
        include_archived_channels: Optional[bool] = None,
        disable_semantic_search: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Searches messages, files, channels and users across your Slack organization.

        https://docs.slack.dev/reference/methods/assistant.search.context
        """
        kwargs.update(
            {
                "query": query,
                "action_token": action_token,
                "include_bots": include_bots,
                "include_deleted_users": include_deleted_users,
                "before": before,
                "after": after,
                "include_context_messages": include_context_messages,
                "context_channel_id": context_channel_id,
                "cursor": cursor,
                "limit": limit,
                "sort": sort,
                "sort_dir": sort_dir,
                "include_message_blocks": include_message_blocks,
                "highlight": highlight,
                "modifiers": modifiers,
                "include_archived_channels": include_archived_channels,
                "disable_semantic_search": disable_semantic_search,
            }
        )
        if isinstance(channel_types, (list, tuple)):
            kwargs.update({"channel_types": ",".join(channel_types)})
        else:
            kwargs.update({"channel_types": channel_types})
        if isinstance(content_types, (list, tuple)):
            kwargs.update({"content_types": ",".join(content_types)})
        else:
            kwargs.update({"content_types": content_types})
        if term_clauses is not None:
            kwargs.update({"term_clauses": json.dumps(term_clauses)})
        return self.api_call("assistant.search.context", params=kwargs)

    def assistant_search_info(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Returns search capabilities on a given team.

        https://docs.slack.dev/reference/methods/assistant.search.info
        """
        return self.api_call("assistant.search.info", params=kwargs)

    def assistant_threads_setStatus(
        self,
        *,
        channel_id: str,
        thread_ts: str,
        status: str,
        loading_messages: Optional[List[str]] = None,
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        username: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the status for an AI assistant thread.

        https://docs.slack.dev/reference/methods/assistant.threads.setStatus
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "thread_ts": thread_ts,
                "status": status,
                "loading_messages": loading_messages,
                "icon_emoji": icon_emoji,
                "icon_url": icon_url,
                "username": username,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("assistant.threads.setStatus", json=kwargs)

    def assistant_threads_setTitle(
        self,
        *,
        channel_id: str,
        thread_ts: str,
        title: str,
        **kwargs,
    ) -> SlackResponse:
        """Set the title for the given assistant thread.

        https://docs.slack.dev/reference/methods/assistant.threads.setTitle
        """
        kwargs.update({"channel_id": channel_id, "thread_ts": thread_ts, "title": title})
        return self.api_call("assistant.threads.setTitle", params=kwargs)

    def assistant_threads_setSuggestedPrompts(
        self,
        *,
        channel_id: str,
        thread_ts: Optional[str] = None,
        title: Optional[str] = None,
        prompts: List[Dict[str, str]],
        **kwargs,
    ) -> SlackResponse:
        """Set suggested prompts for the given assistant thread.

        https://docs.slack.dev/reference/methods/assistant.threads.setSuggestedPrompts
        """
        kwargs.update({"channel_id": channel_id, "prompts": prompts})
        if thread_ts is not None:
            kwargs.update({"thread_ts": thread_ts})
        if title is not None:
            kwargs.update({"title": title})
        return self.api_call("assistant.threads.setSuggestedPrompts", json=kwargs)

    def auth_revoke(
        self,
        *,
        test: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revokes a token.

        https://docs.slack.dev/reference/methods/auth.revoke
        """
        kwargs.update({"test": test})
        return self.api_call("auth.revoke", http_verb="GET", params=kwargs)

    def auth_test(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Checks authentication & identity.

        https://docs.slack.dev/reference/methods/auth.test
        """
        return self.api_call("auth.test", params=kwargs)

    def auth_teams_list(
        self,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        include_icon: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """List the workspaces a token can access.

        https://docs.slack.dev/reference/methods/auth.teams.list
        """
        kwargs.update({"cursor": cursor, "limit": limit, "include_icon": include_icon})
        return self.api_call("auth.teams.list", params=kwargs)

    def blocks_validate(
        self,
        *,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        message: Optional[Union[str, Dict]] = None,
        view: Optional[Union[str, Dict, View]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Validates an array of blocks, or a message or view payload.

        Provide exactly one of ``blocks``, ``message``, or ``view``.
        https://docs.slack.dev/reference/methods/blocks.validate
        """
        if blocks is not None:
            if isinstance(blocks, str):
                kwargs.update({"blocks": blocks})
            else:
                kwargs.update({"blocks": json.dumps([b.to_dict() if isinstance(b, Block) else b for b in blocks])})
        if message is not None:
            kwargs.update({"message": message if isinstance(message, str) else json.dumps(message)})
        if view is not None:
            if isinstance(view, View):
                kwargs.update({"view": json.dumps(view.to_dict())})
            else:
                kwargs.update({"view": view if isinstance(view, str) else json.dumps(view)})
        return self.api_call("blocks.validate", params=kwargs)

    def bookmarks_add(
        self,
        *,
        channel_id: str,
        title: str,
        type: str,
        emoji: Optional[str] = None,
        entity_id: Optional[str] = None,
        link: Optional[str] = None,  # include when type is 'link'
        parent_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Add bookmark to a channel.

        https://docs.slack.dev/reference/methods/bookmarks.add
        """
        kwargs.update(
            {
                "channel_id": channel_id,
                "title": title,
                "type": type,
                "emoji": emoji,
                "entity_id": entity_id,
                "link": link,
                "parent_id": parent_id,
            }
        )
        return self.api_call("bookmarks.add", http_verb="POST", params=kwargs)

    def bookmarks_edit(
        self,
        *,
        bookmark_id: str,
        channel_id: str,
        emoji: Optional[str] = None,
        link: Optional[str] = None,
        title: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Edit bookmark.

        https://docs.slack.dev/reference/methods/bookmarks.edit
        """
        kwargs.update(
            {
                "bookmark_id": bookmark_id,
                "channel_id": channel_id,
                "emoji": emoji,
                "link": link,
                "title": title,
            }
        )
        return self.api_call("bookmarks.edit", http_verb="POST", params=kwargs)

    def bookmarks_list(
        self,
        *,
        channel_id: str,
        include_folders: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """List bookmark for the channel.

        https://docs.slack.dev/reference/methods/bookmarks.list
        """
        kwargs.update({"channel_id": channel_id, "include_folders": include_folders})
        return self.api_call("bookmarks.list", http_verb="POST", params=kwargs)

    def bookmarks_remove(
        self,
        *,
        bookmark_id: str,
        channel_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Remove bookmark from the channel.

        https://docs.slack.dev/reference/methods/bookmarks.remove
        """
        kwargs.update({"bookmark_id": bookmark_id, "channel_id": channel_id})
        return self.api_call("bookmarks.remove", http_verb="POST", params=kwargs)

    def bots_info(
        self,
        *,
        bot: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about a bot user.

        https://docs.slack.dev/reference/methods/bots.info
        """
        kwargs.update({"bot": bot, "team_id": team_id})
        return self.api_call("bots.info", http_verb="GET", params=kwargs)

    def calls_add(
        self,
        *,
        external_unique_id: str,
        join_url: str,
        created_by: Optional[str] = None,
        date_start: Optional[int] = None,
        desktop_app_join_url: Optional[str] = None,
        external_display_id: Optional[str] = None,
        title: Optional[str] = None,
        users: Optional[Union[str, Sequence[Dict[str, str]]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Registers a new Call.

        https://docs.slack.dev/reference/methods/calls.add
        """
        kwargs.update(
            {
                "external_unique_id": external_unique_id,
                "join_url": join_url,
                "created_by": created_by,
                "date_start": date_start,
                "desktop_app_join_url": desktop_app_join_url,
                "external_display_id": external_display_id,
                "title": title,
            }
        )
        _update_call_participants(
            kwargs,
            users if users is not None else kwargs.get("users"),  # type: ignore[arg-type]
        )
        return self.api_call("calls.add", http_verb="POST", params=kwargs)

    def calls_end(
        self,
        *,
        id: str,
        duration: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Ends a Call.

        https://docs.slack.dev/reference/methods/calls.end
        """
        kwargs.update({"id": id, "duration": duration})
        return self.api_call("calls.end", http_verb="POST", params=kwargs)

    def calls_info(
        self,
        *,
        id: str,
        **kwargs,
    ) -> SlackResponse:
        """Returns information about a Call.

        https://docs.slack.dev/reference/methods/calls.info
        """
        kwargs.update({"id": id})
        return self.api_call("calls.info", http_verb="POST", params=kwargs)

    def calls_participants_add(
        self,
        *,
        id: str,
        users: Union[str, Sequence[Dict[str, str]]],
        **kwargs,
    ) -> SlackResponse:
        """Registers new participants added to a Call.

        https://docs.slack.dev/reference/methods/calls.participants.add
        """
        kwargs.update({"id": id})
        _update_call_participants(kwargs, users)
        return self.api_call("calls.participants.add", http_verb="POST", params=kwargs)

    def calls_participants_remove(
        self,
        *,
        id: str,
        users: Union[str, Sequence[Dict[str, str]]],
        **kwargs,
    ) -> SlackResponse:
        """Registers participants removed from a Call.

        https://docs.slack.dev/reference/methods/calls.participants.remove
        """
        kwargs.update({"id": id})
        _update_call_participants(kwargs, users)
        return self.api_call("calls.participants.remove", http_verb="POST", params=kwargs)

    def calls_update(
        self,
        *,
        id: str,
        desktop_app_join_url: Optional[str] = None,
        join_url: Optional[str] = None,
        title: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Updates information about a Call.

        https://docs.slack.dev/reference/methods/calls.update
        """
        kwargs.update(
            {
                "id": id,
                "desktop_app_join_url": desktop_app_join_url,
                "join_url": join_url,
                "title": title,
            }
        )
        return self.api_call("calls.update", http_verb="POST", params=kwargs)

    def canvases_create(
        self,
        *,
        title: Optional[str] = None,
        document_content: Optional[Dict[str, str]] = None,
        channel_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create Canvas for a user.

        https://docs.slack.dev/reference/methods/canvases.create
        """
        kwargs.update(
            {
                "title": title,
                "document_content": document_content,
                "channel_id": channel_id,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("canvases.create", json=kwargs)

    def canvases_edit(
        self,
        *,
        canvas_id: str,
        changes: Sequence[Dict[str, Any]],
        **kwargs,
    ) -> SlackResponse:
        """Update an existing canvas.

        https://docs.slack.dev/reference/methods/canvases.edit
        """
        kwargs.update({"canvas_id": canvas_id, "changes": changes})
        return self.api_call("canvases.edit", json=kwargs)

    def canvases_delete(
        self,
        *,
        canvas_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a canvas.

        https://docs.slack.dev/reference/methods/canvases.delete
        """
        kwargs.update({"canvas_id": canvas_id})
        return self.api_call("canvases.delete", params=kwargs)

    def canvases_getContent(
        self,
        *,
        canvas_id: str,
        content_type: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get the content of a canvas as markdown (default) or HTML.

        https://docs.slack.dev/reference/methods/canvases.getContent
        """
        kwargs.update({"canvas_id": canvas_id, "content_type": content_type})
        return self.api_call("canvases.getContent", params=kwargs)

    def canvases_access_set(
        self,
        *,
        canvas_id: str,
        access_level: str,
        channel_ids: Optional[Union[Sequence[str], str]] = None,
        user_ids: Optional[Union[Sequence[str], str]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Sets the access level to a canvas for specified entities.

        https://docs.slack.dev/reference/methods/canvases.access.set
        """
        kwargs.update({"canvas_id": canvas_id, "access_level": access_level})
        if channel_ids is not None:
            if isinstance(channel_ids, (list, tuple)):
                kwargs.update({"channel_ids": ",".join(channel_ids)})
            else:
                kwargs.update({"channel_ids": channel_ids})
        if user_ids is not None:
            if isinstance(user_ids, (list, tuple)):
                kwargs.update({"user_ids": ",".join(user_ids)})
            else:
                kwargs.update({"user_ids": user_ids})

        return self.api_call("canvases.access.set", params=kwargs)

    def canvases_access_delete(
        self,
        *,
        canvas_id: str,
        channel_ids: Optional[Union[Sequence[str], str]] = None,
        user_ids: Optional[Union[Sequence[str], str]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a Channel Canvas for a channel.

        https://docs.slack.dev/reference/methods/canvases.access.delete
        """
        kwargs.update({"canvas_id": canvas_id})
        if channel_ids is not None:
            if isinstance(channel_ids, (list, tuple)):
                kwargs.update({"channel_ids": ",".join(channel_ids)})
            else:
                kwargs.update({"channel_ids": channel_ids})
        if user_ids is not None:
            if isinstance(user_ids, (list, tuple)):
                kwargs.update({"user_ids": ",".join(user_ids)})
            else:
                kwargs.update({"user_ids": user_ids})
        return self.api_call("canvases.access.delete", params=kwargs)

    def canvases_sections_lookup(
        self,
        *,
        canvas_id: str,
        criteria: Dict[str, Any],
        **kwargs,
    ) -> SlackResponse:
        """Find sections matching the provided criteria.

        https://docs.slack.dev/reference/methods/canvases.sections.lookup
        """
        kwargs.update({"canvas_id": canvas_id, "criteria": json.dumps(criteria)})
        return self.api_call("canvases.sections.lookup", params=kwargs)

    # --------------------------
    # Deprecated: channels.*
    # You can use conversations.* APIs instead.
    # https://docs.slack.dev/changelog/2020-01-deprecating-antecedents-to-the-conversations-api/
    # --------------------------

    def channels_archive(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Archives a channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.archive", json=kwargs)

    def channels_create(
        self,
        *,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Creates a channel."""
        kwargs.update({"name": name})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.create", json=kwargs)

    def channels_history(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Fetches history of messages and events from a channel."""
        kwargs.update({"channel": channel})
        return self.api_call("channels.history", http_verb="GET", params=kwargs)

    def channels_info(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about a channel."""
        kwargs.update({"channel": channel})
        return self.api_call("channels.info", http_verb="GET", params=kwargs)

    def channels_invite(
        self,
        *,
        channel: str,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Invites a user to a channel."""
        kwargs.update({"channel": channel, "user": user})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.invite", json=kwargs)

    def channels_join(
        self,
        *,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Joins a channel, creating it if needed."""
        kwargs.update({"name": name})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.join", json=kwargs)

    def channels_kick(
        self,
        *,
        channel: str,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Removes a user from a channel."""
        kwargs.update({"channel": channel, "user": user})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.kick", json=kwargs)

    def channels_leave(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Leaves a channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.leave", json=kwargs)

    def channels_list(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Lists all channels in a Slack team."""
        return self.api_call("channels.list", http_verb="GET", params=kwargs)

    def channels_mark(
        self,
        *,
        channel: str,
        ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the read cursor in a channel."""
        kwargs.update({"channel": channel, "ts": ts})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.mark", json=kwargs)

    def channels_rename(
        self,
        *,
        channel: str,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Renames a channel."""
        kwargs.update({"channel": channel, "name": name})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.rename", json=kwargs)

    def channels_replies(
        self,
        *,
        channel: str,
        thread_ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a thread of messages posted to a channel."""
        kwargs.update({"channel": channel, "thread_ts": thread_ts})
        return self.api_call("channels.replies", http_verb="GET", params=kwargs)

    def channels_setPurpose(
        self,
        *,
        channel: str,
        purpose: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the purpose for a channel."""
        kwargs.update({"channel": channel, "purpose": purpose})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.setPurpose", json=kwargs)

    def channels_setTopic(
        self,
        *,
        channel: str,
        topic: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the topic for a channel."""
        kwargs.update({"channel": channel, "topic": topic})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.setTopic", json=kwargs)

    def channels_unarchive(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Unarchives a channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("channels.unarchive", json=kwargs)

    # --------------------------

    def chat_appendStream(
        self,
        *,
        channel: str,
        ts: str,
        markdown_text: Optional[str] = None,
        chunks: Optional[Sequence[Union[Dict, Chunk]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Appends text to an existing streaming conversation.

        https://docs.slack.dev/reference/methods/chat.appendStream
        """
        kwargs.update(
            {
                "channel": channel,
                "ts": ts,
                "markdown_text": markdown_text,
                "chunks": chunks,
            }
        )
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        return self.api_call("chat.appendStream", json=kwargs)

    def chat_delete(
        self,
        *,
        channel: str,
        ts: str,
        as_user: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a message.

        https://docs.slack.dev/reference/methods/chat.delete
        """
        kwargs.update({"channel": channel, "ts": ts, "as_user": as_user})
        return self.api_call("chat.delete", params=kwargs)

    def chat_deleteScheduledMessage(
        self,
        *,
        channel: str,
        scheduled_message_id: str,
        as_user: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a scheduled message.

        https://docs.slack.dev/reference/methods/chat.deleteScheduledMessage
        """
        kwargs.update(
            {
                "channel": channel,
                "scheduled_message_id": scheduled_message_id,
                "as_user": as_user,
            }
        )
        return self.api_call("chat.deleteScheduledMessage", params=kwargs)

    def chat_getPermalink(
        self,
        *,
        channel: str,
        message_ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a permalink URL for a specific extant message.

        https://docs.slack.dev/reference/methods/chat.getPermalink
        """
        kwargs.update({"channel": channel, "message_ts": message_ts})
        return self.api_call("chat.getPermalink", http_verb="GET", params=kwargs)

    def chat_meMessage(
        self,
        *,
        channel: str,
        text: str,
        **kwargs,
    ) -> SlackResponse:
        """Share a me message into a channel.

        https://docs.slack.dev/reference/methods/chat.meMessage
        """
        kwargs.update({"channel": channel, "text": text})
        return self.api_call("chat.meMessage", params=kwargs)

    def chat_postEphemeral(
        self,
        *,
        channel: str,
        user: str,
        text: Optional[str] = None,
        as_user: Optional[bool] = None,
        attachments: Optional[Union[str, Sequence[Union[Dict, Attachment]]]] = None,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        thread_ts: Optional[str] = None,
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        link_names: Optional[bool] = None,
        username: Optional[str] = None,
        parse: Optional[str] = None,
        markdown_text: Optional[str] = None,
        metadata: Optional[Union[Dict, Metadata, EventAndEntityMetadata]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Sends an ephemeral message to a user in a channel.

        https://docs.slack.dev/reference/methods/chat.postEphemeral
        """
        kwargs.update(
            {
                "channel": channel,
                "user": user,
                "text": text,
                "as_user": as_user,
                "attachments": attachments,
                "blocks": blocks,
                "thread_ts": thread_ts,
                "icon_emoji": icon_emoji,
                "icon_url": icon_url,
                "link_names": link_names,
                "username": username,
                "parse": parse,
                "markdown_text": markdown_text,
                "metadata": metadata,
            }
        )
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        _warn_if_message_text_content_is_missing("chat.postEphemeral", kwargs)
        # NOTE: intentionally using json over params for the API methods using blocks/attachments
        return self.api_call("chat.postEphemeral", json=kwargs)

    def chat_postMessage(
        self,
        *,
        channel: str,
        text: Optional[str] = None,
        as_user: Optional[bool] = None,
        attachments: Optional[Union[str, Sequence[Union[Dict, Attachment]]]] = None,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        thread_ts: Optional[str] = None,
        reply_broadcast: Optional[bool] = None,
        unfurl_links: Optional[bool] = None,
        unfurl_media: Optional[bool] = None,
        container_id: Optional[str] = None,
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        mrkdwn: Optional[bool] = None,
        link_names: Optional[bool] = None,
        username: Optional[str] = None,
        parse: Optional[str] = None,  # none, full
        metadata: Optional[Union[Dict, Metadata, EventAndEntityMetadata]] = None,
        markdown_text: Optional[str] = None,
        current_draft_last_updated_ts: Optional[str] = None,
        unfurl_app_links: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Sends a message to a channel.

        https://docs.slack.dev/reference/methods/chat.postMessage
        """
        if container_id is not None:
            warnings.warn(
                "The container_id parameter is no longer supported. Please remove it from the arguments.",
                stacklevel=2,
            )
        kwargs.update(
            {
                "channel": channel,
                "text": text,
                "as_user": as_user,
                "attachments": attachments,
                "blocks": blocks,
                "thread_ts": thread_ts,
                "reply_broadcast": reply_broadcast,
                "unfurl_links": unfurl_links,
                "unfurl_media": unfurl_media,
                "container_id": container_id,
                "icon_emoji": icon_emoji,
                "icon_url": icon_url,
                "mrkdwn": mrkdwn,
                "link_names": link_names,
                "username": username,
                "parse": parse,
                "metadata": metadata,
                "markdown_text": markdown_text,
                "current_draft_last_updated_ts": current_draft_last_updated_ts,
                "unfurl_app_links": unfurl_app_links,
            }
        )
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        _warn_if_message_text_content_is_missing("chat.postMessage", kwargs)
        # NOTE: intentionally using json over params for the API methods using blocks/attachments
        return self.api_call("chat.postMessage", json=kwargs)

    def chat_scheduleMessage(
        self,
        *,
        channel: str,
        post_at: Union[str, int],
        text: Optional[str] = None,
        as_user: Optional[bool] = None,
        attachments: Optional[Union[str, Sequence[Union[Dict, Attachment]]]] = None,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        thread_ts: Optional[str] = None,
        parse: Optional[str] = None,
        reply_broadcast: Optional[bool] = None,
        unfurl_links: Optional[bool] = None,
        unfurl_media: Optional[bool] = None,
        link_names: Optional[bool] = None,
        metadata: Optional[Union[Dict, Metadata]] = None,
        markdown_text: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Schedules a message.

        https://docs.slack.dev/reference/methods/chat.scheduleMessage
        """
        kwargs.update(
            {
                "channel": channel,
                "post_at": post_at,
                "text": text,
                "as_user": as_user,
                "attachments": attachments,
                "blocks": blocks,
                "thread_ts": thread_ts,
                "reply_broadcast": reply_broadcast,
                "parse": parse,
                "unfurl_links": unfurl_links,
                "unfurl_media": unfurl_media,
                "link_names": link_names,
                "metadata": metadata,
                "markdown_text": markdown_text,
            }
        )
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        _warn_if_message_text_content_is_missing("chat.scheduleMessage", kwargs)
        # NOTE: intentionally using json over params for the API methods using blocks/attachments
        return self.api_call("chat.scheduleMessage", json=kwargs)

    def chat_scheduledMessages_list(
        self,
        *,
        channel: Optional[str] = None,
        cursor: Optional[str] = None,
        latest: Optional[str] = None,
        limit: Optional[int] = None,
        oldest: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists all scheduled messages.

        https://docs.slack.dev/reference/methods/chat.scheduledMessages.list
        """
        kwargs.update(
            {
                "channel": channel,
                "cursor": cursor,
                "latest": latest,
                "limit": limit,
                "oldest": oldest,
                "team_id": team_id,
            }
        )
        return self.api_call("chat.scheduledMessages.list", params=kwargs)

    def chat_startStream(
        self,
        *,
        channel: str,
        thread_ts: str,
        markdown_text: Optional[str] = None,
        recipient_team_id: Optional[str] = None,
        recipient_user_id: Optional[str] = None,
        chunks: Optional[Sequence[Union[Dict, Chunk]]] = None,
        task_display_mode: Optional[str] = None,  # timeline, plan
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        username: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Starts a new streaming conversation.

        https://docs.slack.dev/reference/methods/chat.startStream
        """
        kwargs.update(
            {
                "channel": channel,
                "thread_ts": thread_ts,
                "markdown_text": markdown_text,
                "recipient_team_id": recipient_team_id,
                "recipient_user_id": recipient_user_id,
                "chunks": chunks,
                "task_display_mode": task_display_mode,
                "icon_emoji": icon_emoji,
                "icon_url": icon_url,
                "username": username,
            }
        )
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        return self.api_call("chat.startStream", json=kwargs)

    def chat_stopStream(
        self,
        *,
        channel: str,
        ts: str,
        markdown_text: Optional[str] = None,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        metadata: Optional[Union[Dict, Metadata]] = None,
        chunks: Optional[Sequence[Union[Dict, Chunk]]] = None,
        session_status: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Stops a streaming conversation.

        https://docs.slack.dev/reference/methods/chat.stopStream
        """
        kwargs.update(
            {
                "channel": channel,
                "ts": ts,
                "markdown_text": markdown_text,
                "blocks": blocks,
                "metadata": metadata,
                "chunks": chunks,
                "session_status": session_status,
            }
        )
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        return self.api_call("chat.stopStream", json=kwargs)

    def chat_stream(
        self,
        *,
        buffer_size: int = 256,
        channel: str,
        thread_ts: str,
        recipient_team_id: Optional[str] = None,
        recipient_user_id: Optional[str] = None,
        task_display_mode: Optional[str] = None,
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        username: Optional[str] = None,
        **kwargs,
    ) -> ChatStream:
        """Stream markdown text into a conversation.

        This method starts a new chat stream in a conversation that can be appended to. After appending an entire message,
        the stream can be stopped with concluding arguments such as "blocks" for gathering feedback.

        The following methods are used:

        - chat.startStream: Starts a new streaming conversation.
          [Reference](https://docs.slack.dev/reference/methods/chat.startStream).
        - chat.appendStream: Appends text to an existing streaming conversation.
          [Reference](https://docs.slack.dev/reference/methods/chat.appendStream).
        - chat.stopStream: Stops a streaming conversation.
          [Reference](https://docs.slack.dev/reference/methods/chat.stopStream).

        Args:
            buffer_size: The length of markdown_text to buffer in-memory before calling a stream method. Increasing this
              value decreases the number of method calls made for the same amount of text, which is useful to avoid rate
              limits. Default: 256.
            channel: An encoded ID that represents a channel, private group, or DM.
            thread_ts: Provide another message's ts value to reply to. Streamed messages should always be replies to a user
              request.
            recipient_team_id: The encoded ID of the team the user receiving the streaming text belongs to. Required when
              streaming to channels.
            recipient_user_id: The encoded ID of the user to receive the streaming text. Required when streaming to channels.
            task_display_mode: Specifies how tasks are displayed in the message. A "timeline" displays individual tasks
              with text and "plan" displays all tasks together.
            icon_emoji: Emoji to use as the icon for this message. Overrides icon_url.
            icon_url: Image URL to use as the icon for this message.
            username: The bot's username to display.
            **kwargs: Additional arguments passed to the underlying API calls.

        Returns:
            ChatStream instance for managing the stream

        Example:
            ```python
            streamer = client.chat_stream(
                channel="C0123456789",
                thread_ts="1700000001.123456",
                recipient_team_id="T0123456789",
                recipient_user_id="U0123456789",
            )
            streamer.append(markdown_text="**hello wo")
            streamer.append(markdown_text="rld!**")
            streamer.stop()
            ```
        """
        return ChatStream(
            self,
            logger=self._logger,
            channel=channel,
            thread_ts=thread_ts,
            recipient_team_id=recipient_team_id,
            recipient_user_id=recipient_user_id,
            task_display_mode=task_display_mode,
            icon_emoji=icon_emoji,
            icon_url=icon_url,
            username=username,
            buffer_size=buffer_size,
            **kwargs,
        )

    def chat_unfurl(
        self,
        *,
        channel: Optional[str] = None,
        ts: Optional[str] = None,
        source: Optional[str] = None,
        unfurl_id: Optional[str] = None,
        unfurls: Optional[Dict[str, Dict]] = None,  # or user_auth_*
        metadata: Optional[Union[Dict, EventAndEntityMetadata]] = None,
        user_auth_blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        user_auth_message: Optional[str] = None,
        user_auth_required: Optional[bool] = None,
        user_auth_url: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Provide custom unfurl behavior for user-posted URLs.

        https://docs.slack.dev/reference/methods/chat.unfurl
        """
        kwargs.update(
            {
                "channel": channel,
                "ts": ts,
                "source": source,
                "unfurl_id": unfurl_id,
                "unfurls": unfurls,
                "metadata": metadata,
                "user_auth_blocks": user_auth_blocks,
                "user_auth_message": user_auth_message,
                "user_auth_required": user_auth_required,
                "user_auth_url": user_auth_url,
            }
        )
        _parse_web_class_objects(kwargs)  # for user_auth_blocks
        kwargs = _remove_none_values(kwargs)
        # NOTE: intentionally using json over params for API methods using blocks/attachments
        return self.api_call("chat.unfurl", json=kwargs)

    def chat_update(
        self,
        *,
        channel: str,
        ts: str,
        text: Optional[str] = None,
        attachments: Optional[Union[str, Sequence[Union[Dict, Attachment]]]] = None,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        as_user: Optional[bool] = None,
        file_ids: Optional[Union[str, Sequence[str]]] = None,
        link_names: Optional[bool] = None,
        parse: Optional[str] = None,  # none, full
        reply_broadcast: Optional[bool] = None,
        metadata: Optional[Union[Dict, Metadata]] = None,
        markdown_text: Optional[str] = None,
        unfurled_attachments: Optional[Union[str, Sequence[Dict]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Updates a message in a channel.

        https://docs.slack.dev/reference/methods/chat.update
        """
        kwargs.update(
            {
                "channel": channel,
                "ts": ts,
                "text": text,
                "attachments": attachments,
                "blocks": blocks,
                "as_user": as_user,
                "link_names": link_names,
                "parse": parse,
                "reply_broadcast": reply_broadcast,
                "metadata": metadata,
                "markdown_text": markdown_text,
                "unfurled_attachments": unfurled_attachments,
            }
        )
        if isinstance(file_ids, (list, tuple)):
            kwargs.update({"file_ids": ",".join(file_ids)})
        else:
            kwargs.update({"file_ids": file_ids})
        _parse_web_class_objects(kwargs)
        kwargs = _remove_none_values(kwargs)
        _warn_if_message_text_content_is_missing("chat.update", kwargs)
        # NOTE: intentionally using json over params for API methods using blocks/attachments
        return self.api_call("chat.update", json=kwargs)

    def conversations_acceptSharedInvite(
        self,
        *,
        channel_name: str,
        channel_id: Optional[str] = None,
        invite_id: Optional[str] = None,
        free_trial_accepted: Optional[bool] = None,
        is_private: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Accepts an invitation to a Slack Connect channel.

        https://docs.slack.dev/reference/methods/conversations.acceptSharedInvite
        """
        if channel_id is None and invite_id is None:
            raise e.SlackRequestError("Either channel_id or invite_id must be provided.")
        kwargs.update(
            {
                "channel_name": channel_name,
                "channel_id": channel_id,
                "invite_id": invite_id,
                "free_trial_accepted": free_trial_accepted,
                "is_private": is_private,
                "team_id": team_id,
            }
        )
        return self.api_call("conversations.acceptSharedInvite", http_verb="POST", params=kwargs)

    def conversations_approveSharedInvite(
        self,
        *,
        invite_id: str,
        target_team: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Approves an invitation to a Slack Connect channel.

        https://docs.slack.dev/reference/methods/conversations.approveSharedInvite
        """
        kwargs.update({"invite_id": invite_id, "target_team": target_team})
        return self.api_call("conversations.approveSharedInvite", http_verb="POST", params=kwargs)

    def conversations_archive(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Archives a conversation.

        https://docs.slack.dev/reference/methods/conversations.archive
        """
        kwargs.update({"channel": channel})
        return self.api_call("conversations.archive", params=kwargs)

    def conversations_close(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Closes a direct message or multi-person direct message.

        https://docs.slack.dev/reference/methods/conversations.close
        """
        kwargs.update({"channel": channel})
        return self.api_call("conversations.close", params=kwargs)

    def conversations_create(
        self,
        *,
        name: str,
        is_private: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Initiates a public or private channel-based conversation.

        https://docs.slack.dev/reference/methods/conversations.create
        """
        kwargs.update({"name": name, "is_private": is_private, "team_id": team_id})
        return self.api_call("conversations.create", params=kwargs)

    def conversations_declineSharedInvite(
        self,
        *,
        invite_id: str,
        target_team: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Declines a Slack Connect channel invite.

        https://docs.slack.dev/reference/methods/conversations.declineSharedInvite
        """
        kwargs.update({"invite_id": invite_id, "target_team": target_team})
        return self.api_call("conversations.declineSharedInvite", http_verb="GET", params=kwargs)

    def conversations_externalInvitePermissions_set(
        self, *, action: str, channel: str, target_team: str, **kwargs
    ) -> SlackResponse:
        """Sets a team in a shared External Limited channel to a shared Slack Connect channel or vice versa.

        https://docs.slack.dev/reference/methods/conversations.externalInvitePermissions.set
        """
        kwargs.update(
            {
                "action": action,
                "channel": channel,
                "target_team": target_team,
            }
        )
        return self.api_call("conversations.externalInvitePermissions.set", params=kwargs)

    def conversations_history(
        self,
        *,
        channel: str,
        cursor: Optional[str] = None,
        inclusive: Optional[bool] = None,
        include_all_metadata: Optional[bool] = None,
        latest: Optional[str] = None,
        limit: Optional[int] = None,
        oldest: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Fetches a conversation's history of messages and events.

        https://docs.slack.dev/reference/methods/conversations.history
        """
        kwargs.update(
            {
                "channel": channel,
                "cursor": cursor,
                "inclusive": inclusive,
                "include_all_metadata": include_all_metadata,
                "limit": limit,
                "latest": latest,
                "oldest": oldest,
            }
        )
        return self.api_call("conversations.history", http_verb="GET", params=kwargs)

    def conversations_info(
        self,
        *,
        channel: str,
        include_locale: Optional[bool] = None,
        include_num_members: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve information about a conversation.

        https://docs.slack.dev/reference/methods/conversations.info
        """
        kwargs.update(
            {
                "channel": channel,
                "include_locale": include_locale,
                "include_num_members": include_num_members,
            }
        )
        return self.api_call("conversations.info", http_verb="GET", params=kwargs)

    def conversations_invite(
        self,
        *,
        channel: str,
        users: Union[str, Sequence[str]],
        force: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Invites users to a channel.

        https://docs.slack.dev/reference/methods/conversations.invite
        """
        kwargs.update(
            {
                "channel": channel,
                "force": force,
            }
        )
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        return self.api_call("conversations.invite", params=kwargs)

    def conversations_inviteShared(
        self,
        *,
        channel: str,
        emails: Optional[Union[str, Sequence[str]]] = None,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        external_limited: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Sends an invitation to a Slack Connect channel.

        https://docs.slack.dev/reference/methods/conversations.inviteShared
        """
        if emails is None and user_ids is None:
            raise e.SlackRequestError("Either emails or user ids must be provided.")
        kwargs.update({"channel": channel, "external_limited": external_limited})
        if isinstance(emails, (list, tuple)):
            kwargs.update({"emails": ",".join(emails)})
        else:
            kwargs.update({"emails": emails})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("conversations.inviteShared", http_verb="GET", params=kwargs)

    def conversations_join(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Joins an existing conversation.

        https://docs.slack.dev/reference/methods/conversations.join
        """
        kwargs.update({"channel": channel})
        return self.api_call("conversations.join", params=kwargs)

    def conversations_kick(
        self,
        *,
        channel: str,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Removes a user from a conversation.

        https://docs.slack.dev/reference/methods/conversations.kick
        """
        kwargs.update({"channel": channel, "user": user})
        return self.api_call("conversations.kick", params=kwargs)

    def conversations_leave(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Leaves a conversation.

        https://docs.slack.dev/reference/methods/conversations.leave
        """
        kwargs.update({"channel": channel})
        return self.api_call("conversations.leave", params=kwargs)

    def conversations_list(
        self,
        *,
        cursor: Optional[str] = None,
        exclude_archived: Optional[bool] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        types: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists all channels in a Slack team.

        https://docs.slack.dev/reference/methods/conversations.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "exclude_archived": exclude_archived,
                "limit": limit,
                "team_id": team_id,
            }
        )
        if isinstance(types, (list, tuple)):
            kwargs.update({"types": ",".join(types)})
        else:
            kwargs.update({"types": types})
        return self.api_call("conversations.list", http_verb="GET", params=kwargs)

    def conversations_listConnectInvites(
        self,
        *,
        count: Optional[int] = None,
        cursor: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List shared channel invites that have been generated or received but have not yet been approved by all parties.

        https://docs.slack.dev/reference/methods/conversations.listConnectInvites
        """
        kwargs.update({"count": count, "cursor": cursor, "team_id": team_id})
        return self.api_call("conversations.listConnectInvites", params=kwargs)

    def conversations_mark(
        self,
        *,
        channel: str,
        ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the read cursor in a channel.

        https://docs.slack.dev/reference/methods/conversations.mark
        """
        kwargs.update({"channel": channel, "ts": ts})
        return self.api_call("conversations.mark", params=kwargs)

    def conversations_members(
        self,
        *,
        channel: str,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve members of a conversation.

        https://docs.slack.dev/reference/methods/conversations.members
        """
        kwargs.update({"channel": channel, "cursor": cursor, "limit": limit})
        return self.api_call("conversations.members", http_verb="GET", params=kwargs)

    def conversations_open(
        self,
        *,
        channel: Optional[str] = None,
        return_im: Optional[bool] = None,
        users: Optional[Union[str, Sequence[str]]] = None,
        prevent_creation: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Opens or resumes a direct message or multi-person direct message.

        https://docs.slack.dev/reference/methods/conversations.open
        """
        if channel is None and users is None:
            raise e.SlackRequestError("Either channel or users must be provided.")
        kwargs.update({"channel": channel, "return_im": return_im, "prevent_creation": prevent_creation})
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        return self.api_call("conversations.open", params=kwargs)

    def conversations_rename(
        self,
        *,
        channel: str,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Renames a conversation.

        https://docs.slack.dev/reference/methods/conversations.rename
        """
        kwargs.update({"channel": channel, "name": name})
        return self.api_call("conversations.rename", params=kwargs)

    def conversations_replies(
        self,
        *,
        channel: str,
        ts: str,
        cursor: Optional[str] = None,
        inclusive: Optional[bool] = None,
        include_all_metadata: Optional[bool] = None,
        latest: Optional[str] = None,
        limit: Optional[int] = None,
        oldest: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a thread of messages posted to a conversation.

        https://docs.slack.dev/reference/methods/conversations.replies
        """
        kwargs.update(
            {
                "channel": channel,
                "ts": ts,
                "cursor": cursor,
                "inclusive": inclusive,
                "include_all_metadata": include_all_metadata,
                "limit": limit,
                "latest": latest,
                "oldest": oldest,
            }
        )
        return self.api_call("conversations.replies", http_verb="GET", params=kwargs)

    def conversations_requestSharedInvite_approve(
        self,
        *,
        invite_id: str,
        channel_id: Optional[str] = None,
        is_external_limited: Optional[str] = None,
        message: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Approve a request to add an external user to a channel. This also sends them a Slack Connect invite.

        https://docs.slack.dev/reference/methods/conversations.requestSharedInvite.approve
        """
        kwargs.update(
            {
                "invite_id": invite_id,
                "channel_id": channel_id,
                "is_external_limited": is_external_limited,
            }
        )
        if message is not None:
            kwargs.update({"message": json.dumps(message)})
        return self.api_call("conversations.requestSharedInvite.approve", params=kwargs)

    def conversations_requestSharedInvite_deny(
        self,
        *,
        invite_id: str,
        message: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Deny a request to invite an external user to a channel.

        https://docs.slack.dev/reference/methods/conversations.requestSharedInvite.deny
        """
        kwargs.update({"invite_id": invite_id, "message": message})
        return self.api_call("conversations.requestSharedInvite.deny", params=kwargs)

    def conversations_requestSharedInvite_list(
        self,
        *,
        cursor: Optional[str] = None,
        include_approved: Optional[bool] = None,
        include_denied: Optional[bool] = None,
        include_expired: Optional[bool] = None,
        invite_ids: Optional[Union[str, Sequence[str]]] = None,
        limit: Optional[int] = None,
        user_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists requests to add external users to channels with ability to filter.

        https://docs.slack.dev/reference/methods/conversations.requestSharedInvite.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "include_approved": include_approved,
                "include_denied": include_denied,
                "include_expired": include_expired,
                "limit": limit,
                "user_id": user_id,
            }
        )
        if invite_ids is not None:
            if isinstance(invite_ids, (list, tuple)):
                kwargs.update({"invite_ids": ",".join(invite_ids)})
            else:
                kwargs.update({"invite_ids": invite_ids})
        return self.api_call("conversations.requestSharedInvite.list", params=kwargs)

    def conversations_setPurpose(
        self,
        *,
        channel: str,
        purpose: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the purpose for a conversation.

        https://docs.slack.dev/reference/methods/conversations.setPurpose
        """
        kwargs.update({"channel": channel, "purpose": purpose})
        return self.api_call("conversations.setPurpose", params=kwargs)

    def conversations_setTopic(
        self,
        *,
        channel: str,
        topic: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the topic for a conversation.

        https://docs.slack.dev/reference/methods/conversations.setTopic
        """
        kwargs.update({"channel": channel, "topic": topic})
        return self.api_call("conversations.setTopic", params=kwargs)

    def conversations_unarchive(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Reverses conversation archival.

        https://docs.slack.dev/reference/methods/conversations.unarchive
        """
        kwargs.update({"channel": channel})
        return self.api_call("conversations.unarchive", params=kwargs)

    def conversations_canvases_create(
        self,
        *,
        channel_id: str,
        document_content: Dict[str, str],
        title: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a Channel Canvas for a channel.

        https://docs.slack.dev/reference/methods/conversations.canvases.create
        """
        kwargs.update({"channel_id": channel_id, "document_content": document_content})
        if title is not None:
            kwargs.update({"title": title})
        return self.api_call("conversations.canvases.create", json=kwargs)

    def dialog_open(
        self,
        *,
        dialog: Dict[str, Any],
        trigger_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Open a dialog with a user.

        https://docs.slack.dev/reference/methods/dialog.open
        """
        kwargs.update({"dialog": dialog, "trigger_id": trigger_id})
        kwargs = _remove_none_values(kwargs)
        # NOTE: As the dialog can be a dict, this API call works only with json format.
        return self.api_call("dialog.open", json=kwargs)

    def dnd_endDnd(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Ends the current user's Do Not Disturb session immediately.

        https://docs.slack.dev/reference/methods/dnd.endDnd
        """
        return self.api_call("dnd.endDnd", params=kwargs)

    def dnd_endSnooze(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Ends the current user's snooze mode immediately.

        https://docs.slack.dev/reference/methods/dnd.endSnooze
        """
        return self.api_call("dnd.endSnooze", params=kwargs)

    def dnd_info(
        self,
        *,
        team_id: Optional[str] = None,
        user: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves a user's current Do Not Disturb status.

        https://docs.slack.dev/reference/methods/dnd.info
        """
        kwargs.update({"team_id": team_id, "user": user})
        return self.api_call("dnd.info", http_verb="GET", params=kwargs)

    def dnd_setSnooze(
        self,
        *,
        num_minutes: Union[int, str],
        **kwargs,
    ) -> SlackResponse:
        """Turns on Do Not Disturb mode for the current user, or changes its duration.

        https://docs.slack.dev/reference/methods/dnd.setSnooze
        """
        kwargs.update({"num_minutes": num_minutes})
        return self.api_call("dnd.setSnooze", http_verb="GET", params=kwargs)

    def dnd_teamInfo(
        self,
        users: Union[str, Sequence[str]],
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves the Do Not Disturb status for users on a team.

        https://docs.slack.dev/reference/methods/dnd.teamInfo
        """
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        kwargs.update({"team_id": team_id})
        return self.api_call("dnd.teamInfo", http_verb="GET", params=kwargs)

    def emoji_list(
        self,
        include_categories: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists custom emoji for a team.

        https://docs.slack.dev/reference/methods/emoji.list
        """
        kwargs.update({"include_categories": include_categories})
        return self.api_call("emoji.list", http_verb="GET", params=kwargs)

    def entity_acknowledgeCommentAction(
        self,
        *,
        trigger_id: str,
        comment: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Acknowledge a comment post, edit, or delete on a Work Object.

        Apps call this method to confirm they have processed a comment action.
        https://docs.slack.dev/reference/methods/entity.acknowledgeCommentAction

        Args:
            trigger_id: A reference to the original user action that initiated the comment mutation
            comment: The full comment data. Required for edit and post actions.
            error: Error message if the action failed in the app. When present, signals that the mutation could not be
                completed.
        """
        kwargs.update({"trigger_id": trigger_id})
        if comment is not None:
            kwargs.update({"comment": comment})
        if error is not None:
            kwargs.update({"error": error})
        return self.api_call("entity.acknowledgeCommentAction", json=kwargs)

    def entity_presentComments(
        self,
        *,
        comments: Sequence[Dict[str, Any]],
        trigger_id: str,
        cursor: Optional[str] = None,
        can_post_comment: Optional[bool] = None,
        delete_action_id: Optional[str] = None,
        user_auth_required: Optional[bool] = None,
        user_auth_url: Optional[str] = None,
        error: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Provide comments for Work Objects.

        Apps call this method to send per-user flexpane comment data to the client.
        https://docs.slack.dev/reference/methods/entity.presentComments

        Args:
            comments: Array of comments to present to the user.
            trigger_id: A reference to the original user action that initiated the request
            cursor: App supplied cursor used for pagination, will be sent in the next request for comments
            can_post_comment: Indicates whether the user has permissions to post comments
            delete_action_id: The block action id that will be sent when a delete request is initiated for a comment.
            user_auth_required: Set to true (or 1) to indicate that the user must authenticate to see the comments data.
            user_auth_url: A custom URL to which users are directed for authentication if required.
            error: An object describing an error to show the user in place of the comments.
        """
        kwargs.update({"comments": comments, "trigger_id": trigger_id})
        if cursor is not None:
            kwargs.update({"cursor": cursor})
        if can_post_comment is not None:
            kwargs.update({"can_post_comment": can_post_comment})
        if delete_action_id is not None:
            kwargs.update({"delete_action_id": delete_action_id})
        if user_auth_required is not None:
            kwargs.update({"user_auth_required": user_auth_required})
        if user_auth_url is not None:
            kwargs.update({"user_auth_url": user_auth_url})
        if error is not None:
            kwargs.update({"error": error})
        return self.api_call("entity.presentComments", json=kwargs)

    def entity_presentDetails(
        self,
        trigger_id: str,
        metadata: Optional[Union[Dict, EntityMetadata]] = None,
        user_auth_required: Optional[bool] = None,
        user_auth_url: Optional[str] = None,
        error: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Provides entity details for the flexpane.

        https://docs.slack.dev/reference/methods/entity.presentDetails/
        """
        kwargs.update({"trigger_id": trigger_id})
        if metadata is not None:
            kwargs.update({"metadata": metadata})
        if user_auth_required is not None:
            kwargs.update({"user_auth_required": user_auth_required})
        if user_auth_url is not None:
            kwargs.update({"user_auth_url": user_auth_url})
        if error is not None:
            kwargs.update({"error": error})
        _parse_web_class_objects(kwargs)
        return self.api_call("entity.presentDetails", json=kwargs)

    def files_comments_delete(
        self,
        *,
        file: str,
        id: str,
        **kwargs,
    ) -> SlackResponse:
        """Deletes an existing comment on a file.

        https://docs.slack.dev/reference/methods/files.comments.delete
        """
        kwargs.update({"file": file, "id": id})
        return self.api_call("files.comments.delete", params=kwargs)

    def files_delete(
        self,
        *,
        file: str,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a file.

        https://docs.slack.dev/reference/methods/files.delete
        """
        kwargs.update({"file": file})
        return self.api_call("files.delete", params=kwargs)

    def files_info(
        self,
        *,
        file: str,
        count: Optional[int] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        page: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about a team file.

        https://docs.slack.dev/reference/methods/files.info
        """
        kwargs.update(
            {
                "file": file,
                "count": count,
                "cursor": cursor,
                "limit": limit,
                "page": page,
            }
        )
        return self.api_call("files.info", http_verb="GET", params=kwargs)

    def files_list(
        self,
        *,
        channel: Optional[str] = None,
        count: Optional[int] = None,
        page: Optional[int] = None,
        show_files_hidden_by_limit: Optional[bool] = None,
        team_id: Optional[str] = None,
        ts_from: Optional[str] = None,
        ts_to: Optional[str] = None,
        types: Optional[Union[str, Sequence[str]]] = None,
        user: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists & filters team files.

        https://docs.slack.dev/reference/methods/files.list
        """
        kwargs.update(
            {
                "channel": channel,
                "count": count,
                "page": page,
                "show_files_hidden_by_limit": show_files_hidden_by_limit,
                "team_id": team_id,
                "ts_from": ts_from,
                "ts_to": ts_to,
                "user": user,
            }
        )
        if isinstance(types, (list, tuple)):
            kwargs.update({"types": ",".join(types)})
        else:
            kwargs.update({"types": types})
        return self.api_call("files.list", http_verb="GET", params=kwargs)

    def files_remote_info(
        self,
        *,
        external_id: Optional[str] = None,
        file: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve information about a remote file added to Slack.

        https://docs.slack.dev/reference/methods/files.remote.info
        """
        kwargs.update({"external_id": external_id, "file": file})
        return self.api_call("files.remote.info", http_verb="GET", params=kwargs)

    def files_remote_list(
        self,
        *,
        channel: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        ts_from: Optional[str] = None,
        ts_to: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve information about a remote file added to Slack.

        https://docs.slack.dev/reference/methods/files.remote.list
        """
        kwargs.update(
            {
                "channel": channel,
                "cursor": cursor,
                "limit": limit,
                "ts_from": ts_from,
                "ts_to": ts_to,
            }
        )
        return self.api_call("files.remote.list", http_verb="GET", params=kwargs)

    def files_remote_add(
        self,
        *,
        external_id: str,
        external_url: str,
        title: str,
        filetype: Optional[str] = None,
        indexable_file_contents: Optional[Union[str, bytes, IOBase]] = None,
        preview_image: Optional[Union[str, bytes, IOBase]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Adds a file from a remote service.

        https://docs.slack.dev/reference/methods/files.remote.add
        """
        kwargs.update(
            {
                "external_id": external_id,
                "external_url": external_url,
                "title": title,
                "filetype": filetype,
            }
        )
        files = None
        # preview_image (file): Preview of the document via multipart/form-data.
        if preview_image is not None or indexable_file_contents is not None:
            files = {
                "preview_image": preview_image,
                "indexable_file_contents": indexable_file_contents,
            }

        return self.api_call(
            # Intentionally using "POST" method over "GET" here
            "files.remote.add",
            http_verb="POST",
            data=kwargs,
            files=files,
        )

    def files_remote_update(
        self,
        *,
        external_id: Optional[str] = None,
        external_url: Optional[str] = None,
        file: Optional[str] = None,
        title: Optional[str] = None,
        filetype: Optional[str] = None,
        indexable_file_contents: Optional[str] = None,
        preview_image: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Updates an existing remote file.

        https://docs.slack.dev/reference/methods/files.remote.update
        """
        kwargs.update(
            {
                "external_id": external_id,
                "external_url": external_url,
                "file": file,
                "title": title,
                "filetype": filetype,
            }
        )
        files = None
        # preview_image (file): Preview of the document via multipart/form-data.
        if preview_image is not None or indexable_file_contents is not None:
            files = {
                "preview_image": preview_image,
                "indexable_file_contents": indexable_file_contents,
            }

        return self.api_call(
            # Intentionally using "POST" method over "GET" here
            "files.remote.update",
            http_verb="POST",
            data=kwargs,
            files=files,
        )

    def files_remote_remove(
        self,
        *,
        external_id: Optional[str] = None,
        file: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Remove a remote file.

        https://docs.slack.dev/reference/methods/files.remote.remove
        """
        kwargs.update({"external_id": external_id, "file": file})
        return self.api_call("files.remote.remove", http_verb="POST", params=kwargs)

    def files_remote_share(
        self,
        *,
        channels: Union[str, Sequence[str]],
        external_id: Optional[str] = None,
        file: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Share a remote file into a channel.

        https://docs.slack.dev/reference/methods/files.remote.share
        """
        if external_id is None and file is None:
            raise e.SlackRequestError("Either external_id or file must be provided.")
        if isinstance(channels, (list, tuple)):
            kwargs.update({"channels": ",".join(channels)})
        else:
            kwargs.update({"channels": channels})
        kwargs.update({"external_id": external_id, "file": file})
        return self.api_call("files.remote.share", http_verb="GET", params=kwargs)

    def files_revokePublicURL(
        self,
        *,
        file: str,
        **kwargs,
    ) -> SlackResponse:
        """Revokes public/external sharing access for a file.

        https://docs.slack.dev/reference/methods/files.revokePublicURL
        """
        kwargs.update({"file": file})
        return self.api_call("files.revokePublicURL", params=kwargs)

    def files_sharedPublicURL(
        self,
        *,
        file: str,
        **kwargs,
    ) -> SlackResponse:
        """Enables a file for public/external sharing.

        https://docs.slack.dev/reference/methods/files.sharedPublicURL
        """
        kwargs.update({"file": file})
        return self.api_call("files.sharedPublicURL", params=kwargs)

    def files_upload(
        self,
        *,
        file: Optional[Union[str, bytes, IOBase]] = None,
        content: Optional[Union[str, bytes]] = None,
        filename: Optional[str] = None,
        filetype: Optional[str] = None,
        initial_comment: Optional[str] = None,
        thread_ts: Optional[str] = None,
        title: Optional[str] = None,
        channels: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Uploads or creates a file.

        https://docs.slack.dev/reference/methods/files.upload
        """
        _print_files_upload_v2_suggestion()

        if file is None and content is None:
            raise e.SlackRequestError("The file or content argument must be specified.")
        if file is not None and content is not None:
            raise e.SlackRequestError("You cannot specify both the file and the content argument.")

        if isinstance(channels, (list, tuple)):
            kwargs.update({"channels": ",".join(channels)})
        else:
            kwargs.update({"channels": channels})
        kwargs.update(
            {
                "filename": filename,
                "filetype": filetype,
                "initial_comment": initial_comment,
                "thread_ts": thread_ts,
                "title": title,
            }
        )
        if file:
            if kwargs.get("filename") is None and isinstance(file, str):
                # use the local filename if filename is missing
                if kwargs.get("filename") is None:
                    kwargs["filename"] = file.split(os.path.sep)[-1]
            return self.api_call("files.upload", files={"file": file}, data=kwargs)
        else:
            kwargs["content"] = content
            return self.api_call("files.upload", data=kwargs)

    def files_upload_v2(
        self,
        *,
        # for sending a single file
        filename: Optional[str] = None,  # you can skip this only when sending along with content parameter
        file: Optional[Union[str, bytes, IOBase, os.PathLike]] = None,
        content: Optional[Union[str, bytes]] = None,
        title: Optional[str] = None,
        alt_txt: Optional[str] = None,
        highlight_type: Optional[str] = None,
        snippet_type: Optional[str] = None,
        # To upload multiple files at a time
        file_uploads: Optional[List[Dict[str, Any]]] = None,
        channel: Optional[str] = None,
        channels: Optional[Union[str, Sequence[str]]] = None,
        initial_comment: Optional[str] = None,
        thread_ts: Optional[str] = None,
        request_file_info: bool = True,  # since v3.23, this flag is no longer necessary
        **kwargs,
    ) -> SlackResponse:
        """Provide an easy way to upload files using the following endpoints.

        - step1: https://docs.slack.dev/reference/methods/files.getUploadURLExternal

        - step2: "https://files.slack.com/upload/v1/..." URLs returned from files.getUploadURLExternal API

        - step3: https://docs.slack.dev/reference/methods/files.completeUploadExternal
            and https://docs.slack.dev/reference/methods/files.info

        """
        if file is None and content is None and file_uploads is None:
            raise e.SlackRequestError("Any of file, content, and file_uploads must be specified.")
        if file is not None and content is not None:
            raise e.SlackRequestError("You cannot specify both the file and the content argument.")

        # deprecated arguments:
        filetype = kwargs.get("filetype")

        if filetype is not None:
            warnings.warn("The filetype parameter is no longer supported. Please remove it from the arguments.")

        # step1: files.getUploadURLExternal per file
        files: List[Dict[str, Any]] = []
        if file_uploads is not None:
            for f in file_uploads:
                files.append(_to_v2_file_upload_item(f))
        else:
            f = _to_v2_file_upload_item(
                {
                    "filename": filename,
                    "file": file,
                    "content": content,
                    "title": title,
                    "alt_txt": alt_txt,
                    "highlight_type": highlight_type,
                    "snippet_type": snippet_type,
                }
            )
            files.append(f)

        for f in files:
            url_response = self.files_getUploadURLExternal(
                filename=f.get("filename"),  # type: ignore[arg-type]
                length=f.get("length"),  # type: ignore[arg-type]
                alt_txt=f.get("alt_txt"),
                snippet_type=f.get("snippet_type"),
                token=kwargs.get("token"),
            )
            _validate_for_legacy_client(url_response)
            f["file_id"] = url_response.get("file_id")  # type: ignore[union-attr, unused-ignore]
            f["upload_url"] = url_response.get("upload_url")  # type: ignore[union-attr, unused-ignore]

        # step2: "https://files.slack.com/upload/v1/..." per file
        for f in files:
            upload_result = self._upload_file(
                url=f["upload_url"],
                data=f["data"],
                logger=self._logger,
                timeout=self.timeout,
                proxy=self.proxy,
                ssl=self.ssl,
            )
            if upload_result.status != 200:
                status = upload_result.status
                body = upload_result.body
                message = (
                    "Failed to upload a file "
                    f"(status: {status}, body: {body}, filename: {f.get('filename')}, title: {f.get('title')})"
                )
                raise e.SlackRequestError(message)

        # step3: files.completeUploadExternal with all the sets of (file_id + title)
        completion = self.files_completeUploadExternal(
            files=[{"id": f["file_id"], "title": f["title"], "highlight_type": f.get("highlight_type")} for f in files],
            channel_id=channel,
            channels=channels,
            initial_comment=initial_comment,
            thread_ts=thread_ts,
            **kwargs,
        )
        if len(completion.get("files")) == 1:  # type: ignore[arg-type, union-attr, unused-ignore]
            completion.data["file"] = completion.get("files")[0]  # type: ignore[index, union-attr, unused-ignore]
        return completion

    def files_getUploadURLExternal(
        self,
        *,
        filename: str,
        length: int,
        alt_txt: Optional[str] = None,
        snippet_type: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets a URL for an edge external upload.

        https://docs.slack.dev/reference/methods/files.getUploadURLExternal
        """
        kwargs.update(
            {
                "filename": filename,
                "length": length,
                "alt_txt": alt_txt,
                "snippet_type": snippet_type,
            }
        )
        return self.api_call("files.getUploadURLExternal", params=kwargs)

    def files_completeUploadExternal(
        self,
        *,
        files: List[Dict[str, Optional[str]]],
        channel_id: Optional[str] = None,
        channels: Optional[Union[str, Sequence[str]]] = None,
        initial_comment: Optional[str] = None,
        thread_ts: Optional[str] = None,
        blocks: Optional[Union[str, Sequence[Union[Dict, Block]]]] = None,
        icon_emoji: Optional[str] = None,
        icon_url: Optional[str] = None,
        username: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Finishes an upload started with files.getUploadURLExternal.

        https://docs.slack.dev/reference/methods/files.completeUploadExternal
        """
        _files = [{k: v for k, v in f.items() if v is not None} for f in files]
        kwargs.update(
            {
                "files": json.dumps(_files),
                "channel_id": channel_id,
                "initial_comment": initial_comment,
                "thread_ts": thread_ts,
                "icon_emoji": icon_emoji,
                "icon_url": icon_url,
                "username": username,
            }
        )
        if channels:
            kwargs["channels"] = channels if isinstance(channels, str) else ",".join(channels)
        if blocks is not None:
            if isinstance(blocks, str):
                kwargs.update({"blocks": blocks})
            else:
                kwargs.update({"blocks": json.dumps([b.to_dict() if isinstance(b, Block) else b for b in blocks])})
        return self.api_call("files.completeUploadExternal", params=kwargs)

    def functions_completeSuccess(
        self,
        *,
        function_execution_id: str,
        outputs: Dict[str, Any],
        **kwargs,
    ) -> SlackResponse:
        """Signal the successful completion of a function.

        https://docs.slack.dev/reference/methods/functions.completeSuccess
        """
        kwargs.update({"function_execution_id": function_execution_id, "outputs": json.dumps(outputs)})
        return self.api_call("functions.completeSuccess", params=kwargs)

    def functions_completeError(
        self,
        *,
        function_execution_id: str,
        error: str,
        **kwargs,
    ) -> SlackResponse:
        """Signal the failure to execute a function.

        https://docs.slack.dev/reference/methods/functions.completeError
        """
        kwargs.update({"function_execution_id": function_execution_id, "error": error})
        return self.api_call("functions.completeError", params=kwargs)

    def functions_distributions_permissions_add(
        self,
        *,
        function_id: Optional[str] = None,
        function_callback_id: Optional[str] = None,
        function_app_id: Optional[str] = None,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Grant users access to a custom slack function if its permission_type is set to named_entities.

        https://docs.slack.dev/reference/methods/functions.distributions.permissions.add

        Args:
            function_id: The encoded ID of the function
            function_callback_id: The callback ID defined in the function's definition file
            function_app_id: The encoded ID of the app
            user_ids: List of encoded user IDs
        """
        kwargs.update(
            {
                "function_id": function_id,
                "function_callback_id": function_callback_id,
                "function_app_id": function_app_id,
            }
        )
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("functions.distributions.permissions.add", params=kwargs)

    def functions_distributions_permissions_list(
        self,
        *,
        function_id: Optional[str] = None,
        function_callback_id: Optional[str] = None,
        function_app_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List the access type of a custom slack function and include the users, team or org ids with access if its permission_type is set to named_entities.

        https://docs.slack.dev/reference/methods/functions.distributions.permissions.list

        Args:
            function_id: The encoded ID of the function
            function_callback_id: The callback ID defined in the function's definition file
            function_app_id: The encoded ID of the app
        """  # noqa: E501
        kwargs.update(
            {
                "function_id": function_id,
                "function_callback_id": function_callback_id,
                "function_app_id": function_app_id,
            }
        )
        return self.api_call("functions.distributions.permissions.list", params=kwargs)

    def functions_distributions_permissions_remove(
        self,
        *,
        function_id: Optional[str] = None,
        function_callback_id: Optional[str] = None,
        function_app_id: Optional[str] = None,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revoke user access to a custom slack function if permission_type set to named_entities.

        https://docs.slack.dev/reference/methods/functions.distributions.permissions.remove

        Args:
            function_id: The encoded ID of the function
            function_callback_id: The callback ID defined in the function's definition file
            function_app_id: The encoded ID of the app.
            user_ids: List of encoded user IDs
        """
        kwargs.update(
            {
                "function_id": function_id,
                "function_callback_id": function_callback_id,
                "function_app_id": function_app_id,
            }
        )
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        return self.api_call("functions.distributions.permissions.remove", params=kwargs)

    def functions_distributions_permissions_set(
        self,
        *,
        permission_type: str,
        function_id: Optional[str] = None,
        function_callback_id: Optional[str] = None,
        function_app_id: Optional[str] = None,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        org_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the access type of a custom slack function and define the users, team or org ids to be granted access if permission_type is set to named_entities.

        https://docs.slack.dev/reference/methods/functions.distributions.permissions.set

        Args:
            permission_type: The type of permission that defines how the function can be distributed
            function_id: The encoded ID of the function
            function_callback_id: The callback ID defined in the function's definition file
            function_app_id: The encoded ID of the app
            user_ids: List of encoded user IDs
            team_ids: List of team IDs to allow for named_entities permission
            org_ids: List of org IDs to allow for named_entities permission
        """  # noqa: E501
        kwargs.update(
            {
                "permission_type": permission_type,
                "function_id": function_id,
                "function_callback_id": function_callback_id,
                "function_app_id": function_app_id,
            }
        )
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        if isinstance(org_ids, (list, tuple)):
            kwargs.update({"org_ids": ",".join(org_ids)})
        else:
            kwargs.update({"org_ids": org_ids})
        return self.api_call("functions.distributions.permissions.set", params=kwargs)

    def functions_workflows_steps_list(
        self,
        *,
        function_id: str,
        workflow_id: Optional[str] = None,
        workflow: Optional[str] = None,
        workflow_app_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List the steps of a specific function of a workflow's versions.

        https://docs.slack.dev/reference/methods/functions.workflows.steps.list

        Args:
            function_id: The ID of the function to query
            workflow_id: The workflow ID, starts with Wf*
            workflow: The workflow encoded ID or workflow reference
            workflow_app_id: The app tied to the workflow reference.
        """
        kwargs.update(
            {
                "function_id": function_id,
                "workflow_id": workflow_id,
                "workflow": workflow,
                "workflow_app_id": workflow_app_id,
            }
        )
        return self.api_call("functions.workflows.steps.list", params=kwargs)

    def functions_workflows_steps_responses_export(
        self,
        *,
        step_id: str,
        workflow_id: Optional[str] = None,
        workflow: Optional[str] = None,
        workflow_app_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Download form responses of a workflow.

        https://docs.slack.dev/reference/methods/functions.workflows.steps.responses.export

        Args:
            step_id: The ID of the OpenForm step to export.
            workflow_id: The workflow ID, starts with Wf*
            workflow: The workflow encoded ID or workflow reference
            workflow_app_id: The app tied to the workflow reference.
        """
        kwargs.update(
            {
                "step_id": step_id,
                "workflow_id": workflow_id,
                "workflow": workflow,
                "workflow_app_id": workflow_app_id,
            }
        )
        return self.api_call("functions.workflows.steps.responses.export", params=kwargs)

    # --------------------------
    # Deprecated: groups.*
    # You can use conversations.* APIs instead.
    # https://docs.slack.dev/changelog/2020-01-deprecating-antecedents-to-the-conversations-api/
    # --------------------------

    def groups_archive(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Archives a private channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.archive", json=kwargs)

    def groups_create(
        self,
        *,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Creates a private channel."""
        kwargs.update({"name": name})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.create", json=kwargs)

    def groups_createChild(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Clones and archives a private channel."""
        kwargs.update({"channel": channel})
        return self.api_call("groups.createChild", http_verb="GET", params=kwargs)

    def groups_history(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Fetches history of messages and events from a private channel."""
        kwargs.update({"channel": channel})
        return self.api_call("groups.history", http_verb="GET", params=kwargs)

    def groups_info(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about a private channel."""
        kwargs.update({"channel": channel})
        return self.api_call("groups.info", http_verb="GET", params=kwargs)

    def groups_invite(
        self,
        *,
        channel: str,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Invites a user to a private channel."""
        kwargs.update({"channel": channel, "user": user})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.invite", json=kwargs)

    def groups_kick(
        self,
        *,
        channel: str,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Removes a user from a private channel."""
        kwargs.update({"channel": channel, "user": user})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.kick", json=kwargs)

    def groups_leave(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Leaves a private channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.leave", json=kwargs)

    def groups_list(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Lists private channels that the calling user has access to."""
        return self.api_call("groups.list", http_verb="GET", params=kwargs)

    def groups_mark(
        self,
        *,
        channel: str,
        ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the read cursor in a private channel."""
        kwargs.update({"channel": channel, "ts": ts})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.mark", json=kwargs)

    def groups_open(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Opens a private channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.open", json=kwargs)

    def groups_rename(
        self,
        *,
        channel: str,
        name: str,
        **kwargs,
    ) -> SlackResponse:
        """Renames a private channel."""
        kwargs.update({"channel": channel, "name": name})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.rename", json=kwargs)

    def groups_replies(
        self,
        *,
        channel: str,
        thread_ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a thread of messages posted to a private channel."""
        kwargs.update({"channel": channel, "thread_ts": thread_ts})
        return self.api_call("groups.replies", http_verb="GET", params=kwargs)

    def groups_setPurpose(
        self,
        *,
        channel: str,
        purpose: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the purpose for a private channel."""
        kwargs.update({"channel": channel, "purpose": purpose})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.setPurpose", json=kwargs)

    def groups_setTopic(
        self,
        *,
        channel: str,
        topic: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the topic for a private channel."""
        kwargs.update({"channel": channel, "topic": topic})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.setTopic", json=kwargs)

    def groups_unarchive(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Unarchives a private channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("groups.unarchive", json=kwargs)

    # --------------------------
    # Deprecated: im.*
    # You can use conversations.* APIs instead.
    # https://docs.slack.dev/changelog/2020-01-deprecating-antecedents-to-the-conversations-api/
    # --------------------------

    def im_close(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Close a direct message channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("im.close", json=kwargs)

    def im_history(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Fetches history of messages and events from direct message channel."""
        kwargs.update({"channel": channel})
        return self.api_call("im.history", http_verb="GET", params=kwargs)

    def im_list(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Lists direct message channels for the calling user."""
        return self.api_call("im.list", http_verb="GET", params=kwargs)

    def im_mark(
        self,
        *,
        channel: str,
        ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the read cursor in a direct message channel."""
        kwargs.update({"channel": channel, "ts": ts})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("im.mark", json=kwargs)

    def im_open(
        self,
        *,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Opens a direct message channel."""
        kwargs.update({"user": user})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("im.open", json=kwargs)

    def im_replies(
        self,
        *,
        channel: str,
        thread_ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a thread of messages posted to a direct message conversation."""
        kwargs.update({"channel": channel, "thread_ts": thread_ts})
        return self.api_call("im.replies", http_verb="GET", params=kwargs)

    # --------------------------

    def migration_exchange(
        self,
        *,
        users: Union[str, Sequence[str]],
        team_id: Optional[str] = None,
        to_old: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """For Enterprise Grid workspaces, map local user IDs to global user IDs.

        https://docs.slack.dev/reference/methods/migration.exchange
        """
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        kwargs.update({"team_id": team_id, "to_old": to_old})
        return self.api_call("migration.exchange", http_verb="GET", params=kwargs)

    # --------------------------
    # Deprecated: mpim.*
    # You can use conversations.* APIs instead.
    # https://docs.slack.dev/changelog/2020-01-deprecating-antecedents-to-the-conversations-api/
    # --------------------------

    def mpim_close(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Closes a multiparty direct message channel."""
        kwargs.update({"channel": channel})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("mpim.close", json=kwargs)

    def mpim_history(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Fetches history of messages and events from a multiparty direct message."""
        kwargs.update({"channel": channel})
        return self.api_call("mpim.history", http_verb="GET", params=kwargs)

    def mpim_list(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Lists multiparty direct message channels for the calling user."""
        return self.api_call("mpim.list", http_verb="GET", params=kwargs)

    def mpim_mark(
        self,
        *,
        channel: str,
        ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Sets the read cursor in a multiparty direct message channel."""
        kwargs.update({"channel": channel, "ts": ts})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("mpim.mark", json=kwargs)

    def mpim_open(
        self,
        *,
        users: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """This method opens a multiparty direct message."""
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        return self.api_call("mpim.open", params=kwargs)

    def mpim_replies(
        self,
        *,
        channel: str,
        thread_ts: str,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a thread of messages posted to a direct message conversation from a multiparty direct message."""
        kwargs.update({"channel": channel, "thread_ts": thread_ts})
        return self.api_call("mpim.replies", http_verb="GET", params=kwargs)

    # --------------------------

    def oauth_v2_access(
        self,
        *,
        client_id: str,
        client_secret: Optional[str] = None,
        # This field is required when processing the OAuth redirect URL requests
        # while it's absent for token rotation
        code: Optional[str] = None,
        code_verifier: Optional[str] = None,
        redirect_uri: Optional[str] = None,
        # This field is required for token rotation
        grant_type: Optional[str] = None,
        # This field is required for token rotation
        refresh_token: Optional[str] = None,
        assertion: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Exchanges a temporary OAuth verifier code for an access token.

        https://docs.slack.dev/reference/methods/oauth.v2.access

        Args:
            client_id: Issued when you created your application.
            client_secret: Issued when you created your application.
            code: The `code` param returned via the OAuth callback.
            code_verifier: The code_verifier param used to generate the code_challenge originally. Used for PKCE.
            redirect_uri: This must match the originally submitted URI (if one was sent).
            grant_type: The `grant_type` param as described in the OAuth spec.
            refresh_token: The `refresh_token` param as described in the OAuth spec.
            assertion: Identity assertion JWT authorization grant
        """
        if redirect_uri is not None:
            kwargs.update({"redirect_uri": redirect_uri})
        if code is not None:
            kwargs.update({"code": code})
        if code_verifier is not None:
            kwargs.update({"code_verifier": code_verifier})
        if grant_type is not None:
            kwargs.update({"grant_type": grant_type})
        if refresh_token is not None:
            kwargs.update({"refresh_token": refresh_token})
        if assertion is not None:
            kwargs.update({"assertion": assertion})
        if client_secret is None:
            kwargs.update({"client_id": client_id})
            return self.api_call("oauth.v2.access", data=kwargs)
        return self.api_call(
            "oauth.v2.access",
            data=kwargs,
            auth={"client_id": client_id, "client_secret": client_secret},
        )

    def oauth_access(
        self,
        *,
        client_id: str,
        client_secret: str,
        code: str,
        redirect_uri: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Exchanges a temporary OAuth verifier code for an access token.

        https://docs.slack.dev/reference/methods/oauth.access
        """
        if redirect_uri is not None:
            kwargs.update({"redirect_uri": redirect_uri})
        kwargs.update({"code": code})
        return self.api_call(
            "oauth.access",
            data=kwargs,
            auth={"client_id": client_id, "client_secret": client_secret},
        )

    def oauth_v2_beginShortTokenRotation(
        self,
        *,
        client_id: str,
        client_secret: str,
        token: str,
        **kwargs,
    ) -> SlackResponse:
        """Call this to rotate the secret on an old API token with a short secret.

        Must be paired with a call to oauth.v2.completeShortTokenRotation to confirm the change.

        https://docs.slack.dev/reference/methods/oauth.v2.beginShortTokenRotation

        Args:
            client_id: Issued when you created your application. Must be the app the token being rotated was issued to.
            client_secret: Issued when you created your application.
            token: The xoxp token being rotated.
        """
        kwargs.update({"client_id": client_id, "client_secret": client_secret})
        return self.api_call("oauth.v2.beginShortTokenRotation", params={"token": token}, data=kwargs)

    def oauth_v2_completeShortTokenRotation(
        self,
        *,
        client_id: str,
        client_secret: str,
        token: str,
        new_token: str,
        **kwargs,
    ) -> SlackResponse:
        """Call this to finish rotating the secret on an old API token with a short secret.

        Must be paired with a call to oauth.v2.beginShortTokenRotation to start the process.

        https://docs.slack.dev/reference/methods/oauth.v2.completeShortTokenRotation

        Args:
            client_id: Issued when you created your application. Must be the app the token being rotated was issued to.
            client_secret: Issued when you created your application.
            token: The original short xoxp token being rotated (the one passed to oauth.v2.beginShortTokenRotation).
              Authenticates the request.
            new_token: The new xoxp token returned by oauth.v2.beginShortTokenRotation.
        """
        kwargs.update({"client_id": client_id, "client_secret": client_secret, "new_token": new_token})
        return self.api_call("oauth.v2.completeShortTokenRotation", params={"token": token}, data=kwargs)

    def oauth_v2_exchange(
        self,
        *,
        token: str,
        client_id: str,
        client_secret: str,
        **kwargs,
    ) -> SlackResponse:
        """Exchanges a legacy access token for a new expiring access token and refresh token.

        https://docs.slack.dev/reference/methods/oauth.v2.exchange
        """
        kwargs.update({"client_id": client_id, "client_secret": client_secret})
        return self.api_call("oauth.v2.exchange", params={"token": token}, data=kwargs)

    def oauth_v2_user_access(
        self,
        *,
        client_id: str,
        client_secret: Optional[str] = None,
        code: Optional[str] = None,
        code_verifier: Optional[str] = None,
        redirect_uri: Optional[str] = None,
        grant_type: Optional[str] = None,
        refresh_token: Optional[str] = None,
        assertion: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Exchanges a temporary OAuth verifier code for a user access token.

        https://docs.slack.dev/reference/methods/oauth.v2.user.access

        Args:
            client_id: Issued when you created your application.
            client_secret: Issued when you created your application.
            code: The `code` param returned via the OAuth callback.
            code_verifier: The code_verifier param used to generate the code_challenge originally. Used for PKCE.
            redirect_uri: This must match the originally submitted URI (if one was sent).
            grant_type: The `grant_type` param as described in the OAuth spec.
            refresh_token: The `refresh_token` param as described in the OAuth spec.
            assertion: Identity assertion JWT authorization grant.
        """
        kwargs.update(
            {
                "code": code,
                "code_verifier": code_verifier,
                "redirect_uri": redirect_uri,
                "grant_type": grant_type,
                "refresh_token": refresh_token,
                "assertion": assertion,
            }
        )
        if client_secret is None:
            kwargs.update({"client_id": client_id})
            return self.api_call("oauth.v2.user.access", data=kwargs)
        return self.api_call(
            "oauth.v2.user.access",
            data=kwargs,
            auth={"client_id": client_id, "client_secret": client_secret},
        )

    def openid_connect_token(
        self,
        client_id: str,
        client_secret: str,
        code: Optional[str] = None,
        redirect_uri: Optional[str] = None,
        grant_type: Optional[str] = None,
        refresh_token: Optional[str] = None,
        code_verifier: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Exchanges a temporary OAuth verifier code for an access token for Sign in with Slack.

        https://docs.slack.dev/reference/methods/openid.connect.token
        """
        if redirect_uri is not None:
            kwargs.update({"redirect_uri": redirect_uri})
        if code is not None:
            kwargs.update({"code": code})
        if grant_type is not None:
            kwargs.update({"grant_type": grant_type})
        if refresh_token is not None:
            kwargs.update({"refresh_token": refresh_token})
        if code_verifier is not None:
            kwargs.update({"code_verifier": code_verifier})
        return self.api_call(
            "openid.connect.token",
            data=kwargs,
            auth={"client_id": client_id, "client_secret": client_secret},
        )

    def openid_connect_userInfo(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Get the identity of a user who has authorized Sign in with Slack.

        https://docs.slack.dev/reference/methods/openid.connect.userInfo
        """
        return self.api_call("openid.connect.userInfo", params=kwargs)

    def pins_add(
        self,
        *,
        channel: str,
        timestamp: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Pins an item to a channel.

        https://docs.slack.dev/reference/methods/pins.add
        """
        kwargs.update({"channel": channel, "timestamp": timestamp})
        return self.api_call("pins.add", params=kwargs)

    def pins_list(
        self,
        *,
        channel: str,
        **kwargs,
    ) -> SlackResponse:
        """Lists items pinned to a channel.

        https://docs.slack.dev/reference/methods/pins.list
        """
        kwargs.update({"channel": channel})
        return self.api_call("pins.list", http_verb="GET", params=kwargs)

    def pins_remove(
        self,
        *,
        channel: str,
        timestamp: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Un-pins an item from a channel.

        https://docs.slack.dev/reference/methods/pins.remove
        """
        kwargs.update({"channel": channel, "timestamp": timestamp})
        return self.api_call("pins.remove", params=kwargs)

    def reactions_add(
        self,
        *,
        channel: str,
        name: str,
        timestamp: str,
        **kwargs,
    ) -> SlackResponse:
        """Adds a reaction to an item.

        https://docs.slack.dev/reference/methods/reactions.add
        """
        kwargs.update({"channel": channel, "name": name, "timestamp": timestamp})
        return self.api_call("reactions.add", params=kwargs)

    def reactions_get(
        self,
        *,
        channel: Optional[str] = None,
        file: Optional[str] = None,
        file_comment: Optional[str] = None,
        full: Optional[bool] = None,
        timestamp: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets reactions for an item.

        https://docs.slack.dev/reference/methods/reactions.get
        """
        kwargs.update(
            {
                "channel": channel,
                "file": file,
                "file_comment": file_comment,
                "full": full,
                "timestamp": timestamp,
            }
        )
        return self.api_call("reactions.get", http_verb="GET", params=kwargs)

    def reactions_list(
        self,
        *,
        count: Optional[int] = None,
        cursor: Optional[str] = None,
        full: Optional[bool] = None,
        limit: Optional[int] = None,
        page: Optional[int] = None,
        team_id: Optional[str] = None,
        user: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists reactions made by a user.

        https://docs.slack.dev/reference/methods/reactions.list
        """
        kwargs.update(
            {
                "count": count,
                "cursor": cursor,
                "full": full,
                "limit": limit,
                "page": page,
                "team_id": team_id,
                "user": user,
            }
        )
        return self.api_call("reactions.list", http_verb="GET", params=kwargs)

    def reactions_remove(
        self,
        *,
        name: str,
        channel: Optional[str] = None,
        file: Optional[str] = None,
        file_comment: Optional[str] = None,
        timestamp: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Removes a reaction from an item.

        https://docs.slack.dev/reference/methods/reactions.remove
        """
        kwargs.update(
            {
                "name": name,
                "channel": channel,
                "file": file,
                "file_comment": file_comment,
                "timestamp": timestamp,
            }
        )
        return self.api_call("reactions.remove", params=kwargs)

    def reminders_add(
        self,
        *,
        text: str,
        time: str,
        team_id: Optional[str] = None,
        user: Optional[str] = None,
        recurrence: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Creates a reminder.

        https://docs.slack.dev/reference/methods/reminders.add
        """
        kwargs.update(
            {
                "text": text,
                "time": time,
                "team_id": team_id,
                "user": user,
                "recurrence": recurrence,
            }
        )
        return self.api_call("reminders.add", params=kwargs)

    def reminders_complete(
        self,
        *,
        reminder: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Marks a reminder as complete.

        https://docs.slack.dev/reference/methods/reminders.complete
        """
        kwargs.update({"reminder": reminder, "team_id": team_id})
        return self.api_call("reminders.complete", params=kwargs)

    def reminders_delete(
        self,
        *,
        reminder: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a reminder.

        https://docs.slack.dev/reference/methods/reminders.delete
        """
        kwargs.update({"reminder": reminder, "team_id": team_id})
        return self.api_call("reminders.delete", params=kwargs)

    def reminders_info(
        self,
        *,
        reminder: str,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about a reminder.

        https://docs.slack.dev/reference/methods/reminders.info
        """
        kwargs.update({"reminder": reminder, "team_id": team_id})
        return self.api_call("reminders.info", http_verb="GET", params=kwargs)

    def reminders_list(
        self,
        *,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists all reminders created by or for a given user.

        https://docs.slack.dev/reference/methods/reminders.list
        """
        kwargs.update({"team_id": team_id})
        return self.api_call("reminders.list", http_verb="GET", params=kwargs)

    def rtm_connect(
        self,
        *,
        batch_presence_aware: Optional[bool] = None,
        presence_sub: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Starts a Real Time Messaging session.

        https://docs.slack.dev/reference/methods/rtm.connect
        """
        kwargs.update({"batch_presence_aware": batch_presence_aware, "presence_sub": presence_sub})
        return self.api_call("rtm.connect", http_verb="GET", params=kwargs)

    def rtm_start(
        self,
        *,
        batch_presence_aware: Optional[bool] = None,
        include_locale: Optional[bool] = None,
        mpim_aware: Optional[bool] = None,
        no_latest: Optional[bool] = None,
        no_unreads: Optional[bool] = None,
        presence_sub: Optional[bool] = None,
        simple_latest: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Starts a Real Time Messaging session.

        https://docs.slack.dev/reference/methods/rtm.start
        """
        kwargs.update(
            {
                "batch_presence_aware": batch_presence_aware,
                "include_locale": include_locale,
                "mpim_aware": mpim_aware,
                "no_latest": no_latest,
                "no_unreads": no_unreads,
                "presence_sub": presence_sub,
                "simple_latest": simple_latest,
            }
        )
        return self.api_call("rtm.start", http_verb="GET", params=kwargs)

    def search_all(
        self,
        *,
        query: str,
        count: Optional[int] = None,
        highlight: Optional[bool] = None,
        page: Optional[int] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Searches for messages and files matching a query.

        https://docs.slack.dev/reference/methods/search.all
        """
        kwargs.update(
            {
                "query": query,
                "count": count,
                "highlight": highlight,
                "page": page,
                "sort": sort,
                "sort_dir": sort_dir,
                "team_id": team_id,
            }
        )
        return self.api_call("search.all", http_verb="GET", params=kwargs)

    def search_files(
        self,
        *,
        query: str,
        count: Optional[int] = None,
        highlight: Optional[bool] = None,
        page: Optional[int] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Searches for files matching a query.

        https://docs.slack.dev/reference/methods/search.files
        """
        kwargs.update(
            {
                "query": query,
                "count": count,
                "highlight": highlight,
                "page": page,
                "sort": sort,
                "sort_dir": sort_dir,
                "team_id": team_id,
            }
        )
        return self.api_call("search.files", http_verb="GET", params=kwargs)

    def search_messages(
        self,
        *,
        query: str,
        count: Optional[int] = None,
        cursor: Optional[str] = None,
        highlight: Optional[bool] = None,
        page: Optional[int] = None,
        sort: Optional[str] = None,
        sort_dir: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Searches for messages matching a query.

        https://docs.slack.dev/reference/methods/search.messages
        """
        kwargs.update(
            {
                "query": query,
                "count": count,
                "cursor": cursor,
                "highlight": highlight,
                "page": page,
                "sort": sort,
                "sort_dir": sort_dir,
                "team_id": team_id,
            }
        )
        return self.api_call("search.messages", http_verb="GET", params=kwargs)

    def slackbot_feedback_list(
        self,
        *,
        since: int,
        until: int,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List the feedback people gave Slackbot in this org, newest first. Only the last 30 days are kept.

        https://docs.slack.dev/reference/methods/slackbot.feedback.list

        Args:
            since: Start of the window in unix seconds, included. Must be within the last 30 days on the first page. Later
              pages with a `cursor` keep the same `since`.
            until: End of the window in unix seconds, included.
            limit: Maximum number of feedback items to return. Must be between 1 and 200 both inclusive.
            cursor: Set `cursor` to `next_cursor` returned by the previous call to get the next page.
        """
        kwargs.update(
            {
                "since": since,
                "until": until,
                "limit": limit,
                "cursor": cursor,
            }
        )
        return self.api_call("slackbot.feedback.list", params=kwargs)

    def slackbot_skills_create(
        self,
        *,
        display_name: str,
        instructions: Optional[str] = None,
        canvas_id: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        example_prompt: Optional[str] = None,
        mcp_servers: Optional[Union[str, Sequence[Dict[str, Any]]]] = None,
        custom_category_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Creates a skill from markdown instructions, or turns an existing canvas the caller owns into a skill.

        https://docs.slack.dev/reference/methods/slackbot.skills.create

        Args:
            display_name: Human-readable label. Max 255 characters; not unique.
            instructions: Markdown body of the skill. Send exactly one of `instructions` or `canvas_id`.
            canvas_id: Canvas the caller owns to turn into a skill. Send exactly one of `instructions` or `canvas_id`.
            description: When Slackbot should use the skill. Max 400 characters.
            category: One of the skill categories.
            example_prompt: Max 200 characters. May contain `{skill}`, which becomes the skill mention.
            mcp_servers: Apps the skill needs, capped at the caller's MCP server limit. Declaring an app doesn't grant
              access to it.
            custom_category_id: An existing custom category ID from the caller's organization. Requires custom
              categories to be enabled for the caller. Cannot be combined with `category`.
        """
        kwargs.update(
            {
                "display_name": display_name,
                "instructions": instructions,
                "canvas_id": canvas_id,
                "description": description,
                "category": category,
                "example_prompt": example_prompt,
                "custom_category_id": custom_category_id,
            }
        )
        if isinstance(mcp_servers, (list, tuple)):
            kwargs.update({"mcp_servers": json.dumps(mcp_servers)})
        else:
            kwargs.update({"mcp_servers": mcp_servers})
        return self.api_call("slackbot.skills.create", params=kwargs)

    def slackbot_skills_delete(
        self,
        *,
        skill_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a Slackbot skill and its canvas, and removes it from every library, skill set, and the org catalog.

        https://docs.slack.dev/reference/methods/slackbot.skills.delete

        Args:
            skill_id: Skill to delete.
        """
        kwargs.update({"skill_id": skill_id})
        return self.api_call("slackbot.skills.delete", params=kwargs)

    def slackbot_skills_info(
        self,
        *,
        skill_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Returns one Slackbot skill, including its instructions.

        https://docs.slack.dev/reference/methods/slackbot.skills.info

        Args:
            skill_id: Skill to fetch: a canvas file ID or a `builtin:` reference.
        """
        kwargs.update({"skill_id": skill_id})
        return self.api_call("slackbot.skills.info", params=kwargs)

    def slackbot_skills_library_add(
        self,
        *,
        skill_id: str,
        app_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Turns a skill on in the caller's personal library.

        https://docs.slack.dev/reference/methods/slackbot.skills.library.add

        Args:
            skill_id: Skill to turn on for the caller.
            app_id: Encoded ID of an agent app. Turns the skill on for that agent only, leaving the caller's own library
              unchanged. A token issued to an app can only pass that app's own ID. Seamless user tokens can't pass
              `app_id`.
        """
        kwargs.update({"skill_id": skill_id, "app_id": app_id})
        return self.api_call("slackbot.skills.library.add", params=kwargs)

    def slackbot_skills_library_remove(
        self,
        *,
        skill_id: str,
        app_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Turns a skill off in the caller's personal library.

        https://docs.slack.dev/reference/methods/slackbot.skills.library.remove

        Args:
            skill_id: Skill to turn off for the caller.
            app_id: Encoded ID of an agent app. Turns the skill off for that agent only, leaving the caller's own
              library unchanged. A token issued to an app can only pass that app's own ID. Seamless user tokens can't
              pass `app_id`.
        """
        kwargs.update({"skill_id": skill_id, "app_id": app_id})
        return self.api_call("slackbot.skills.library.remove", params=kwargs)

    def slackbot_skills_list(
        self,
        *,
        filter: Optional[str] = None,
        category: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        app_id: Optional[str] = None,
        custom_category_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists Slackbot skills from the caller's point of view. Instructions are not included.

        https://docs.slack.dev/reference/methods/slackbot.skills.list

        Args:
            filter: `library`: skills enabled for the caller, including auto-enabled skills and skills from skill sets.
              `owned`: skills the caller created. `catalog`: the organization's official skills.
            category: Only return skills in this built-in category. Cannot be combined with `custom_category_id`.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor` attribute
              returned by a previous request's `response_metadata`. Must be used with the same `filter` and `category`.
            limit: The maximum number of skills to return. Fewer may be returned even when more remain.
            app_id: Encoded ID of an agent app. Returns only the skills the caller turned on for that agent, instead of
              the caller's own library. `filter` must be `library` (the default). A token issued to an app can only pass
              that app's own ID. Seamless user tokens can't pass `app_id`.
            custom_category_id: Only return skills in this custom category from the caller's organization. Requires
              custom categories to be enabled for the caller. Cannot be combined with `category`.
        """
        kwargs.update(
            {
                "filter": filter,
                "category": category,
                "cursor": cursor,
                "limit": limit,
                "app_id": app_id,
                "custom_category_id": custom_category_id,
            }
        )
        return self.api_call("slackbot.skills.list", params=kwargs)

    def slackbot_skills_update(
        self,
        *,
        skill_id: str,
        display_name: Optional[str] = None,
        instructions: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        example_prompt: Optional[str] = None,
        mcp_servers: Optional[Union[str, Sequence[Dict[str, Any]]]] = None,
        custom_category_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Changes a Slackbot skill's instructions or metadata.

        Only the inputs you send are changed; a call that changes nothing succeeds without writing.

        https://docs.slack.dev/reference/methods/slackbot.skills.update

        Args:
            skill_id: Skill to change.
            display_name: Human-readable label. Max 255 characters.
            instructions: Markdown that replaces the whole document.
            description: When Slackbot should use the skill. Max 400 characters. Send an empty string to clear.
            category: One of the skill categories. Send an empty string to clear.
            example_prompt: Max 200 characters. May contain `{skill}`. Send an empty string to clear.
            mcp_servers: Apps the skill needs. Replaces the whole list; send `[]` to clear.
            custom_category_id: An existing custom category ID from the caller's organization. Replaces the current
              category. Requires custom categories to be enabled for the caller. Cannot be combined with `category`;
              omit both fields to leave the category unchanged.
        """
        kwargs.update(
            {
                "skill_id": skill_id,
                "display_name": display_name,
                "instructions": instructions,
                "description": description,
                "category": category,
                "example_prompt": example_prompt,
                "custom_category_id": custom_category_id,
            }
        )
        if isinstance(mcp_servers, (list, tuple)):
            kwargs.update({"mcp_servers": json.dumps(mcp_servers)})
        else:
            kwargs.update({"mcp_servers": mcp_servers})
        return self.api_call("slackbot.skills.update", params=kwargs)

    def slackbot_skillSets_create(
        self,
        *,
        display_name: str,
        description: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Creates an empty, private Slackbot skill set and attempts to add it to the caller's library.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.create

        Args:
            display_name: Human-readable label, 1 to 255 characters. Not unique.
            description: What the skill set is for. Max 2,000 characters.
        """
        kwargs.update({"display_name": display_name, "description": description})
        return self.api_call("slackbot.skillSets.create", params=kwargs)

    def slackbot_skillSets_delete(
        self,
        *,
        skill_set_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Deletes a Slackbot skill set. The skills in it, and their library entries, are kept.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.delete

        Args:
            skill_set_id: Skill set to delete.
        """
        kwargs.update({"skill_set_id": skill_set_id})
        return self.api_call("slackbot.skillSets.delete", params=kwargs)

    def slackbot_skillSets_info(
        self,
        *,
        skill_set_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Returns one Slackbot skill set and the skills in it, in display order.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.info

        Args:
            skill_set_id: Skill set to fetch.
        """
        kwargs.update({"skill_set_id": skill_set_id})
        return self.api_call("slackbot.skillSets.info", params=kwargs)

    def slackbot_skillSets_items_add(
        self,
        *,
        skill_set_id: str,
        skill_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Adds skills to a Slackbot skill set.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.items.add

        Args:
            skill_set_id: Skill set to add the skills to.
            skill_ids: 1 to 20 canvas skill IDs. Each distinct ID is processed once, in the order it first appears.
              Successful items are not rolled back if other items fail.
        """
        kwargs.update({"skill_set_id": skill_set_id})
        if isinstance(skill_ids, (list, tuple)):
            kwargs.update({"skill_ids": ",".join(skill_ids)})
        else:
            kwargs.update({"skill_ids": skill_ids})
        return self.api_call("slackbot.skillSets.items.add", params=kwargs)

    def slackbot_skillSets_items_remove(
        self,
        *,
        skill_set_id: str,
        skill_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Removes skills from a Slackbot skill set.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.items.remove

        Args:
            skill_set_id: Skill set to remove the skills from.
            skill_ids: 1 to 20 skill IDs. Each distinct ID is processed once. Successful items are not rolled back if
              other items fail.
        """
        kwargs.update({"skill_set_id": skill_set_id})
        if isinstance(skill_ids, (list, tuple)):
            kwargs.update({"skill_ids": ",".join(skill_ids)})
        else:
            kwargs.update({"skill_ids": skill_ids})
        return self.api_call("slackbot.skillSets.items.remove", params=kwargs)

    def slackbot_skillSets_library_add(
        self,
        *,
        skill_set_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Adds a Slackbot skill set to the caller's library.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.library.add

        Args:
            skill_set_id: Skill set to add to the caller's library.
        """
        kwargs.update({"skill_set_id": skill_set_id})
        return self.api_call("slackbot.skillSets.library.add", params=kwargs)

    def slackbot_skillSets_library_remove(
        self,
        *,
        skill_set_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Removes a Slackbot skill set from the caller's library.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.library.remove

        Args:
            skill_set_id: Skill set to remove from the caller's library.
        """
        kwargs.update({"skill_set_id": skill_set_id})
        return self.api_call("slackbot.skillSets.library.remove", params=kwargs)

    def slackbot_skillSets_list(
        self,
        *,
        filter: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists Slackbot skill sets from the caller's point of view. The skills in each set are not included.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.list

        Args:
            filter: `library`: skill sets in the caller's library. `owned`: skill sets the caller created. `editable`:
              skill sets the caller can edit. `accessible`: skill sets the caller can view.
            cursor: Paginate through collections of data by setting the `cursor` parameter to a `next_cursor` attribute
              returned by a previous request's `response_metadata`. Must be used with the same `filter`.
            limit: The maximum number of skill sets to return. Fewer may be returned even when more remain.
        """
        kwargs.update({"filter": filter, "cursor": cursor, "limit": limit})
        return self.api_call("slackbot.skillSets.list", params=kwargs)

    def slackbot_skillSets_update(
        self,
        *,
        skill_set_id: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Changes a Slackbot skill set's display name or description.

        https://docs.slack.dev/reference/methods/slackbot.skillSets.update

        Args:
            skill_set_id: Skill set to change.
            display_name: Human-readable label, 1 to 255 characters. Not unique.
            description: What the skill set is for. Max 2,000 characters. Send an empty string to clear.
        """
        kwargs.update({"skill_set_id": skill_set_id, "display_name": display_name, "description": description})
        return self.api_call("slackbot.skillSets.update", params=kwargs)

    def slackbot_traces_list(
        self,
        *,
        since: int,
        until: int,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List Slackbot traces in this org as OTLP JSON, oldest first. Only the last 30 days are kept.

        Traces are loaded once a day, so a trace can take up to a day to show up. When pulling on a schedule, leave a gap
        of a day or more between `until` and now.

        https://docs.slack.dev/reference/methods/slackbot.traces.list

        Args:
            since: Start of the window in unix seconds, included. Must be within the last 30 days on the first page. Later
              pages with a `cursor` keep the same `since`.
            until: End of the window in unix seconds, included.
            limit: Maximum number of spans to return. Must be between 1 and 1,000 both inclusive. A trace's spans can be
              split across pages; OTel tools join them by `traceId`.
            cursor: Set `cursor` to `next_cursor` returned by the previous call to get the next page.
        """
        kwargs.update(
            {
                "since": since,
                "until": until,
                "limit": limit,
                "cursor": cursor,
            }
        )
        return self.api_call("slackbot.traces.list", params=kwargs)

    def slackLists_access_delete(
        self,
        *,
        list_id: str,
        channel_ids: Optional[List[str]] = None,
        user_ids: Optional[List[str]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revoke access to a List for specified entities.

        https://docs.slack.dev/reference/methods/slackLists.access.delete
        """
        kwargs.update({"list_id": list_id, "channel_ids": channel_ids, "user_ids": user_ids})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.access.delete", json=kwargs)

    def slackLists_access_set(
        self,
        *,
        list_id: str,
        access_level: str,
        channel_ids: Optional[List[str]] = None,
        user_ids: Optional[List[str]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the access level to a List for specified entities.

        https://docs.slack.dev/reference/methods/slackLists.access.set
        """
        kwargs.update({"list_id": list_id, "access_level": access_level, "channel_ids": channel_ids, "user_ids": user_ids})
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.access.set", json=kwargs)

    def slackLists_create(
        self,
        *,
        name: str,
        description_blocks: Optional[Union[str, Sequence[Union[Dict, RichTextBlock]]]] = None,
        schema: Optional[List[Dict[str, Any]]] = None,
        copy_from_list_id: Optional[str] = None,
        include_copied_list_records: Optional[bool] = None,
        todo_mode: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Creates a List.

        https://docs.slack.dev/reference/methods/slackLists.create
        """
        kwargs.update(
            {
                "name": name,
                "description_blocks": description_blocks,
                "schema": schema,
                "copy_from_list_id": copy_from_list_id,
                "include_copied_list_records": include_copied_list_records,
                "todo_mode": todo_mode,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.create", json=kwargs)

    def slackLists_download_get(
        self,
        *,
        list_id: str,
        job_id: str,
        format: Optional[str] = None,
        include_archived: Optional[bool] = None,
        include_attachments: Optional[bool] = None,
        include_threads: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve List download URL from an export job to download List contents.

        https://docs.slack.dev/reference/methods/slackLists.download.get
        """
        kwargs.update(
            {
                "list_id": list_id,
                "job_id": job_id,
                "format": format,
                "include_archived": include_archived,
                "include_attachments": include_attachments,
                "include_threads": include_threads,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.download.get", json=kwargs)

    def slackLists_download_start(
        self,
        *,
        list_id: str,
        include_archived: Optional[bool] = None,
        format: Optional[str] = None,
        include_attachments: Optional[bool] = None,
        include_threads: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Initiate a job to export List contents.

        https://docs.slack.dev/reference/methods/slackLists.download.start
        """
        kwargs.update(
            {
                "list_id": list_id,
                "include_archived": include_archived,
                "format": format,
                "include_attachments": include_attachments,
                "include_threads": include_threads,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.download.start", json=kwargs)

    def slackLists_items_create(
        self,
        *,
        list_id: str,
        duplicated_item_id: Optional[str] = None,
        parent_item_id: Optional[str] = None,
        initial_fields: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Add a new item to an existing List.

        https://docs.slack.dev/reference/methods/slackLists.items.create
        """
        kwargs.update(
            {
                "list_id": list_id,
                "duplicated_item_id": duplicated_item_id,
                "parent_item_id": parent_item_id,
                "initial_fields": initial_fields,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.items.create", json=kwargs)

    def slackLists_items_delete(
        self,
        *,
        list_id: str,
        id: str,
        **kwargs,
    ) -> SlackResponse:
        """Deletes an item from an existing List.

        https://docs.slack.dev/reference/methods/slackLists.items.delete
        """
        kwargs.update(
            {
                "list_id": list_id,
                "id": id,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.items.delete", json=kwargs)

    def slackLists_items_deleteMultiple(
        self,
        *,
        list_id: str,
        ids: List[str],
        **kwargs,
    ) -> SlackResponse:
        """Deletes multiple items from an existing List.

        https://docs.slack.dev/reference/methods/slackLists.items.deleteMultiple
        """
        kwargs.update(
            {
                "list_id": list_id,
                "ids": ids,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.items.deleteMultiple", json=kwargs)

    def slackLists_items_info(
        self,
        *,
        list_id: str,
        id: str,
        include_is_subscribed: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get a row from a List.

        https://docs.slack.dev/reference/methods/slackLists.items.info
        """
        kwargs.update(
            {
                "list_id": list_id,
                "id": id,
                "include_is_subscribed": include_is_subscribed,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.items.info", json=kwargs)

    def slackLists_items_list(
        self,
        *,
        list_id: str,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        archived: Optional[bool] = None,
        include_list: Optional[bool] = None,
        view_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Get records from a List.

        https://docs.slack.dev/reference/methods/slackLists.items.list
        """
        kwargs.update(
            {
                "list_id": list_id,
                "limit": limit,
                "cursor": cursor,
                "archived": archived,
                "include_list": include_list,
                "view_id": view_id,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.items.list", json=kwargs)

    def slackLists_items_update(
        self,
        *,
        list_id: str,
        cells: List[Dict[str, Any]],
        **kwargs,
    ) -> SlackResponse:
        """Updates cells in a List.

        https://docs.slack.dev/reference/methods/slackLists.items.update
        """
        kwargs.update(
            {
                "list_id": list_id,
                "cells": cells,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.items.update", json=kwargs)

    def slackLists_update(
        self,
        *,
        id: str,
        name: Optional[str] = None,
        description_blocks: Optional[Union[str, Sequence[Union[Dict, RichTextBlock]]]] = None,
        todo_mode: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Update a List.

        https://docs.slack.dev/reference/methods/slackLists.update
        """
        kwargs.update(
            {
                "id": id,
                "name": name,
                "description_blocks": description_blocks,
                "todo_mode": todo_mode,
            }
        )
        kwargs = _remove_none_values(kwargs)
        return self.api_call("slackLists.update", json=kwargs)

    def stars_add(
        self,
        *,
        channel: Optional[str] = None,
        file: Optional[str] = None,
        file_comment: Optional[str] = None,
        timestamp: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Adds a star to an item.

        https://docs.slack.dev/reference/methods/stars.add
        """
        kwargs.update(
            {
                "channel": channel,
                "file": file,
                "file_comment": file_comment,
                "timestamp": timestamp,
            }
        )
        return self.api_call("stars.add", params=kwargs)

    def stars_list(
        self,
        *,
        count: Optional[int] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        page: Optional[int] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists stars for a user.

        https://docs.slack.dev/reference/methods/stars.list
        """
        kwargs.update(
            {
                "count": count,
                "cursor": cursor,
                "limit": limit,
                "page": page,
                "team_id": team_id,
            }
        )
        return self.api_call("stars.list", http_verb="GET", params=kwargs)

    def stars_remove(
        self,
        *,
        channel: Optional[str] = None,
        file: Optional[str] = None,
        file_comment: Optional[str] = None,
        timestamp: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Removes a star from an item.

        https://docs.slack.dev/reference/methods/stars.remove
        """
        kwargs.update(
            {
                "channel": channel,
                "file": file,
                "file_comment": file_comment,
                "timestamp": timestamp,
            }
        )
        return self.api_call("stars.remove", params=kwargs)

    def team_accessLogs(
        self,
        *,
        before: Optional[Union[int, str]] = None,
        count: Optional[Union[int, str]] = None,
        page: Optional[Union[int, str]] = None,
        team_id: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets the access logs for the current team.

        https://docs.slack.dev/reference/methods/team.accessLogs
        """
        kwargs.update(
            {
                "before": before,
                "count": count,
                "page": page,
                "team_id": team_id,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return self.api_call("team.accessLogs", http_verb="GET", params=kwargs)

    def team_billableInfo(
        self,
        *,
        team_id: Optional[str] = None,
        user: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets billable users information for the current team.

        https://docs.slack.dev/reference/methods/team.billableInfo
        """
        kwargs.update({"team_id": team_id, "user": user})
        return self.api_call("team.billableInfo", http_verb="GET", params=kwargs)

    def team_billing_info(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Reads a workspace's billing plan information.

        https://docs.slack.dev/reference/methods/team.billing.info
        """
        return self.api_call("team.billing.info", params=kwargs)

    def team_externalTeams_disconnect(
        self,
        *,
        target_team: str,
        **kwargs,
    ) -> SlackResponse:
        """Disconnects an external organization.

        https://docs.slack.dev/reference/methods/team.externalTeams.disconnect
        """
        kwargs.update(
            {
                "target_team": target_team,
            }
        )
        return self.api_call("team.externalTeams.disconnect", params=kwargs)

    def team_externalTeams_list(
        self,
        *,
        connection_status_filter: Optional[str] = None,
        slack_connect_pref_filter: Optional[Sequence[str]] = None,
        sort_direction: Optional[str] = None,
        sort_field: Optional[str] = None,
        workspace_filter: Optional[Sequence[str]] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Returns a list of all the external teams connected and details about the connection.

        https://docs.slack.dev/reference/methods/team.externalTeams.list
        """
        kwargs.update(
            {
                "connection_status_filter": connection_status_filter,
                "sort_direction": sort_direction,
                "sort_field": sort_field,
                "cursor": cursor,
                "limit": limit,
            }
        )
        if slack_connect_pref_filter is not None:
            if isinstance(slack_connect_pref_filter, (list, tuple)):
                kwargs.update({"slack_connect_pref_filter": ",".join(slack_connect_pref_filter)})
            else:
                kwargs.update({"slack_connect_pref_filter": slack_connect_pref_filter})
        if workspace_filter is not None:
            if isinstance(workspace_filter, (list, tuple)):
                kwargs.update({"workspace_filter": ",".join(workspace_filter)})
            else:
                kwargs.update({"workspace_filter": workspace_filter})
        return self.api_call("team.externalTeams.list", http_verb="GET", params=kwargs)

    def team_info(
        self,
        *,
        team: Optional[str] = None,
        domain: Optional[str] = None,
        include_slackbot_availability: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about the current team.

        https://docs.slack.dev/reference/methods/team.info
        """
        kwargs.update({"team": team, "domain": domain, "include_slackbot_availability": include_slackbot_availability})
        return self.api_call("team.info", http_verb="GET", params=kwargs)

    def team_integrationLogs(
        self,
        *,
        app_id: Optional[str] = None,
        change_type: Optional[str] = None,
        count: Optional[Union[int, str]] = None,
        page: Optional[Union[int, str]] = None,
        service_id: Optional[str] = None,
        team_id: Optional[str] = None,
        user: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets the integration logs for the current team.

        https://docs.slack.dev/reference/methods/team.integrationLogs
        """
        kwargs.update(
            {
                "app_id": app_id,
                "change_type": change_type,
                "count": count,
                "page": page,
                "service_id": service_id,
                "team_id": team_id,
                "user": user,
            }
        )
        return self.api_call("team.integrationLogs", http_verb="GET", params=kwargs)

    def team_profile_get(
        self,
        *,
        visibility: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a team's profile.

        https://docs.slack.dev/reference/methods/team.profile.get
        """
        kwargs.update({"visibility": visibility})
        return self.api_call("team.profile.get", http_verb="GET", params=kwargs)

    def team_preferences_list(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Retrieve a list of a workspace's team preferences.

        https://docs.slack.dev/reference/methods/team.preferences.list
        """
        return self.api_call("team.preferences.list", params=kwargs)

    def todos_create(
        self,
        *,
        title: Optional[str] = None,
        date_due: Optional[int] = None,
        channel_id: Optional[str] = None,
        message_ts: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Creates a to-do for the calling user, either a free-text to-do or one sourced from a Slack message.

        https://docs.slack.dev/reference/methods/todos.create

        Args:
            title: Plain-text title for the to-do, between 1 and 500 characters. Required for a free-text to-do. Optional
              for a message-sourced to-do (`channel_id` + `message_ts`), whose title is the source message's preview
              text; a `title` passed with one is ignored.
            date_due: When the to-do is due, as a Unix timestamp in seconds. Omit to create a to-do with no due date.
              Timestamps below 2 are reserved internally and are rejected, and so are timestamps above 4294967295 (a
              timestamp in milliseconds, usually).
            channel_id: Channel of the source message. Provide together with message_ts to create a message-sourced
              to-do; omit both for a free-text to-do.
            message_ts: Timestamp of the source message. Provide together with `channel_id`; passing only one of the two
              returns `invalid_arguments`.
        """
        kwargs.update({"title": title, "date_due": date_due, "channel_id": channel_id, "message_ts": message_ts})
        return self.api_call("todos.create", params=kwargs)

    def todos_list(
        self,
        *,
        status: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_direction: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Returns the user's to-dos: saved messages and files, manually created to-dos, and Salesforce task to-dos.

        https://docs.slack.dev/reference/methods/todos.list

        Args:
            status: Filter to-dos by status. Defaults to pending.
            sort_by: Sort order for to-dos. One of `date_due`, `date_created`. Defaults to date_due.
            sort_direction: Sort direction. `asc` or `desc`. Defaults to asc.
            limit: Number of to-dos per page, between 1 and 50. Defaults to 20.
            cursor: Paginate through collections of data by setting the cursor parameter to a next_cursor attribute
              returned by a previous request.
        """
        kwargs.update(
            {
                "status": status,
                "sort_by": sort_by,
                "sort_direction": sort_direction,
                "limit": limit,
                "cursor": cursor,
            }
        )
        return self.api_call("todos.list", params=kwargs)

    def todos_update(
        self,
        *,
        todo_id: str,
        status: Optional[str] = None,
        title: Optional[str] = None,
        date_due: Optional[int] = None,
        date_snoozed_until: Optional[int] = None,
        **kwargs,
    ) -> SlackResponse:
        """Updates one of the user's to-dos: mark it complete, reschedule it, snooze it, or retitle a manual to-do.

        A Salesforce task to-do can only be snoozed or woken with this method.

        https://docs.slack.dev/reference/methods/todos.update

        Args:
            todo_id: The to-do to update, as returned in the `id` field of a `todos.list` entry.
            status: New status for the to-do. `snoozed` also requires `date_snoozed_until`. `pending` un-completes a
              completed to-do and wakes a snoozed one. Omit to leave the status unchanged.
            title: New plain-text title, up to 500 characters. Only a manual to-do (`source_type` of `manual`) carries a
              title of its own; a message- or file-sourced to-do takes its title from the source message or file, so
              passing `title` for one returns `title_not_editable`. Omit to leave the title unchanged.
            date_due: New due date as a Unix timestamp in seconds. Pass `0` to clear the due date: the to-do stays a
              to-do and keeps appearing in `todos.list`, just without a `date_due`. Omit to leave the due date unchanged.
            date_snoozed_until: Unix timestamp in seconds for when a snoozed to-do resurfaces. Required when `status`
              is `snoozed`. On its own, without a `status`, it re-snoozes an already snoozed to-do to a new time.
              Ignored when `status` is `pending` (which wakes the to-do) or `completed`.
        """
        kwargs.update(
            {
                "todo_id": todo_id,
                "status": status,
                "title": title,
                "date_due": date_due,
                "date_snoozed_until": date_snoozed_until,
            }
        )
        return self.api_call("todos.update", params=kwargs)

    def usergroups_create(
        self,
        *,
        name: str,
        additional_channels: Optional[Union[str, Sequence[str]]] = None,
        channels: Optional[Union[str, Sequence[str]]] = None,
        description: Optional[str] = None,
        enable_section: Optional[bool] = None,
        handle: Optional[str] = None,
        include_count: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Create a User Group.

        https://docs.slack.dev/reference/methods/usergroups.create
        """
        kwargs.update(
            {
                "name": name,
                "description": description,
                "enable_section": enable_section,
                "handle": handle,
                "include_count": include_count,
                "team_id": team_id,
            }
        )
        if isinstance(additional_channels, (list, tuple)):
            kwargs.update({"additional_channels": ",".join(additional_channels)})
        else:
            kwargs.update({"additional_channels": additional_channels})
        if isinstance(channels, (list, tuple)):
            kwargs.update({"channels": ",".join(channels)})
        else:
            kwargs.update({"channels": channels})
        return self.api_call("usergroups.create", params=kwargs)

    def usergroups_disable(
        self,
        *,
        usergroup: str,
        include_count: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Disable an existing User Group.

        https://docs.slack.dev/reference/methods/usergroups.disable
        """
        kwargs.update({"usergroup": usergroup, "include_count": include_count, "team_id": team_id})
        return self.api_call("usergroups.disable", params=kwargs)

    def usergroups_enable(
        self,
        *,
        usergroup: str,
        include_count: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Enable a User Group.

        https://docs.slack.dev/reference/methods/usergroups.enable
        """
        kwargs.update({"usergroup": usergroup, "include_count": include_count, "team_id": team_id})
        return self.api_call("usergroups.enable", params=kwargs)

    def usergroups_list(
        self,
        *,
        include_count: Optional[bool] = None,
        include_disabled: Optional[bool] = None,
        include_users: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all User Groups for a team.

        https://docs.slack.dev/reference/methods/usergroups.list
        """
        kwargs.update(
            {
                "include_count": include_count,
                "include_disabled": include_disabled,
                "include_users": include_users,
                "team_id": team_id,
            }
        )
        return self.api_call("usergroups.list", http_verb="GET", params=kwargs)

    def usergroups_update(
        self,
        *,
        usergroup: str,
        additional_channels: Optional[Union[str, Sequence[str]]] = None,
        channels: Optional[Union[str, Sequence[str]]] = None,
        description: Optional[str] = None,
        enable_section: Optional[bool] = None,
        handle: Optional[str] = None,
        include_count: Optional[bool] = None,
        name: Optional[str] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Update an existing User Group.

        https://docs.slack.dev/reference/methods/usergroups.update
        """
        kwargs.update(
            {
                "usergroup": usergroup,
                "description": description,
                "enable_section": enable_section,
                "handle": handle,
                "include_count": include_count,
                "name": name,
                "team_id": team_id,
            }
        )
        if isinstance(additional_channels, (list, tuple)):
            kwargs.update({"additional_channels": ",".join(additional_channels)})
        else:
            kwargs.update({"additional_channels": additional_channels})
        if isinstance(channels, (list, tuple)):
            kwargs.update({"channels": ",".join(channels)})
        else:
            kwargs.update({"channels": channels})
        return self.api_call("usergroups.update", params=kwargs)

    def usergroups_users_list(
        self,
        *,
        usergroup: str,
        include_disabled: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List all users in a User Group.

        https://docs.slack.dev/reference/methods/usergroups.users.list
        """
        kwargs.update(
            {
                "usergroup": usergroup,
                "include_disabled": include_disabled,
                "team_id": team_id,
            }
        )
        return self.api_call("usergroups.users.list", http_verb="GET", params=kwargs)

    def usergroups_users_update(
        self,
        *,
        usergroup: str,
        users: Union[str, Sequence[str]],
        additional_channels: Optional[Union[str, Sequence[str]]] = None,
        include_count: Optional[bool] = None,
        is_shared: Optional[bool] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Update the list of users for a User Group.

        https://docs.slack.dev/reference/methods/usergroups.users.update
        """
        kwargs.update(
            {
                "usergroup": usergroup,
                "include_count": include_count,
                "is_shared": is_shared,
                "team_id": team_id,
            }
        )
        if isinstance(additional_channels, (list, tuple)):
            kwargs.update({"additional_channels": ",".join(additional_channels)})
        else:
            kwargs.update({"additional_channels": additional_channels})
        if isinstance(users, (list, tuple)):
            kwargs.update({"users": ",".join(users)})
        else:
            kwargs.update({"users": users})
        return self.api_call("usergroups.users.update", params=kwargs)

    def users_conversations(
        self,
        *,
        cursor: Optional[str] = None,
        exclude_archived: Optional[bool] = None,
        exclude_muted: Optional[bool] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        types: Optional[Union[str, Sequence[str]]] = None,
        user: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """List conversations the calling user may access.

        https://docs.slack.dev/reference/methods/users.conversations
        """
        kwargs.update(
            {
                "cursor": cursor,
                "exclude_archived": exclude_archived,
                "exclude_muted": exclude_muted,
                "limit": limit,
                "team_id": team_id,
                "user": user,
            }
        )
        if isinstance(types, (list, tuple)):
            kwargs.update({"types": ",".join(types)})
        else:
            kwargs.update({"types": types})
        return self.api_call("users.conversations", http_verb="GET", params=kwargs)

    def users_deletePhoto(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Delete the user profile photo.

        https://docs.slack.dev/reference/methods/users.deletePhoto
        """
        return self.api_call("users.deletePhoto", http_verb="GET", params=kwargs)

    def users_getPresence(
        self,
        *,
        user: str,
        **kwargs,
    ) -> SlackResponse:
        """Gets user presence information.

        https://docs.slack.dev/reference/methods/users.getPresence
        """
        kwargs.update({"user": user})
        return self.api_call("users.getPresence", http_verb="GET", params=kwargs)

    def users_identity(
        self,
        **kwargs,
    ) -> SlackResponse:
        """Get a user's identity.

        https://docs.slack.dev/reference/methods/users.identity
        """
        return self.api_call("users.identity", http_verb="GET", params=kwargs)

    def users_info(
        self,
        *,
        user: str,
        include_locale: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Gets information about a user.

        https://docs.slack.dev/reference/methods/users.info
        """
        kwargs.update({"user": user, "include_locale": include_locale})
        return self.api_call("users.info", http_verb="GET", params=kwargs)

    def users_list(
        self,
        *,
        cursor: Optional[str] = None,
        include_locale: Optional[bool] = None,
        limit: Optional[int] = None,
        team_id: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Lists all users in a Slack team.

        https://docs.slack.dev/reference/methods/users.list
        """
        kwargs.update(
            {
                "cursor": cursor,
                "include_locale": include_locale,
                "limit": limit,
                "team_id": team_id,
            }
        )
        return self.api_call("users.list", http_verb="GET", params=kwargs)

    def users_lookupByEmail(
        self,
        *,
        email: str,
        **kwargs,
    ) -> SlackResponse:
        """Find a user with an email address.

        https://docs.slack.dev/reference/methods/users.lookupByEmail
        """
        kwargs.update({"email": email})
        return self.api_call("users.lookupByEmail", http_verb="GET", params=kwargs)

    def users_setPhoto(
        self,
        *,
        image: Union[str, IOBase],
        crop_w: Optional[Union[int, str]] = None,
        crop_x: Optional[Union[int, str]] = None,
        crop_y: Optional[Union[int, str]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the user profile photo.

        https://docs.slack.dev/reference/methods/users.setPhoto
        """
        kwargs.update({"crop_w": crop_w, "crop_x": crop_x, "crop_y": crop_y})
        return self.api_call("users.setPhoto", files={"image": image}, data=kwargs)

    def users_setPresence(
        self,
        *,
        presence: str,
        **kwargs,
    ) -> SlackResponse:
        """Manually sets user presence.

        https://docs.slack.dev/reference/methods/users.setPresence
        """
        kwargs.update({"presence": presence})
        return self.api_call("users.setPresence", params=kwargs)

    def users_discoverableContacts_lookup(
        self,
        email: str,
        **kwargs,
    ) -> SlackResponse:
        """Lookup an email address to see if someone is on Slack.

        https://docs.slack.dev/reference/methods/users.discoverableContacts.lookup
        """
        kwargs.update({"email": email})
        return self.api_call("users.discoverableContacts.lookup", params=kwargs)

    def users_profile_get(
        self,
        *,
        user: Optional[str] = None,
        include_labels: Optional[bool] = None,
        **kwargs,
    ) -> SlackResponse:
        """Retrieves a user's profile information.

        https://docs.slack.dev/reference/methods/users.profile.get
        """
        kwargs.update({"user": user, "include_labels": include_labels})
        return self.api_call("users.profile.get", http_verb="GET", params=kwargs)

    def users_profile_set(
        self,
        *,
        name: Optional[str] = None,
        value: Optional[str] = None,
        user: Optional[str] = None,
        profile: Optional[Dict] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the profile information for a user.

        https://docs.slack.dev/reference/methods/users.profile.set
        """
        kwargs.update(
            {
                "name": name,
                "profile": profile,
                "user": user,
                "value": value,
            }
        )
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "profile" parameter
        return self.api_call("users.profile.set", json=kwargs)

    def views_open(
        self,
        *,
        trigger_id: Optional[str] = None,
        interactivity_pointer: Optional[str] = None,
        view: Union[dict, View],
        **kwargs,
    ) -> SlackResponse:
        """Open a view for a user.

        https://docs.slack.dev/reference/methods/views.open
        See https://docs.slack.dev/surfaces/modals/ for details.
        """
        kwargs.update({"trigger_id": trigger_id, "interactivity_pointer": interactivity_pointer})
        if isinstance(view, View):
            kwargs.update({"view": view.to_dict()})
        else:
            kwargs.update({"view": view})
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "view" parameter
        return self.api_call("views.open", json=kwargs)

    def views_push(
        self,
        *,
        trigger_id: Optional[str] = None,
        interactivity_pointer: Optional[str] = None,
        view: Union[dict, View],
        **kwargs,
    ) -> SlackResponse:
        """Push a view onto the stack of a root view.

        Push a new view onto the existing view stack by passing a view
        payload and a valid trigger_id generated from an interaction
        within the existing modal.
        Read the modals documentation (https://docs.slack.dev/surfaces/modals/)
        to learn more about the lifecycle and intricacies of views.
        https://docs.slack.dev/reference/methods/views.push
        """
        kwargs.update({"trigger_id": trigger_id, "interactivity_pointer": interactivity_pointer})
        if isinstance(view, View):
            kwargs.update({"view": view.to_dict()})
        else:
            kwargs.update({"view": view})
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "view" parameter
        return self.api_call("views.push", json=kwargs)

    def views_update(
        self,
        *,
        view: Union[dict, View],
        external_id: Optional[str] = None,
        view_id: Optional[str] = None,
        hash: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Update an existing view.

        Update a view by passing a new view definition along with the
        view_id returned in views.open or the external_id.
        See the modals documentation (https://docs.slack.dev/surfaces/modals/#updating_views)
        to learn more about updating views and avoiding race conditions with the hash argument.
        https://docs.slack.dev/reference/methods/views.update
        """
        if isinstance(view, View):
            kwargs.update({"view": view.to_dict()})
        else:
            kwargs.update({"view": view})
        if external_id:
            kwargs.update({"external_id": external_id})
        elif view_id:
            kwargs.update({"view_id": view_id})
        else:
            raise e.SlackRequestError("Either view_id or external_id is required.")
        kwargs.update({"hash": hash})
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "view" parameter
        return self.api_call("views.update", json=kwargs)

    def views_publish(
        self,
        *,
        user_id: str,
        view: Union[dict, View],
        hash: Optional[str] = None,
        **kwargs,
    ) -> SlackResponse:
        """Publish a static view for a User.

        Create or update the view that comprises an
        app's Home tab (https://docs.slack.dev/surfaces/app-home/)
        https://docs.slack.dev/reference/methods/views.publish
        """
        kwargs.update({"user_id": user_id, "hash": hash})
        if isinstance(view, View):
            kwargs.update({"view": view.to_dict()})
        else:
            kwargs.update({"view": view})
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "view" parameter
        return self.api_call("views.publish", json=kwargs)

    def workflows_featured_add(
        self,
        *,
        channel_id: str,
        trigger_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Add featured workflows to a channel.

        https://docs.slack.dev/reference/methods/workflows.featured.add
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(trigger_ids, (list, tuple)):
            kwargs.update({"trigger_ids": ",".join(trigger_ids)})
        else:
            kwargs.update({"trigger_ids": trigger_ids})
        return self.api_call("workflows.featured.add", params=kwargs)

    def workflows_featured_list(
        self,
        *,
        channel_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """List the featured workflows for specified channels.

        https://docs.slack.dev/reference/methods/workflows.featured.list
        """
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        return self.api_call("workflows.featured.list", params=kwargs)

    def workflows_featured_remove(
        self,
        *,
        channel_id: str,
        trigger_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Remove featured workflows from a channel.

        https://docs.slack.dev/reference/methods/workflows.featured.remove
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(trigger_ids, (list, tuple)):
            kwargs.update({"trigger_ids": ",".join(trigger_ids)})
        else:
            kwargs.update({"trigger_ids": trigger_ids})
        return self.api_call("workflows.featured.remove", params=kwargs)

    def workflows_featured_set(
        self,
        *,
        channel_id: str,
        trigger_ids: Union[str, Sequence[str]],
        **kwargs,
    ) -> SlackResponse:
        """Set featured workflows for a channel.

        https://docs.slack.dev/reference/methods/workflows.featured.set
        """
        kwargs.update({"channel_id": channel_id})
        if isinstance(trigger_ids, (list, tuple)):
            kwargs.update({"trigger_ids": ",".join(trigger_ids)})
        else:
            kwargs.update({"trigger_ids": trigger_ids})
        return self.api_call("workflows.featured.set", params=kwargs)

    def workflows_stepCompleted(
        self,
        *,
        workflow_step_execute_id: str,
        outputs: Optional[dict] = None,
        **kwargs,
    ) -> SlackResponse:
        """Indicate a successful outcome of a workflow step's execution.

        https://docs.slack.dev/reference/methods/workflows.stepCompleted
        """
        kwargs.update({"workflow_step_execute_id": workflow_step_execute_id})
        if outputs is not None:
            kwargs.update({"outputs": outputs})
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "outputs" parameter
        return self.api_call("workflows.stepCompleted", json=kwargs)

    def workflows_stepFailed(
        self,
        *,
        workflow_step_execute_id: str,
        error: Dict[str, str],
        **kwargs,
    ) -> SlackResponse:
        """Indicate an unsuccessful outcome of a workflow step's execution.

        https://docs.slack.dev/reference/methods/workflows.stepFailed
        """
        kwargs.update(
            {
                "workflow_step_execute_id": workflow_step_execute_id,
                "error": error,
            }
        )
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "error" parameter
        return self.api_call("workflows.stepFailed", json=kwargs)

    def workflows_triggers_permissions_add(
        self,
        *,
        trigger_id: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        org_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Allows users to run a trigger that has its permission type set to named_entities.

        https://docs.slack.dev/reference/methods/workflows.triggers.permissions.add

        Args:
            trigger_id: Encoded ID of the trigger
            user_ids: List of encoded user IDs
            channel_ids: List of encoded channel IDs
            team_ids: List of encoded workspace IDs
            org_ids: List of encoded organization IDs
        """
        kwargs.update({"trigger_id": trigger_id})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        if isinstance(org_ids, (list, tuple)):
            kwargs.update({"org_ids": ",".join(org_ids)})
        else:
            kwargs.update({"org_ids": org_ids})
        return self.api_call("workflows.triggers.permissions.add", params=kwargs)

    def workflows_triggers_permissions_list(
        self,
        *,
        trigger_id: str,
        **kwargs,
    ) -> SlackResponse:
        """Returns the permission type of a trigger and if applicable, includes the entities that have been granted access.

        https://docs.slack.dev/reference/methods/workflows.triggers.permissions.list

        Args:
            trigger_id: Encoded ID of the trigger
        """
        kwargs.update({"trigger_id": trigger_id})
        return self.api_call("workflows.triggers.permissions.list", params=kwargs)

    def workflows_triggers_permissions_remove(
        self,
        *,
        trigger_id: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        org_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Revoke an entity's access to a trigger that has its permission type set to named_entities.

        https://docs.slack.dev/reference/methods/workflows.triggers.permissions.remove

        Args:
            trigger_id: Encoded ID of the trigger
            user_ids: List of encoded user IDs
            channel_ids: List of encoded channel IDs
            team_ids: List of encoded workspace IDs
            org_ids: List of encoded organization IDs
        """
        kwargs.update({"trigger_id": trigger_id})
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        if isinstance(org_ids, (list, tuple)):
            kwargs.update({"org_ids": ",".join(org_ids)})
        else:
            kwargs.update({"org_ids": org_ids})
        return self.api_call("workflows.triggers.permissions.remove", params=kwargs)

    def workflows_triggers_permissions_set(
        self,
        *,
        trigger_id: str,
        permission_type: str,
        user_ids: Optional[Union[str, Sequence[str]]] = None,
        channel_ids: Optional[Union[str, Sequence[str]]] = None,
        team_ids: Optional[Union[str, Sequence[str]]] = None,
        org_ids: Optional[Union[str, Sequence[str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Set the permission type for who can run a trigger.

        https://docs.slack.dev/reference/methods/workflows.triggers.permissions.set

        Args:
            trigger_id: Encoded ID of the trigger
            permission_type: The type of permission that defines who can run a trigger
            user_ids: List of encoded user IDs
            channel_ids: List of encoded channel IDs
            team_ids: List of encoded workspace IDs
            org_ids: List of encoded organization IDs
        """
        kwargs.update(
            {
                "trigger_id": trigger_id,
                "permission_type": permission_type,
            }
        )
        if isinstance(user_ids, (list, tuple)):
            kwargs.update({"user_ids": ",".join(user_ids)})
        else:
            kwargs.update({"user_ids": user_ids})
        if isinstance(channel_ids, (list, tuple)):
            kwargs.update({"channel_ids": ",".join(channel_ids)})
        else:
            kwargs.update({"channel_ids": channel_ids})
        if isinstance(team_ids, (list, tuple)):
            kwargs.update({"team_ids": ",".join(team_ids)})
        else:
            kwargs.update({"team_ids": team_ids})
        if isinstance(org_ids, (list, tuple)):
            kwargs.update({"org_ids": ",".join(org_ids)})
        else:
            kwargs.update({"org_ids": org_ids})
        return self.api_call("workflows.triggers.permissions.set", params=kwargs)

    def workflows_updateStep(
        self,
        *,
        workflow_step_edit_id: str,
        inputs: Optional[Dict[str, Any]] = None,
        outputs: Optional[List[Dict[str, str]]] = None,
        **kwargs,
    ) -> SlackResponse:
        """Update the configuration for a workflow extension step.

        https://docs.slack.dev/reference/methods/workflows.updateStep
        """
        kwargs.update({"workflow_step_edit_id": workflow_step_edit_id})
        if inputs is not None:
            kwargs.update({"inputs": inputs})
        if outputs is not None:
            kwargs.update({"outputs": outputs})
        kwargs = _remove_none_values(kwargs)
        # NOTE: Intentionally using json for the "inputs" / "outputs" parameters
        return self.api_call("workflows.updateStep", json=kwargs)
