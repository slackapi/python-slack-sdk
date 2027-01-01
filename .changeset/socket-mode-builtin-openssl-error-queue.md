---
"python-slack-sdk": patch
---

Clears the OpenSSL error queue on the receive thread at the start of each builtin Socket Mode and RTM v2 session, so a stale error left by a dropped connection on Python 3.10-3.13, 3.14.0-3.14.10, and 3.15.0-3.15.2 no longer breaks every reconnect with a `BrokenPipeError`.
