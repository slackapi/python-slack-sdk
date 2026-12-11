---
"python-slack-sdk": patch
---

Sends the [`oauth.v2.exchange`](https://docs.slack.dev/reference/methods/oauth.v2.exchange) credentials in the request body for every client, so the async clients no longer put `client_secret` in the query string.
