# python-slack-sdk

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
