---
"python-slack-sdk": patch
---

Redacts `client_secret`, `code`, `code_verifier`, `assertion` and token fields like `refresh_token` from the debug request logs of `WebClient`, `AsyncWebClient` and `LegacyWebClient`, including in nested dictionaries, so the request line for calls like [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access) no longer shows credentials when `DEBUG` logging is on.
