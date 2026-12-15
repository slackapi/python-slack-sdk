---
"python-slack-sdk": patch
---

Starts each websocket-client Socket Mode session on its own thread, so a reconnect no longer waits up to 10 seconds for the replaced session to stop. A replaced session's `on_close` listeners now run on that session's own daemon thread, so they can run after the new session opens or after `close()` returns, or not at all if the interpreter exits first.
