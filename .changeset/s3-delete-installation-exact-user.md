---
"python-slack-sdk": patch
---

`AmazonS3InstallationStore.delete_installation` now deletes only the given user's installation, and no longer also deletes those of users whose IDs start with the same characters.
