---
"python-slack-sdk": patch
---

Installing `slack_sdk[optional]` now includes `greenlet`, so the SQLAlchemy installation and state stores import on SQLAlchemy 2.1.
