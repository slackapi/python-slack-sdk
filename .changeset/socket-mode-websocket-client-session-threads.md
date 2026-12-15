---
"python-slack-sdk": patch
---

Starts each websocket-client Socket Mode session on its own thread, so a reconnect no longer waits up to 10 seconds for the replaced session to stop.
