# Importing contracts

Default to managed import whenever a document exists so Contracko's extraction pipeline fills the terms. Prefer Contracko's extracted values over manual supplementation with `clm_update_contract`. Creating a contract without a document is app-only.

## Find and group files

Contracko MCP does not browse disks or cloud drives; use your local or cloud-drive tools first, or ask the user to attach files or paste a signed download link. Skip noise and duplicates. Group related versions, an MSA with its SOWs, and signed with unsigned copies before filing them as separate contracts. Confirm the grouping with the user.

Before a bulk import, state the workspace, file count, and list of files, then wait.

## Transfer path by client

Decide how bytes reach Contracko before calling any upload tool:

| Client or environment | Path | Notes |
|---|---|---|
| Claude chat (web, desktop, Cowork, mobile) | Use `clm_create_upload_url` for a sandbox PUT when egress to the upload host is allowed. Otherwise use a signed-in upload link from `clm_create_upload_session`. | Ask permission before reading or uploading sandbox files. On blocked or unknown egress, name the setting once (Individual: **Settings → Capabilities → Create and edit files → Use the internet while making files**; Team/Enterprise: add upload host or `*.contracko.com` to code execution allowed domains). Stop on egress 403. |
| Native file upload with attachments | `clm_upload_contract_files` | Use when the client supports native uploads and supplies a SHA-256 digest for each file. Let the client handle file transfer. If unavailable, use another supported path. |
| ChatGPT attachments with short-lived URLs | `clm_import_files` | If the connector cannot pass attachments, use `clm_create_upload_session`. |
| Shell with network (Claude Code, Codex CLI, Cursor CLI) | Prepared PUT via `clm_create_upload_url`, then `clm_import_contracts` | Restrict egress to the upload host (Codex CLI: `sandbox_workspace_write.network_access = true`). Cursor web attachments cap at 4 MB; use upload link above that. |
| Reachable signed HTTPS URL | `clm_import_contracts` (`kind: "remote"`) | Never publish a contract to a public URL; use a signed link from the user's store. |
| No network, tiny file | `clm_import_contracts` (`kind: "inline"`) | Base64 adds ~1.4x context tokens (practical limit tens of KB). |
| Bytes cannot be sent | `clm_create_upload_session` | Give the user `uploadPageUrl` to upload signed in within an hour. |

When the client can upload attachments natively, use that path for up to 10 PDF, DOCX, TXT, or RTF files of up to 50 MiB each. Otherwise prefer the prepared upload URL with sandbox PUT or the signed-in upload link wherever supported. Use `clm_show_upload_widget` only when neither of those paths can be used and the client supports `io.modelcontextprotocol/ui`.

Outside Claude chat, follow `ifUploadUrlUnreachable` if PUT is blocked.

## Prepared PUT rules

1. Measure `fileSize` and `mimeType` without reading file bytes (`stat` and `file --mime-type -b`, passing the absolute path as one literal quoted argument).
2. Call `clm_create_upload_url` with `fileName`, `mimeType`, and `fileSize`.
3. Verify the returned `uploadUrl` against the configured MCP server URL before uploading:
   - Require HTTPS and the exact same origin (hostname and port).
   - Require the pathname to start with `/mcp/files/v1.`.
   - Reject URLs containing a username or password.
   - If verification fails, use the signed-in browser upload flow instead.
4. Send one HTTPS PUT with the raw file bytes and declared `Content-Type` as the only application header. Pass the path and unchanged URL as separate literal arguments. Do not send MCP credentials, authorization headers, or cookies; do not follow redirects or use proxy overrides; avoid chaining, subshells, variables, or URL files.
5. Never upload contract bytes to third-party hosts or file-sharing services.
6. A successful PUT does not mean the contract is filed: submit `uploadReference` to `clm_import_contracts`.

## Choose a child contract or a related document

- **Child contract** — a separate agreement that needs its own record, terms, value, events, reminders, or lifecycle. Examples include a statement of work, order form, or data processing agreement under a master agreement.
- **Related document** — a supporting file for the same agreement without its own tracked lifecycle. Examples include a schedule, appendix, exhibit, certificate, or minor amendment. Use `clm_add_contract_documents` with `intent: "related"` or use Related documents on the contract's Documents tab. API clients can use `POST /contracts/{id}/documents` with the same intent.

