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

## Import a child contract

For an import that must link a parent, use the [Contract Management API](https://contracko.com/developers/api/contract-management) when the user has authorised API access. The MCP import tools have no parent field. If only MCP is available, direct the user to the app for the parent link.

Before API ingest, confirm the parent and the access effect. In `POST /contracts/ingest`, set `contract.parentContractId` to a parent the API key's member can edit. With a folder, the child follows the folder's access. Without a folder, the child follows the parent's access. With neither, the default is workspace visibility. The new child keeps its own dates and parties.

The API accepts a parent whether Parent Contracts is on or off. With it off, list and detail omit `family` and the parent filter is forbidden.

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
