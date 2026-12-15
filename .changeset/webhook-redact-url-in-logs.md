---
"python-slack-sdk": patch
---

Redacts the path of the webhook URL in the `WebhookClient` and `AsyncWebhookClient` logs, including the retry lines logged at the `INFO` level, the request errors logged at the `ERROR` level and the `Location` header of a redirect response, since the path of an incoming webhook or `response_url` is a secret.
