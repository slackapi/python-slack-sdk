---
"python-slack-sdk": patch
---

`SQLite3InstallationStore.find_installation()` now returns `bot_scopes` as a list when it is called with a `user_id`, like the other installation stores. It used to return the comma-separated string from the database, and copying that installation for token rotation split the scopes into single characters.
