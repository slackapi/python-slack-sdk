---
"python-slack-sdk": patch
---

Redacts secrets from the debug response logs of `WebClient`, `AsyncWebClient` and `LegacyWebClient`: token fields like `access_token` and `refresh_token`, `client_secret`, `signing_secret`, the `incoming_webhook.url` returned by [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access), and the URL returned by [`apps.connections.open`](https://docs.slack.dev/reference/methods/apps.connections.open). Fields like `token_type` stay visible.
