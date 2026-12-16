---
"python-slack-sdk": minor
---

Adds the documented `blocks`, `icon_emoji`, `icon_url` and `username` arguments to [`files.completeUploadExternal`](https://docs.slack.dev/reference/methods/files.completeUploadExternal) as typed keyword arguments. `blocks` accepts a JSON string or a list of dicts or `Block` objects, so these arguments also work through `files_upload_v2`
