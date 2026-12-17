---
"python-slack-sdk": minor
---

Adds the documented `user_id` argument to [`admin.users.session.invalidate`](https://docs.slack.dev/reference/methods/admin.users.session.invalidate) as a typed keyword argument and makes `team_id` optional, since the reference no longer lists `team_id`. Calls that pass `team_id` still send it, and now warn to use `user_id` instead.
