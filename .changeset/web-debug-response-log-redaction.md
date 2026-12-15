---
"python-slack-sdk": patch
---

Redacts secrets from the debug response logs of `WebClient`, `AsyncWebClient` and `LegacyWebClient`: token fields like `access_token` and `refresh_token`, `client_secret`, `signing_secret`, the `incoming_webhook.url` returned by [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access), the `webhook_url` of a trigger returned by [`workflows.triggers.create`](https://docs.slack.dev/reference/methods/workflows.triggers.create), and the URL returned by [`apps.connections.open`](https://docs.slack.dev/reference/methods/apps.connections.open), [`rtm.connect`](https://docs.slack.dev/reference/methods/rtm.connect) and [`rtm.start`](https://docs.slack.dev/reference/methods/rtm.start). Fields like `token_type` and boolean flags like `token_rotation_enabled` stay visible, and the request logs now redact token fields inside lists too.
