---
"python-slack-sdk": minor
---

Adds `SCIMClientPaginator` / `AsyncSCIMClientPaginator` and `AuditLogsClientPaginator` / `AsyncAuditLogsClientPaginator`, wrappers that iterate over every page of SCIM search and Audit Logs results instead of requiring callers to advance `start_index` or `cursor` by hand.
