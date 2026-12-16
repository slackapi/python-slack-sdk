---
"python-slack-sdk": minor
---

Adds the documented `allow_child_auto_install`, `bot_scopes` and `user_scopes` arguments to [`admin.apps.approve`](https://docs.slack.dev/reference/methods/admin.apps.approve), `certified` to [`admin.apps.approved.list`](https://docs.slack.dev/reference/methods/admin.apps.approved.list) and [`admin.apps.restricted.list`](https://docs.slack.dev/reference/methods/admin.apps.restricted.list), `certified` and `enterprise_id` to [`admin.apps.requests.list`](https://docs.slack.dev/reference/methods/admin.apps.requests.list), `rich_link_preview_types` to [`admin.apps.config.lookup`](https://docs.slack.dev/reference/methods/admin.apps.config.lookup), and `rich_link_preview_type` to [`admin.apps.config.set`](https://docs.slack.dev/reference/methods/admin.apps.config.set) as typed keyword arguments. `bot_scopes`, `user_scopes` and `rich_link_preview_types` accept a comma-separated string or a list
