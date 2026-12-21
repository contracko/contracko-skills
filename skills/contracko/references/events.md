# Events

A client that supports MCP Events can subscribe to Contracko events instead of polling status tools. Events change how you wait, not what you tell the user.

## Claude Code

Use Claude Code CLI v2.1.345 or later. Register Contracko as an HTTP MCP server with `claude mcp add --transport http` or `.mcp.json`. The `claude.ai` connector does not support Events in the CLI.
Set `CLAUDE_CODE_EXPERIMENTAL_MCP_EVENTS=1`, turn off Code Mode, and keep feature-flag fetching enabled.

## One waiting mechanism per job

Pick exactly one path for a job; never combine two:

- **Task:** When the client supports Tasks and an import, re-read, type generation, or type re-read returns a Task, let the client deliver the Task result. Do not also poll.
- **Subscribe:** When the client supports Events, subscribe to the relevant completion or alert events (`contract.import.completed`, `contract.import.failed`, `contract.extraction.completed`, `contract.extraction.failed`, `contract.event.upcoming`, `contract.notification.sent`, `contract.notice_deadline.approaching`). Events carry IDs and status only. After one arrives, read job details with `clm_get_job` or contract details with `clm_get_contract`.
- **Poll:** When neither Tasks nor a relevant event is available, use the read-only `clm_get_job` with the matching kind and IDs below. While processing continues, report elapsed time and batch progress (`N of M`), and honour `pollAfterMs` before checking again.

| `kind` | Arguments |
| --- | --- |
| `import` | Pass `processing.jobId` as `jobId`, or pass `uploadSessionId` for a browser upload. Use an immediate snapshot by default. After confirming receipt, you can pass `wait: true` to wait up to 25 seconds. |
| `type_generation` | Pass the returned `id` as `jobId`. |
| `reprocess` | Pass `run.runId` as `jobId` and include `contractId`. |
| `type_reread` | Pass `batch.batchId` as `jobId` and include `contractTypeId`. |

## Notice-deadline triggers

Use `contract.notice_deadline.approaching` to start work ahead of a notice deadline (`daysAhead` 0 to 365; optional `folderId` to scope to one folder). It fires once per contract and deadline independently of workspace email notifications. Read the contract with `clm_get_contract` before acting.

## Subscriptions

Webhook subscriptions last up to seven days (refresh before lapse); polling and streaming stay active for the session. Delivery includes only contracts the connection can read.
