---
"python-slack-sdk": patch
---

The built-in Socket Mode client now starts a fresh reader thread on reconnect so a previous TLS error cannot cause repeated `BrokenPipeError` failures on healthy connections.
