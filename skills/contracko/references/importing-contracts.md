# Importing contracts

Follow [core readiness and billing checks](../SKILL.md#connect-and-discover). Imports need `contract:write`.

## Choose import or sync

**When a document exists, default to managed import.** Let Contracko's purpose-built, accurate extraction pipeline fill the terms. Files from the user's disk, Google Drive or any cloud drive, and URLs go to `clm_import_contracts`. Chat attachments follow the [client transfer path](#getting-the-bytes-there): `clm_import_files` for ChatGPT attachments, and the offered upload panel first in Claude chat.

You may adjust or supplement fields afterwards with `clm_update_contract`, but this is not recommended; prefer Contracko's extracted values.

Creating a contract without a document, with agent-filled details, is the least-preferred path. Use it only when no document exists, through the Contracko app; no current MCP tool supports document-free creation.

Use `clm_ingest_contract` only to sync a record that already exists in another system (DocuSign, a CRM, Zapier), with that system's existing contract details and real record id. Never invent `externalSystem` or `externalId` to file a document. Follow [sync submission](#sync-a-record-from-another-system).

For related documents on an existing contract, use `clm_add_contract_documents`; follow [Add contract documents](#add-contract-documents).

## Find the files first

Contracko MCP does not browse disks or cloud drives. Use the file, Google Drive, SharePoint, Box or OneDrive tools *you already have*. For a cloud-drive file, download or fetch its bytes with those tools, then follow the import transfer path below. A drive connector is a file source, not an external contract record for sync. If you have none, ask the user to share the folder, attach files, or paste a signed download link.

Ask where the contracts live and list supported documents, skipping noise and duplicates. Group related versions, an MSA with its SOWs, and signed with unsigned copies before filing them as unrelated records. Confirm the grouping with the user.

## Getting the bytes there

MCP has no file transfer, so where you run decides how a document reaches Contracko. Decide this first, before anything else.

| You are | Use | Why |
|---|---|---|
| in a shell with network access | [Working the upload path](#working-the-upload-path), then [managed import](#managed-import) | the bytes go machine-to-machine and never touch your context |
| in ChatGPT with the file attached | `clm_import_files` with the attached files | Contracko downloads them from ChatGPT's file service. Ask for an attachment if there is none. |
| in Claude chat (web, desktop, Cowork or mobile) | follow [Claude chat transfer order](#claude-chat-transfer-order) | the panel lets the person choose documents without reading sandbox bytes |
| without network, and the file is tiny | `clm_import_contracts` with `kind: "inline"` | base64 travels through your context: roughly 1.4x the file size, so a 50 KB PDF costs around 17k tokens. The cap is 35 MiB per file, but clients manage only tens of KB in practice. |
| unable to send the bytes at all | `clm_create_upload_session`, then give the user its `uploadPageUrl` | the user adds the files in their browser, signed in to Contracko, within the hour |
| pointing at a URL Contracko can fetch | `clm_import_contracts` with `kind: "remote"` | Contracko downloads it directly. |

### Claude chat transfer order

1. Show `clm_show_upload_widget` first when offered. Ask the person to choose documents in the panel.
2. If the panel is unavailable or fails, use sandbox PUT only when you know egress to the prepared upload host is allowed. Ask permission before reading or uploading the sandbox file.
3. If sandbox PUT cannot proceed, offer a signed-in browser upload link using `clm_create_upload_session`. For unknown or blocked egress, name the relevant Claude setting once before offering the link. Stop without retrying on an egress 403.

   - Individual plans use **Settings → Capabilities → Create and edit files → Use the internet while making files**. It is off by default.
   - On Team and Enterprise, an admin adds the prepared upload hostname to the code execution allowed domains. An existing `*.contracko.com` entry covers Contracko subdomains.

### Other client limits

- **Claude Code:** use the local shell to PUT directly after command approval. With a restricted shell, allow access to the prepared upload host.
- **Codex CLI:** PUT needs `sandbox_workspace_write.network_access = true`, with egress limited to that host. Non-interactive imports need tool approval.
- **Cursor CLI:** use the literal upload command in [Working the upload path](#working-the-upload-path). **Cursor web:** attachments are limited to 4 MB, so use the upload link.
- **ChatGPT:** its sandbox has no internet. If the connector cannot pass attachments to `clm_import_files`, use the upload link.

Outside Claude chat, follow `ifUploadUrlUnreachable` if PUT cannot reach Contracko. Use only returned upload destinations. Never publish a contract to a public URL to make remote import work; use a signed or authenticated link from the user's own store.

If the document is already associated with a contract the user can see, import and ingest return a duplicate conflict instead of a second copy. Tell them which contract holds it. Only retry with `allowDuplicate: true` if they insist on another copy.

### Add contract documents

For an existing contract, read it with `clm_get_contract` and confirm the target before calling `clm_add_contract_documents`. Send its `id`, a new `idempotencyKey` and `documents` with `intent: "related"`, `"draft"` or `"replace"` (at most one replacement per request). Sources are inline bytes or a reachable signed download URL, not prepared upload references. If neither source works, report the transfer blocked rather than importing a new contract. Use the returned document outcomes. If the result is unknown or cannot establish the effective primary version or another requested attachment change, use `clm_get_contract` to confirm that change.

## Confirm before writing

Nothing here can be undone. Contracko deliberately keeps delete and archive out of an agent's hands, so a batch sent to the wrong workspace is cleaned up by hand in the web app, one record at a time.

Before a bulk import, put three things in front of the user and wait: the workspace `auth_validate` reports, how many documents you are about to send, and what they are. A single file the user just handed you needs no ceremony. Fifty files out of a shared drive does.

## Managed import

For a first contract, start with [onboarding and file consent](onboarding.md#add-your-first-contract).

One call per batch, up to 100 documents, one managed contract per document.

```json
{
  "idempotencyKey": "migration-2026-09-batch-01",
  "files": [
    {"kind": "inline", "fileName": "vendor-msa.pdf", "mimeType": "application/pdf", "dataBase64": "..."}
  ]
}
```

Files are `upload` (the `uploadReference`, `fileName`, `mimeType` and `fileSize` from `clm_create_upload_url`, up to 50 MiB), `inline` base64 (up to 35 MiB per file), or `remote` with a `downloadUrl` and `fileSize` (up to 50 MiB).

The `idempotencyKey` is bound to the payload. Replaying it with the same files returns the original import; replaying it with different files returns a 409, which says the key is spent rather than that the import failed. One key per batch, named so a human can recognise it later.

### After intake is accepted

If the intake call returned a Task, tell the user their request was received and is being processed, without stating how many contracts were accepted. Let the client deliver the Task result and skip steps 1 to 4. When the result arrives, report how many contracts were accepted and any refused files, then finish as in step 5: confirm success only for documents that are filed and summarize the extracted fields in the same conversation. Follow steps 1 to 4 only when no Task was returned.

1. **Say it first.** Before any status check or wait, tell the user Contracko received their contract and is reading it now. For several files, say how many contracts were received. Longer contracts can take a little while; do not promise a duration. Send this message even when the files arrived through an upload link.
2. **Subscribe if the client can.** A client that supports [Events](events.md) subscribes to the import events instead of checking, and reads the result with `clm_get_import_status` once `contract.import.completed` or `contract.import.failed` arrives. Do not also poll.
3. **Check with the job id.** Pass `processing.jobId` from the import or ingest result to `clm_get_import_status`. A legacy `importId` or an upload link's `uploadSessionId` also works; supply exactly one handle.
4. **Snapshot or wait.** A plain call returns an immediate snapshot. `wait: true` waits until the job finishes or at most 25 seconds, so use it only after the message in step 1. No call can wait longer.
5. **Report progress.** If the result says the contract is still being read, tell the user, show the elapsed time (and, for several files, how many are read), and check again. Repeat until it finishes. Hold the success message until the documents are actually filed, then summarize the extracted fields in the same conversation.
6. **Name the notifications that already exist.** Once the contract is filed, list its events with `clm_list_contract_events` and tell the user which notifications already exist, including any workspace defaults added at import. Do not propose reminders while the contract is still being read, because there is nothing to list yet.

The wording follows the count: one contract reads "Your contract is still being read", several read "Your contracts are still being read" with "N of M contracts read". Read each item's `intakeOutcome`.

### Upload errors

| Code | Meaning | Do |
|---|---|---|
| `UPLOAD_NOT_RECEIVED` | The file never reached the prepared destination. | Follow the returned hint and [transfer order](#getting-the-bytes-there); do not poll intake to check an upload. |
| `UPLOAD_EXPIRED` | The prepared upload passed its hour. | Prepare the file again, upload to the new URL, and use the new reference. |
| `INVALID_FILE_CONTENT` | The content is not valid base64 or not a supported document. | Ask the user for the file again. Do not resend the same bytes. |

Per document you get `status`, a `contractId` as soon as the record exists, and on failure an `errorCode` with a `retryable` flag. Retry what is marked retryable, under a new key, and treat the rest as documents that need a human.

After filing, explain [what extraction provides and import before modelling](onboarding.md#what-extraction-gives-you-for-free), and the [pending-review status](reviewing-ai-analysis.md#pending-review-and-reconciliations). For questions use [portfolio review](portfolio-review.md); for requested filing changes use [workspace organisation](organising-the-workspace.md#folders-and-filing).

## Sync a record from another system

For `clm_ingest_contract` ("Sync contract from another system"), first apply [Choose import or sync](#choose-import-or-sync). At least one prepared document is required.

Prepare and upload the documents through [Working the upload path](#working-the-upload-path), or reuse their existing references. Submit `externalSystem`, `externalId`, the source's `contract` details, and `files` containing each unchanged `uploadReference`, `fileName`, `mimeType` and `fileSize`; mark the main document `isPrimary`. Discovery requires `uploadReference`; legacy `r2Key` is accepted only for compatibility and is hidden from discovery. Never derive either reference from a storage key.

Reusing the same source id with identical details and document references returns the same contract; keep those inputs unchanged on retry. Follow [accepted intake](#after-intake-is-accepted). Read the contract with `clm_get_contract` only when the result does not confirm the filing or another value you need.

Send `contract.endDate`, or `contract.isOpenEnded: true`. Set source values explicitly: otherwise `status` defaults to `active`, `autoRenewing` to true, the renewal period to 1 year and the notice period to 1 month.

## Working the upload path

Prepare with `clm_create_upload_url` using the actual `fileName`, `mimeType` and `fileSize`. Reuse an existing upload reference instead of uploading the same document again. Supported files: PDF, DOCX, TXT, RTF, JPEG and PNG, up to 50 MiB each. Upload destinations and unused references expire within an hour.

**1. Measure the file without reading it.** You need `fileSize` in bytes and a `mimeType`, and neither requires the contents:

```bash
stat -f%z contract.pdf          # bytes (macOS; stat -c%s on Linux)
file --mime-type -b contract.pdf
```

Reading a PDF to size it defeats the entire point of this path.

For `stat`, `file` and `curl`, use the absolute local path as one literal argument. In a POSIX-compatible shell, enclose the path in single quotes and replace each embedded apostrophe with `'\''`. If the client accepts an argument array, pass the path directly as one element.

**2. PUT the bytes only to the returned `uploadUrl`.** `clm_create_upload_url` returns a destination valid for one hour and a reference. Compare the parsed destination with the configured Contracko MCP server URL from the connection settings. Require HTTPS and the exact same origin (hostname and port). Require the pathname to start with `/mcp/files/v1.` and reject URLs containing a username or password. If you cannot verify the configured origin or the destination fails a check, offer the signed-in browser upload flow. Otherwise, keep the returned URL unchanged. Never upload contract bytes to third-party hosts or file-sharing services, including as a workaround for a blocked upload.

For a PDF, execute exactly one literal command:

```bash
curl -T '/absolute/path/contract.pdf' -H 'Content-Type: application/pdf' '<uploadUrl>'
```

Pass the actual path and unchanged returned URL inline as separate literal arguments. Apply the same shell quoting to the URL. If the client cannot preserve each value as one unchanged argument, or either value contains curl glob characters (`[`, `]`, `{`, `}`), use the signed-in browser upload flow. For another accepted file type, use the matching declared `Content-Type`; the server requires this header. Run the upload as one command, with no chaining, subshell, URL file, variable, extra destination, or added curl options. Do not follow redirects. This plain curl command does not display HTTP status; exit code zero alone does not prove the bytes arrived. If it completes with no transport error or upload-error response, continue to the intake call using the returned reference, but do not claim upload or filing success yet. Contracko validates stored bytes before creating a contract. Confirm the intake outcome from the result. If it does not establish the requested filing, use `clm_get_contract` with the returned contract ID to verify the destination. If intake returns `UPLOAD_NOT_RECEIVED`, stop and tell the user or use an offered fallback. Do not retry intake as an upload-status polling loop.

If upload fails or policy blocks it, stop and tell the user. Follow [transfer order](#getting-the-bytes-there); keep policy intact.

In Cursor CLI, Codex CLI and Claude Code, restrict upload egress to the prepared upload host. Without enforceable restrictions, keep uploads approval-gated or use a fallback. For Cursor, restrict the shell rule to the exact HTTPS origin from the configured MCP connection and the `/mcp/files/v1.` path prefix. Also deny a second `://` and standalone flags `-x`, `--proxy`, `--resolve`, `--connect-to`, `-k`, `--insecure`, `-K`, and `--config`. Match arguments, not substrings in base64url tokens. The glob alone is not a security boundary.

**3. Submit through the chosen intake path.** For a known external record, return to [sync submission](#sync-a-record-from-another-system); otherwise follow [managed import](#managed-import). Then follow [accepted intake](#after-intake-is-accepted). Read a resulting contract with `clm_get_contract` only when the result does not confirm its filing or another value you need. Acceptance is not completed extraction. Related classification neither attaches to another contract nor searches for a parent.

## When something goes wrong

| Symptom | Reading |
|---|---|
| 409 on a retry | the idempotency key is spent; where the payload is identical, the import already exists, so go look it up |
| stuck in `extracting` | normal for minutes; keep honouring `pollAfterMs` before calling it stuck, or wait for the [extraction events](events.md) if subscribed |
| `retryable: false` on an item | the document itself is the problem, so surface it to the user |
| 400 `code: "custom"` on `endDate` | the open-ended rule above |
| the tools are missing entirely | follow [readiness and recovery](../SKILL.md#errors) |

**Done when:** successful intake outcomes establish the requested contracts, and you report per-item failures and extraction-review status. Use `clm_get_import_status` when the managed import returned no Task and has no terminal outcome yet, and `clm_get_contract` when the result cannot confirm the requested filing.
