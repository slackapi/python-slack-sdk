---
"python-slack-sdk": patch
---

Sends the `oauth.v2.beginShortTokenRotation` and `oauth.v2.completeShortTokenRotation` credentials in the request body for every client, so the async clients no longer put `client_secret` and `new_token` in the query string.
