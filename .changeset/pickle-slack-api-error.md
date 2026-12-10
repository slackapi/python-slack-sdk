---
"python-slack-sdk": patch
---

`SlackApiError` can now be pickled, so it survives `multiprocessing` and Celery's pickle serializer. The unpickled error's response keeps its data, headers, and status code, but drops the client and request arguments, so no token travels with it.
