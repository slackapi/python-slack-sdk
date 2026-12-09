---
"python-slack-sdk": patch
---

The `parse()` methods of `slack_sdk.models` classes now type their param as `Optional`, so type checkers accept the `None` they already handle.
