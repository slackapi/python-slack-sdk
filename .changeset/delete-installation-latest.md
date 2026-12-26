---
"python-slack-sdk": patch
---

Fix `FileInstallationStore` and `AmazonS3InstallationStore` still returning a user's installation for the workspace after it was deleted with `delete_installation`.
