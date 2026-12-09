---
"python-slack-sdk": patch
---

The built-in `SocketModeClient` no longer leaves a live session behind when `close()` runs during a reconnect.
