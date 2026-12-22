# python-slack-sdk

## 3.54.0

### Minor Changes

- 555d2d6: Adds the [`question`](https://docs.slack.dev/reference/block-kit/blocks/question-block) block as `QuestionBlock`, with its questions, options and the answers Slack records once a user submits.

### Patch Changes

- 034b981: The default OAuth success page now sends an organization-wide install to the app's `manage/integrations/profile/<APP_ID>/workspaces/add` page, the path the [developing for Enterprise organizations](https://docs.slack.dev/enterprise/developing-for-enterprise-orgs) guide uses, in place of the older `manage/organization/apps/profile` path, which reaches the same page through an extra redirect. The page's browser link now opens that same page too, in place of `https://app.slack.com/client/None`.

## 3.53.0

### Minor Changes

- 8a9eede: Adds the [`admin.analytics.members.activity`](https://docs.slack.dev/reference/methods/admin.analytics.members.activity) method.
- 7fef142: Adds the [`admin.analytics.members.metadata`](https://docs.slack.dev/reference/methods/admin.analytics.members.metadata) method.
- b139ace: Adds the [`admin.analytics.messages.activity`](https://docs.slack.dev/reference/methods/admin.analytics.messages.activity) method.
- 1d4db7d: Adds the [`admin.analytics.messages.metadata`](https://docs.slack.dev/reference/methods/admin.analytics.messages.metadata) method.
- 38b4ea5: Adds the documented `allow_child_auto_install`, `bot_scopes` and `user_scopes` arguments to [`admin.apps.approve`](https://docs.slack.dev/reference/methods/admin.apps.approve), `certified` to [`admin.apps.approved.list`](https://docs.slack.dev/reference/methods/admin.apps.approved.list) and [`admin.apps.restricted.list`](https://docs.slack.dev/reference/methods/admin.apps.restricted.list), `certified` and `enterprise_id` to [`admin.apps.requests.list`](https://docs.slack.dev/reference/methods/admin.apps.requests.list), `rich_link_preview_types` to [`admin.apps.config.lookup`](https://docs.slack.dev/reference/methods/admin.apps.config.lookup), and `rich_link_preview_type` to [`admin.apps.config.set`](https://docs.slack.dev/reference/methods/admin.apps.config.set) as typed keyword arguments. `bot_scopes`, `user_scopes` and `rich_link_preview_types` accept a comma-separated string or a list
- 16df163: Adds the [`admin.apps.permissions.add`](https://docs.slack.dev/reference/methods/admin.apps.permissions.add) method.
- b871f3c: Adds the [`admin.apps.permissions.list`](https://docs.slack.dev/reference/methods/admin.apps.permissions.list) method.
- 7c4244b: Adds the [`admin.apps.permissions.remove`](https://docs.slack.dev/reference/methods/admin.apps.permissions.remove) method.
- 9875ec8: Adds the [`admin.apps.permissions.set`](https://docs.slack.dev/reference/methods/admin.apps.permissions.set) method.
- 98f4aa2: Adds documented arguments to admin methods as typed keyword arguments: `connected_team_ids` and `total_count_only` to [`admin.conversations.search`](https://docs.slack.dev/reference/methods/admin.conversations.search), `name` to [`admin.conversations.convertToPrivate`](https://docs.slack.dev/reference/methods/admin.conversations.convertToPrivate), `include_non_distributed_functions` to [`admin.functions.list`](https://docs.slack.dev/reference/methods/admin.functions.list), `cursor`, `limit` and `team_id` to [`admin.inviteRequests.list`](https://docs.slack.dev/reference/methods/admin.inviteRequests.list), `custom_category_id` to [`admin.slackbot.skills.list`](https://docs.slack.dev/reference/methods/admin.slackbot.skills.list), `include_admins`, `include_owners` and `only_guests` to [`admin.users.list`](https://docs.slack.dev/reference/methods/admin.users.list), and `is_sales_elevate`, `publish_status`, `step_function_ids` and `trigger_type_id` to [`admin.workflows.search`](https://docs.slack.dev/reference/methods/admin.workflows.search)
- c10b66c: Adds the [`admin.audit.anomaly.allow.getItem`](https://docs.slack.dev/reference/methods/admin.audit.anomaly.allow.getItem) method.
- 281cb4c: Adds the [`admin.audit.anomaly.allow.updateItem`](https://docs.slack.dev/reference/methods/admin.audit.anomaly.allow.updateItem) method.
- 79bec21: Adds the [`admin.conversations.bulkSetExcludeFromSlackAi`](https://docs.slack.dev/reference/methods/admin.conversations.bulkSetExcludeFromSlackAi) method.
- 5629230: Adds the [`admin.conversations.kick`](https://docs.slack.dev/reference/methods/admin.conversations.kick) method.
- 3862d5b: Adds the [`admin.usergroups.addUsers`](https://docs.slack.dev/reference/methods/admin.usergroups.addUsers) method.
- 9f2b6a9: Adds the [`admin.usergroups.create`](https://docs.slack.dev/reference/methods/admin.usergroups.create) method.
- f4362e6: Adds the [`admin.usergroups.fetch`](https://docs.slack.dev/reference/methods/admin.usergroups.fetch) method.
- ed7d502: Adds the [`admin.usergroups.removeTeams`](https://docs.slack.dev/reference/methods/admin.usergroups.removeTeams) method.
- 5f869ab: Adds the [`admin.usergroups.removeUsers`](https://docs.slack.dev/reference/methods/admin.usergroups.removeUsers) method.
- b7d1755: Adds the [`admin.usergroups.update`](https://docs.slack.dev/reference/methods/admin.usergroups.update) method.
- 075dea2: Adds the [`admin.usergroups.uploadUsers`](https://docs.slack.dev/reference/methods/admin.usergroups.uploadUsers) method.
- 92b3ec2: Adds the [`admin.users.access.pause`](https://docs.slack.dev/reference/methods/admin.users.access.pause) method.
- 8998b75: Adds the [`admin.users.access.resume`](https://docs.slack.dev/reference/methods/admin.users.access.resume) method.
- 6f8e724: Adds the [`admin.users.deactivate`](https://docs.slack.dev/reference/methods/admin.users.deactivate) method.
- 3b6fa17: Adds the documented `user_id` argument to [`admin.users.session.invalidate`](https://docs.slack.dev/reference/methods/admin.users.session.invalidate) as a typed keyword argument and makes `team_id` optional, since the reference no longer lists `team_id`. Calls that pass `team_id` still send it, and now warn to use `user_id` instead.
- 928dfec: The [`assistant.threads.setStatus`](https://docs.slack.dev/reference/methods/assistant.threads.setStatus) and [`assistant.threads.setTitle`](https://docs.slack.dev/reference/methods/assistant.threads.setTitle) methods now warn that they're deprecated in favor of [`agents.sessions.setStatus`](https://docs.slack.dev/reference/methods/agents.sessions.setStatus) and [`agents.sessions.rename`](https://docs.slack.dev/reference/methods/agents.sessions.rename), and the `stars.*` warning now points to the `todos.*` methods.
- 7ea9694: Adds `subtext` to the [`card`](https://docs.slack.dev/reference/block-kit/blocks/card-block) block as `CardBlock(subtext=...)`.
- 2cef45f: Adds the documented `current_draft_last_updated_ts` and `unfurl_app_links` arguments to [`chat.postMessage`](https://docs.slack.dev/reference/methods/chat.postMessage), `metadata` to [`chat.postEphemeral`](https://docs.slack.dev/reference/methods/chat.postEphemeral), and `unfurled_attachments` to [`chat.update`](https://docs.slack.dev/reference/methods/chat.update) as typed keyword arguments
- 53be42a: Deprecates the `container_id` argument of [`chat.postMessage`](https://docs.slack.dev/reference/methods/chat.postMessage), which the reference doesn't list. Calls that pass `container_id` still send it, and now warn to remove it from the arguments.
- be3d4f2: Adds the documented `external_limited` argument to [`conversations.inviteShared`](https://docs.slack.dev/reference/methods/conversations.inviteShared), `prevent_creation` to [`conversations.open`](https://docs.slack.dev/reference/methods/conversations.open), and `title` to [`conversations.canvases.create`](https://docs.slack.dev/reference/methods/conversations.canvases.create) as typed keyword arguments
- 9f4b5ee: Adds the documented `blocks`, `icon_emoji`, `icon_url` and `username` arguments to [`files.completeUploadExternal`](https://docs.slack.dev/reference/methods/files.completeUploadExternal) as typed keyword arguments. `blocks` accepts a JSON string or a list of dicts or `Block` objects, so these arguments also work through `files_upload_v2`
- 88f9891: Adds the `show_search_input` argument to `StaticSelectElement`, for the [`static_select`](https://docs.slack.dev/reference/block-kit/block-elements/select-menu-element#static_select) element.
- aa54776: Adds the documented `assertion` argument to [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access) and `code_verifier` to [`openid.connect.token`](https://docs.slack.dev/reference/methods/openid.connect.token) as typed keyword arguments
- d4b7a21: Adds the documented `custom_category_id` argument to [`slackbot.skills.create`](https://docs.slack.dev/reference/methods/slackbot.skills.create) and [`slackbot.skills.update`](https://docs.slack.dev/reference/methods/slackbot.skills.update), `app_id` and `custom_category_id` to [`slackbot.skills.list`](https://docs.slack.dev/reference/methods/slackbot.skills.list), and `app_id` to [`slackbot.skills.library.add`](https://docs.slack.dev/reference/methods/slackbot.skills.library.add) and [`slackbot.skills.library.remove`](https://docs.slack.dev/reference/methods/slackbot.skills.library.remove) as typed keyword arguments
- 667d719: Adds the documented `format`, `include_archived`, `include_attachments` and `include_threads` arguments to [`slackLists.download.get`](https://docs.slack.dev/reference/methods/slackLists.download.get), `format`, `include_attachments` and `include_threads` to [`slackLists.download.start`](https://docs.slack.dev/reference/methods/slackLists.download.start), and `include_list` and `view_id` to [`slackLists.items.list`](https://docs.slack.dev/reference/methods/slackLists.items.list) as typed keyword arguments
- 817d7df: Adds the documented `additional_channels` and `enable_section` arguments to [`usergroups.create`](https://docs.slack.dev/reference/methods/usergroups.create) and [`usergroups.update`](https://docs.slack.dev/reference/methods/usergroups.update), and `additional_channels` and `is_shared` to [`usergroups.users.update`](https://docs.slack.dev/reference/methods/usergroups.users.update) as typed keyword arguments. `additional_channels` accepts a comma-separated string or a list of channel IDs
- 63339fe: Adds the documented `exclude_muted` argument to [`users.conversations`](https://docs.slack.dev/reference/methods/users.conversations) as a typed keyword argument

### Patch Changes

- 67b26b3: Matches the descriptions of 22 admin methods to the [reference](https://docs.slack.dev/reference/methods), fixing several that described another method, such as [`admin.apps.requests.cancel`](https://docs.slack.dev/reference/methods/admin.apps.requests.cancel), [`admin.conversations.getTeams`](https://docs.slack.dev/reference/methods/admin.conversations.getTeams), [`admin.teams.owners.list`](https://docs.slack.dev/reference/methods/admin.teams.owners.list), [`admin.teams.settings.setDiscoverability`](https://docs.slack.dev/reference/methods/admin.teams.settings.setDiscoverability), [`admin.teams.settings.setName`](https://docs.slack.dev/reference/methods/admin.teams.settings.setName), [`admin.usergroups.listChannels`](https://docs.slack.dev/reference/methods/admin.usergroups.listChannels) and [`admin.usergroups.removeChannels`](https://docs.slack.dev/reference/methods/admin.usergroups.removeChannels)
- e99b9c9: Matches the `channel_ids` description of the [`admin.analytics.channels.activity`](https://docs.slack.dev/reference/methods/admin.analytics.channels.activity) method to the reference: IDs that are not channels of the organization or workspace are left out of the results, and `invalid_arguments` returns only when none of the IDs is one.
- 62b3ccc: Accepts a comma-separated string for `channels` in [`files.completeUploadExternal`](https://docs.slack.dev/reference/methods/files.completeUploadExternal) and `files_upload_v2`, as the reference documents, instead of sending each of its characters as a channel.
- 8e22926: Matches the `LayoutItem` `block` description to the [`layout`](https://docs.slack.dev/reference/block-kit/blocks/layout-block) block reference, which states the 15 child block limit on its own instead of as a result of the allowed child block types.
- e24d59f: Notes in the `SlackIconObject` description that a [`task_card`](https://docs.slack.dev/reference/block-kit/blocks/task-card-block) block takes one in its `icon` field, matching the [Slack icon object](https://docs.slack.dev/reference/block-kit/composition-objects/slack-icon-object) reference.
- 17b62f1: Matches the `category` descriptions of [`admin.slackbot.skills.list`](https://docs.slack.dev/reference/methods/admin.slackbot.skills.list) and [`slackbot.skills.list`](https://docs.slack.dev/reference/methods/slackbot.skills.list), and the `skill_ids` descriptions of [`slackbot.skillSets.items.add`](https://docs.slack.dev/reference/methods/slackbot.skillSets.items.add) and [`slackbot.skillSets.items.remove`](https://docs.slack.dev/reference/methods/slackbot.skillSets.items.remove), to the reference

## 3.52.0

### Minor Changes

- fe14b89: Adds the [`admin.analytics.channels.activity`](https://docs.slack.dev/reference/methods/admin.analytics.channels.activity) method.
- 9fc4c8b: Adds the [`admin.analytics.channels.metadata`](https://docs.slack.dev/reference/methods/admin.analytics.channels.metadata) method.
- 01198e0: Adds the [`admin.analytics.slackbot.skills`](https://docs.slack.dev/reference/methods/admin.analytics.slackbot.skills) method.
- 3a6aad3: Adds the [`admin.analytics.slackbot.tools`](https://docs.slack.dev/reference/methods/admin.analytics.slackbot.tools) method.
- a333d4f: Adds the [`apps.collaborators.add`](https://docs.slack.dev/reference/methods/apps.collaborators.add) method.
- d01e4a2: Adds the [`apps.collaborators.list`](https://docs.slack.dev/reference/methods/apps.collaborators.list) method.
- b5a6e1a: Adds the [`apps.collaborators.remove`](https://docs.slack.dev/reference/methods/apps.collaborators.remove) method.
- 66b1ff7: Adds the [`apps.connectManager`](https://docs.slack.dev/reference/methods/apps.connectManager) method.
- 6ab998e: Adds the [`apps.disconnectManager`](https://docs.slack.dev/reference/methods/apps.disconnectManager) method.
- e056da5: Adds the [`apps.managedInstall`](https://docs.slack.dev/reference/methods/apps.managedInstall) method.
- 809080c: Adds the [`apps.managed.teamAccess.revoke`](https://docs.slack.dev/reference/methods/apps.managed.teamAccess.revoke) method.
- b8cbd49: Adds the [`functions.distributions.permissions.add`](https://docs.slack.dev/reference/methods/functions.distributions.permissions.add) method.
- b746914: Adds the [`functions.distributions.permissions.list`](https://docs.slack.dev/reference/methods/functions.distributions.permissions.list) method.
- 0a7e78e: Adds the [`functions.distributions.permissions.remove`](https://docs.slack.dev/reference/methods/functions.distributions.permissions.remove) method.
- 071fedc: Adds the [`functions.distributions.permissions.set`](https://docs.slack.dev/reference/methods/functions.distributions.permissions.set) method.
- 870f8eb: Adds the [`functions.workflows.steps.list`](https://docs.slack.dev/reference/methods/functions.workflows.steps.list) method.
- 9bfd59c: Adds the [`functions.workflows.steps.responses.export`](https://docs.slack.dev/reference/methods/functions.workflows.steps.responses.export) method.
- 52b62b7: Adds the [`citation`](https://docs.slack.dev/reference/block-kit/block-elements/citation-element) rich text element as `RichTextElementParts.Citation`, with its `details` objects as `RichTextElementParts.CitationExternalDetails`, `CitationFileDetails`, `CitationMemoryDetails`, `CitationMessageDetails` and `CitationWebDetails`.
- eb5b409: Adds the [`file`](https://docs.slack.dev/reference/block-kit/block-elements/file-element) rich text element as `RichTextElementParts.File`.
- 66fdd28: Adds the [`list_record`](https://docs.slack.dev/reference/block-kit/block-elements/list-record-element) rich text element as `RichTextElementParts.ListRecord`.
- c7e8afe: Adds the `highlight`, `client_highlight` and `unlink` style keys to `RichTextElementParts.TextStyle`, for rich text elements such as the [`text`](https://docs.slack.dev/reference/block-kit/block-elements/text-element) element.
- ab87549: Adds the [`salesforce_data_field`](https://docs.slack.dev/reference/block-kit/block-elements/salesforce-data-field-element) rich text element as `RichTextElementParts.SalesforceDataField`.
- 034c953: Adds the [`tag`](https://docs.slack.dev/reference/block-kit/block-elements/tag-element) rich text element as `RichTextElementParts.Tag`.
- b230ada: Adds the [`workflows.triggers.permissions.add`](https://docs.slack.dev/reference/methods/workflows.triggers.permissions.add) method.
- 4b2ede8: Adds the [`workflows.triggers.permissions.list`](https://docs.slack.dev/reference/methods/workflows.triggers.permissions.list) method.
- 54e4d3f: Adds the [`workflows.triggers.permissions.remove`](https://docs.slack.dev/reference/methods/workflows.triggers.permissions.remove) method.
- 394ff2e: Adds the [`workflows.triggers.permissions.set`](https://docs.slack.dev/reference/methods/workflows.triggers.permissions.set) method.

### Patch Changes

- c330cc6: Keeps a reference to each running async Socket Mode message listener task, so a pending listener can no longer be garbage-collected mid-execution.
- 586b188: Starts each websocket-client Socket Mode session on its own thread, so a reconnect no longer waits up to 10 seconds for the replaced session to stop. A replaced session's `on_close` listeners now run on that session's own daemon thread, so they can run after the new session opens or after `close()` returns, or not at all if the interpreter exits first.
- f0b0b6e: Redacts `client_secret`, `code`, `code_verifier`, `assertion` and token fields like `refresh_token` from the debug request logs of `WebClient`, `AsyncWebClient` and `LegacyWebClient`, including in nested dictionaries, so the request line for calls like [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access) no longer shows credentials when `DEBUG` logging is on.
- 05adb83: Redacts secrets from the debug response logs of `WebClient`, `AsyncWebClient` and `LegacyWebClient`: token fields like `access_token` and `refresh_token`, `client_secret`, `signing_secret`, the `incoming_webhook.url` returned by [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access), the `webhook_url` of a trigger returned by [`workflows.triggers.create`](https://docs.slack.dev/reference/methods/workflows.triggers.create), and the URL returned by [`apps.connections.open`](https://docs.slack.dev/reference/methods/apps.connections.open), [`rtm.connect`](https://docs.slack.dev/reference/methods/rtm.connect) and [`rtm.start`](https://docs.slack.dev/reference/methods/rtm.start). Fields like `token_type` and boolean flags like `token_rotation_enabled` stay visible, and the request logs now redact token fields inside lists too.
- bec7958: Redacts the `Authorization` header in the debug request logs of `WebhookClient` and `AsyncWebhookClient`, like `WebClient` does.
- 389a833: Redacts the path of the webhook URL in the `WebhookClient` and `AsyncWebhookClient` logs, including the retry lines logged at the `INFO` level, the request errors logged at the `ERROR` level and the `Location` header of a redirect response, since the path of an incoming webhook or `response_url` is a secret.

## 3.51.0

### Minor Changes

- d31a5aa: Adds the [`apps.auth.external.delete`](https://docs.slack.dev/reference/methods/apps.auth.external.delete) method.
- ac8d710: Adds the [`apps.auth.external.get`](https://docs.slack.dev/reference/methods/apps.auth.external.get) method.
- 965bb22: Adds the [`attachment_mention`](https://docs.slack.dev/reference/block-kit/block-elements/attachment-mention-element) rich text element as `RichTextElementParts.AttachmentMention`.
- 51c18f6: Adds the [`canvas`](https://docs.slack.dev/reference/block-kit/block-elements/canvas-element) rich text element as `RichTextElementParts.Canvas`.
- 14619ce: Adds the [`canvas_message_unfurl`](https://docs.slack.dev/reference/block-kit/block-elements/canvas-message-unfurl-element) rich text element as `RichTextElementParts.CanvasMessageUnfurl`.
- 782274e: Adds the [`canvas_user_mention`](https://docs.slack.dev/reference/block-kit/block-elements/canvas-user-mention-element) rich text element as `RichTextElementParts.CanvasUserMention`.
- e04c1f7: Adds the [`data_visualization`](https://docs.slack.dev/reference/block-kit/blocks/data-visualization-block) block as `DataVisualizationBlock`.
- 84b9e98: Adds the [`layout`](https://docs.slack.dev/reference/block-kit/blocks/layout-block) block as `LayoutBlock`, with `LayoutRow` and `LayoutItem`.
- 64609f7: Adds the [`message_mention`](https://docs.slack.dev/reference/block-kit/block-elements/message-mention-element) rich text element as `RichTextElementParts.MessageMention`.
- 4d94d59: Adds the `language` field to `RichTextPreformattedElement`, the [`rich_text_preformatted`](https://docs.slack.dev/reference/block-kit/block-elements/rich-text-preformatted-element) element, for syntax highlighting.
- 7ea87fa: Adds the [Slack icon object](https://docs.slack.dev/reference/block-kit/composition-objects/slack-icon-object) as `SlackIconObject`, with the `slack_icon` field on `CardBlock` and the `icon` field on `TaskCardBlock` that take it.
- c7f2417: Adds the `hide_title` and `icon` fields to `TaskUpdateChunk`, the [`task_update`](https://docs.slack.dev/reference/methods/chat.appendStream#task_update-chunks) streaming chunk, with `icon` as a `SlackIconObject`.
- 7928acd: Adds the [`work_object_mention`](https://docs.slack.dev/reference/block-kit/block-elements/work-object-mention-element) rich text element as `RichTextElementParts.WorkObjectMention`.
- 4bb4985: Adds the [`workflow_mention`](https://docs.slack.dev/reference/block-kit/block-elements/workflow-mention-element) rich text element as `RichTextElementParts.WorkflowMention`.
- 10e136a: Adds the [`oauth.v2.beginShortTokenRotation`](https://docs.slack.dev/reference/methods/oauth.v2.beginShortTokenRotation) method.
- 46f7a2b: Adds the [`oauth.v2.completeShortTokenRotation`](https://docs.slack.dev/reference/methods/oauth.v2.completeShortTokenRotation) method.
- 484f3c7: Adds the [`slackbot.feedback.list`](https://docs.slack.dev/reference/methods/slackbot.feedback.list) method.
- 61254cd: Adds the [`slackbot.traces.list`](https://docs.slack.dev/reference/methods/slackbot.traces.list) method.

### Patch Changes

- 1e21a21: Matches the `AuthProviderBlock` field descriptions to the [`auth_provider`](https://docs.slack.dev/reference/block-kit/blocks/auth-provider-block) block reference, where the **Connect** and **Disconnect** buttons use the fixed `auth_provider_connect` and `auth_provider_disconnect` action IDs and send the provider as their `value`.
- 12af0fa: Validates the row and column limits of the [`data_table`](https://docs.slack.dev/reference/block-kit/blocks/data-table-block) and [`table`](https://docs.slack.dev/reference/block-kit/blocks/table-block) blocks, so `DataTableBlock` and `TableBlock` raise `SlackObjectFormationError` for tables the API rejects.
- a73e447: Omit the default client token from [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access), [`oauth.v2.user.access`](https://docs.slack.dev/reference/methods/oauth.v2.user.access), [`oauth.access`](https://docs.slack.dev/reference/methods/oauth.access), and [`openid.connect.token`](https://docs.slack.dev/reference/methods/openid.connect.token) requests to prevent stale tokens from breaking PKCE exchanges or conflicting with Basic authentication.
- 04ec9d7: Sends the [`oauth.v2.exchange`](https://docs.slack.dev/reference/methods/oauth.v2.exchange) credentials in the request body for every client, so the async clients no longer put `client_secret` in the query string.
- 8da71e4: Sends the [`oauth.v2.beginShortTokenRotation`](https://docs.slack.dev/reference/methods/oauth.v2.beginShortTokenRotation) and [`oauth.v2.completeShortTokenRotation`](https://docs.slack.dev/reference/methods/oauth.v2.completeShortTokenRotation) credentials in the request body for every client, so the async clients no longer put `client_secret` and `new_token` in the query string.

## 3.50.0

### Minor Changes

- 10f191f: [`agents.conversations.setView`](https://docs.slack.dev/reference/methods/agents.conversations.setView) adds `file_id` to show an uploaded HTML file and `list_id` to pin a Slack List.
- 2123f2b: [`bookmarks.list`](https://docs.slack.dev/reference/methods/bookmarks.list) adds the `include_folders` option to list bookmark folders.
- 9758eb8: [`rtm.start`](https://docs.slack.dev/reference/methods/rtm.start) now warns that it is deprecated and points to [`rtm.connect`](https://docs.slack.dev/reference/methods/rtm.connect), and `SLACKCLIENT_SKIP_DEPRECATION` turns the warning off.
- 47189f8: [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access) adds `code_verifier` and makes `client_secret` optional, so a public client that uses PKCE can exchange its code.
- 8040be4: Adds the [`todos.create`](https://docs.slack.dev/reference/methods/todos.create) method.
- c8c3d28: Adds the [`todos.list`](https://docs.slack.dev/reference/methods/todos.list) method.
- 330019f: Adds the [`todos.update`](https://docs.slack.dev/reference/methods/todos.update) method.

### Patch Changes

- 90b240c: The chat methods no longer raise an `AttributeError` when an attachment has a `None` `fallback` and no `text` is given.
- 6718d03: The `parse()` methods of `slack_sdk.models` classes now type their param as `Optional`, so type checkers accept the `None` they already handle.
- ce79212: `slack_sdk.rtm_v2.RTMClient.close()` now stops the client's background threads and no longer raises when the client never connected.
- 2b08c8c: `AmazonS3InstallationStore.delete_installation` now deletes only the given user's installation, and no longer also deletes those of users whose IDs start with the same characters.
- 39d29b7: `SignatureVerifier.is_valid` now returns `False` for a malformed timestamp, signature or body instead of raising.
- 55862ee: The built-in `SocketModeClient` no longer leaves a live session behind when `close()` runs during a reconnect.
- a70273f: Installing `slack_sdk[optional]` now includes `greenlet`, so the SQLAlchemy installation and state stores import on SQLAlchemy 2.1.
- 084db16: `SQLite3InstallationStore.find_installation` now returns the latest bot token saved with `save_bot`.
