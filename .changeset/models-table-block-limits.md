---
"python-slack-sdk": patch
---

Validates the row and column limits of the [`data_table`](https://docs.slack.dev/reference/block-kit/blocks/data-table-block) and [`table`](https://docs.slack.dev/reference/block-kit/blocks/table-block) blocks, so `DataTableBlock` and `TableBlock` raise `SlackObjectFormationError` for tables the API rejects.
