---
"python-slack-sdk": patch
---

Keeps a reference to each running async Socket Mode message listener task, so a pending listener can no longer be garbage-collected mid-execution.
