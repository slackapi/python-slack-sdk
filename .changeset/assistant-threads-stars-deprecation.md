---
"python-slack-sdk": minor
---

The [`assistant.threads.setStatus`](https://docs.slack.dev/reference/methods/assistant.threads.setStatus) and [`assistant.threads.setTitle`](https://docs.slack.dev/reference/methods/assistant.threads.setTitle) methods now warn that they're deprecated in favor of [`agents.sessions.setStatus`](https://docs.slack.dev/reference/methods/agents.sessions.setStatus) and [`agents.sessions.rename`](https://docs.slack.dev/reference/methods/agents.sessions.rename), and the `stars.*` warning now points to the `todos.*` methods.
