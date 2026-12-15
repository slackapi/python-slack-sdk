---
"python-slack-sdk": patch
---

Redacts the `Authorization` header in the debug request logs of `WebhookClient` and `AsyncWebhookClient`, like `WebClient` does.
