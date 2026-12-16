---
"python-slack-sdk": patch
---

Matches the `channel_ids` description of the [`admin.analytics.channels.activity`](https://docs.slack.dev/reference/methods/admin.analytics.channels.activity) method to the reference: IDs that are not channels of the organization or workspace are left out of the results, and `invalid_arguments` returns only when none of the IDs is one.
