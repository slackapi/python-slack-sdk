---
"python-slack-sdk": patch
---

Omit the default client token from [`oauth.v2.access`](https://docs.slack.dev/reference/methods/oauth.v2.access), [`oauth.v2.user.access`](https://docs.slack.dev/reference/methods/oauth.v2.user.access), [`oauth.access`](https://docs.slack.dev/reference/methods/oauth.access), and [`openid.connect.token`](https://docs.slack.dev/reference/methods/openid.connect.token) requests to prevent stale tokens from breaking PKCE exchanges or conflicting with Basic authentication.
