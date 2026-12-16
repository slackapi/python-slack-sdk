---
"python-slack-sdk": minor
---

Adds the documented `additional_channels` and `enable_section` arguments to [`usergroups.create`](https://docs.slack.dev/reference/methods/usergroups.create) and [`usergroups.update`](https://docs.slack.dev/reference/methods/usergroups.update), and `additional_channels` and `is_shared` to [`usergroups.users.update`](https://docs.slack.dev/reference/methods/usergroups.users.update) as typed keyword arguments. `additional_channels` accepts a comma-separated string or a list of channel IDs
