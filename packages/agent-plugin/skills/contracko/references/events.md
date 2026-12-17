# Events

A client that supports MCP Events can subscribe to Contracko events instead of polling status tools. Events change how you wait, not what you tell the user.

## Claude Code

Use Claude Code CLI v2.1.345 or later. Register Contracko as an HTTP MCP server with `claude mcp add --transport http` or `.mcp.json`. The `claude.ai` connector does not support Events in the CLI.
Set `CLAUDE_CODE_EXPERIMENTAL_MCP_EVENTS=1`, turn off Code Mode, and keep feature-flag fetching enabled.

## One waiting mechanism per job

Pick exactly one path for a job; never combine two:

- **Task:** When the client supports Tasks and an import, re-read, type generation, or type re-read returns a Task, let the client deliver the Task result. Do not also poll.
- **Subscribe:** When the client supports Events, subscribe to the relevant completion or alert events (`contract.import.completed`, `contract.import.failed`, `contract.extraction.completed`, `contract.extraction.failed`, `contract.event.upcoming`, `contract.notification.sent`, `contract.notice_deadline.approaching`). Events carry IDs and status only; after one arrives, read details with `clm_get_import_status` or `clm_get_contract`.
- **Poll:** Only when neither Tasks nor Events is available, poll the matching status tool: `clm_get_import_status` for imports and upload sessions (snapshot by default; `wait: true` blocks at most 25 seconds, only after confirming receipt), `clm_get_type_generation` for type generation, or `clm_get_contract_reprocess_run` / `clm_get_contract_type_reread` for re-reads (noting their write annotations and approval rules). While still reading, report elapsed time (and `N of M` for batches) and honour `pollAfterMs` before checking again.

## Notice-deadline triggers

Use `contract.notice_deadline.approaching` to start work ahead of a notice deadline (`daysAhead` 0 to 365; optional `folderId` to scope to one folder). It fires once per contract and deadline independently of workspace email notifications. Read the contract with `clm_get_contract` before acting.

## Subscriptions

Webhook subscriptions last up to seven days (refresh before lapse); polling and streaming stay active for the session. Delivery includes only contracts the connection can read.
