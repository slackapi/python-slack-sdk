---
"python-slack-sdk": minor
---

Deprecates the `container_id` argument of [`chat.postMessage`](https://docs.slack.dev/reference/methods/chat.postMessage), which the reference doesn't list. Calls that pass `container_id` still send it, and now warn to remove it from the arguments.
