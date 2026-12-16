---
"python-slack-sdk": patch
---

Fixes pagination of requests sent with a JSON body, such as `slackLists_items_list`. Iterating over the response now requests the next page instead of repeating the first one.
