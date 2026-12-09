# python-slack-sdk

## 3.50.0

### Minor Changes

- 84ab37d: [`agents.conversations.setView`](https://docs.slack.dev/reference/methods/agents.conversations.setView) adds `file_id` to show an uploaded HTML file and `list_id` to pin a Slack List.
- 84ab37d: [`bookmarks.list`](https://docs.slack.dev/reference/methods/bookmarks.list) adds the `include_folders` option to list bookmark folders.
- 84ab37d: [`rtm.start`](https://docs.slack.dev/reference/methods/rtm.start) now warns that it is deprecated and points to [`rtm.connect`](https://docs.slack.dev/reference/methods/rtm.connect), and `SLACKCLIENT_SKIP_DEPRECATION` turns the warning off.
- 84ab37d: [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access) adds `code_verifier` and makes `client_secret` optional, so a public client that uses PKCE can exchange its code.
- 84ab37d: Adds the [`todos.create`](https://docs.slack.dev/reference/methods/todos.create) method.
- 84ab37d: Adds the [`todos.list`](https://docs.slack.dev/reference/methods/todos.list) method.
- 84ab37d: Adds the [`todos.update`](https://docs.slack.dev/reference/methods/todos.update) method.

### Patch Changes

- 84ab37d: The chat methods no longer raise an `AttributeError` when an attachment has a `None` `fallback` and no `text` is given.
- 84ab37d: The `parse()` methods of `slack_sdk.models` classes now type their param as `Optional`, so type checkers accept the `None` they already handle.
- 84ab37d: `slack_sdk.rtm_v2.RTMClient.close()` now stops the client's background threads and no longer raises when the client never connected.
- 84ab37d: `AmazonS3InstallationStore.delete_installation` now deletes only the given user's installation, and no longer also deletes those of users whose IDs start with the same characters.
- 84ab37d: `SignatureVerifier.is_valid` now returns `False` for a malformed timestamp, signature or body instead of raising.
- 84ab37d: The built-in `SocketModeClient` no longer leaves a live session behind when `close()` runs during a reconnect.
- 84ab37d: Installing `slack_sdk[optional]` now includes `greenlet`, so the SQLAlchemy installation and state stores import on SQLAlchemy 2.1.
- 84ab37d: `SQLite3InstallationStore.find_installation` now returns the latest bot token saved with `save_bot`.
