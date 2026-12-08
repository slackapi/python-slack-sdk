---
"python-slack-sdk": patch
---

`slack_sdk.rtm_v2.RTMClient.close()` now stops the client's background threads and no longer raises when the client never connected.
