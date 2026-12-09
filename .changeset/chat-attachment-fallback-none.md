---
"python-slack-sdk": patch
---

The chat methods no longer raise an `AttributeError` when an attachment has a `None` `fallback` and no `text` is given.