## Link a child and choose whether it follows

1. Resolve the parent to a visible contract and confirm the choice with the user. Use its UUID as `parentContractId` in `clm_import_contracts` for a new child or in `clm_update_contract` for an existing child. The corresponding API operations are `POST /contracts/imports` and `PATCH /contracts/{id}`.
2. Creating in a folder gives the child the folder's access. Without a folder, a linked child inherits access from its parent. When Parent Contracts is on, changing or clearing an existing link requires manage access on the child. Linking requires view access to the target parent when Parent Contracts is on and edit access when it is off. If an update asks for `acceptWiderAccess`, explain that access may widen and retry with both `parentContractId` and `acceptWiderAccess: true` only after the user explicitly agrees.
3. Set `useParentDatesAndParties: true` only when the user wants to follow the parent's dates and parties, Parent Contracts is on, and an effective parent is visible. A new child keeps its saved dates and parties for use after following stops. Linking alone leaves following off on a new contract. On update, omission keeps the current setting. Send changes to followed dates or parties separately after stopping.
4. To stop following, send `useParentDatesAndParties: false` with edit access on the child. Send `parentContractId: null` to unlink or a new UUID to switch parents. For a child that is already following, include `useParentDatesAndParties: false` in the same unlink or switch. A link change without the explicit stop returns a conflict.

For a new child that should follow, add `{"parentContractId":"11111111-1111-4111-8111-111111111111","useParentDatesAndParties":true}` at the top level of the import request alongside `files`. Use the resolved parent UUID and the existing import idempotency key. Access acknowledgement is an update field.

To stop following and unlink in one `clm_update_contract` call, use `{"updates":[{"id":"22222222-2222-4222-8222-222222222222","expectedUpdatedAt":"2027-01-02T10:15:00Z","parentContractId":null,"useParentDatesAndParties":false}]}`. Replace the example ID and timestamp with the child's ID and latest exact `updatedAt`. Check the item's outcome. A changed link includes `parentContractId` in `changedFields` and may report `accessMayWiden`. Read `saved.parentContractId` when you supplied an authorized link, and `saved.useParentDatesAndParties` when you supplied the follower setting.

With Parent Contracts off, family reads omit `family`, the parent filter is forbidden, and starting to follow is rejected. For the separate `POST /contracts/ingest` API flow, the established `contract.parentContractId` placement accepts a parent the API key's member can edit with the feature on or off. Ingest keeps the child's own dates and parties.

## Add documents to an existing contract

Read the contract with `clm_get_contract` and confirm the target before calling `clm_add_contract_documents` (`intent: "related"`, `"draft"`, or at most one `"replace"`). Sources are inline bytes or a reachable signed URL, not prepared upload references. If neither works, report transfer blocked rather than importing a new contract.

## Duplicates

If a document is already linked to a visible contract, tell the user which contract holds it and offer to open it. Retry with `allowDuplicate: true` only if they insist on a second copy.

## After intake is accepted

1. **Confirm receipt first.** Before any status check or wait, tell the user Contracko received their contract(s), how many, and is reading them now (even for upload links); longer contracts take a little while, do not promise a duration. If the call returned a Task, report receipt without stating the accepted count and let the client deliver the Task result.
2. **Wait via one path only:** follow [events](events.md) (Task, subscribe, or poll `clm_get_job` with `kind: "import"` and the job or upload session ID). Hold the success message until documents are actually filed, then read each `intakeOutcome` and summarize extracted fields in the same conversation.
3. **List existing notifications:** once filed, call `clm_get_contract` with `include: ["events"]` and name notifications already added (including workspace defaults). Never propose notifications while still reading.

Acceptance is not completed extraction. Related classification does not attach a document to another contract or search for a parent.

## Import errors

| Code or symptom | Action |
|---|---|
| `UPLOAD_NOT_RECEIVED` | File never reached upload storage; stop and use an offered fallback. Do not poll intake. |
| `UPLOAD_EXPIRED` | Prepare a new upload URL, PUT again, and submit the new reference. |
| `INVALID_FILE_CONTENT` or `retryable: false` | Ask the user for a valid file. For `retryable: true` items, use a new `idempotencyKey` with `clm_import_contracts`. In ChatGPT, resubmit retryable attachments with `clm_import_files`. |
