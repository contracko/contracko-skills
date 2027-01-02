# Changelog

User-facing changes to the Contracko skills and plugin packages. From 1.1.0, every public package and client manifest shares the [single version](DISTRIBUTION.md#versioning) in `packaging/manifest.json`.

## Unreleased

- Read visible contract families, page through children, and link or unlink parent contracts. Choose when to follow a parent’s dates and parties or attach a supporting file as a related document.

## 1.5.0, 2026-12-29

- Install the Contracko skill and MCP connection together in Google Antigravity.
- Approve sensitive changes in a form, or in chat when your client has no forms. Choose which findings and contract updates to apply.
- Approve in chat the items a form did not show. Checked items apply, and unchecked items are not submitted again.
- Follow the Connect result: an empty workspace is invited to import its first contract, and a connection without write access is reported as read-only.
- Review contract types from the skill: list pending types, confirm or edit one against the version it was read, or replace a type from an approval preview that names the contracts and values it loses. Re-read the affected contracts when the change recommends it.
- Pinned patched `undici`, `body-parser` and `qs` versions in the `@contracko/mcp` launcher dependencies.

## 1.4.0, 2026-12-21

- Use the read-only `clm_get_job` to check imports, type generation, document re-reads, and type re-reads.
- Import conversation attachments directly from clients that support native file uploads.
- Download original documents or preview PDFs in compatible clients, with a short-lived link for other clients.

## 1.3.1, 2026-12-20

- Re-released as `1.3.1` to publish a fresh `@contracko/mcp` package after the previous staged `1.3.0` release could not be restaged; no tool or skill behavior changes.
- Pinned the [stdio launcher examples](README.md#install) to `@contracko/mcp@1.3.1`.
- Updated directory sync to run public-only with no stored credentials.

## 1.3.0, 2026-12-19

- Matched the released Integration API and MCP conventions for `include` expansions, list-shaped actions, and Events and Notifications.
- Read one folder or party by passing `id` to its list tool. Copy a saved dashboard by passing `copyFromDashboardId` to `report_create_dashboard`.
- Limited attachment import to ChatGPT and removed the disabled share-creation tool. Existing share lookup and revocation remain available.
- Shortened the MCP connection instructions to fit Claude Code and reduced MCP startup work. Pinned the released tool surface for automated contract checks.

- Updated the [change history section](skills/contracko/references/reviewing-ai-analysis.md#activity-history) for the new `clm_list_activity` options: several contracts in one call, party, contract type, folder and location scopes, one person across the workspace, a changed-field filter, and the provenance and summary views.
- Added the `owner` and `ownerNot` filters on `clm_list_contracts` to [portfolio review](skills/contracko/references/portfolio-review.md).
- Added `clm_list_activity` to the [change history section](skills/contracko/references/reviewing-ai-analysis.md#activity-history): read who changed a contract or party and when, and whether a person or AI entered a value.
- Re-pinned the contract fixture to the current tool catalog.
- The assistant now shows you the exact problem report and asks for approval before sending feedback you request.
- Updated the tool index to the current tool list. `clm_bulk_update_contracts` is no longer listed. `clm_update_contract` now takes 1 to 100 updates in one call and `clm_get_contract` takes 1 to 20 IDs, each with per-item errors.
- The [import guide](skills/contracko/references/importing-contracts.md) now keeps the accepted count and the extracted-field summary for the delivered result when an import returns a Task.
- The [import guide](skills/contracko/references/importing-contracts.md) now lets the client deliver the result when an import returns a Task, and reads a contract after intake only when the result does not confirm what was needed.
- Write guidance now treats the saved values in a successful result as confirmation. Read again only after an unknown outcome or when the result cannot show what was saved.
- Added the `contract.notice_deadline.approaching` event to the [Events reference](skills/contracko/references/events.md), with its `daysAhead` and `folderId` options.
- Noted that contract type generation, contract type re-reads and other long-running jobs can return a Task when the client supports Tasks.
- Corrected the fields listed for contract list rows in [portfolio review](skills/contracko/references/portfolio-review.md).
- Added a Feedback section to the tool index: when to call `submit_feedback`, what to send, and what never to include.
- Pinned the [stdio launcher examples](README.md#install) to `@contracko/mcp@1.3.0`.

## 1.2.7, 2026-11-18

- Added `report_get_dashboard_data` to the tool index: read a saved dashboard with every block's current results in one call, with guidance for summarising or charting those results.
- Removed `report_start_generation` and `report_get_generation_status`, which are no longer available. Build dashboards with the preview, create and block tools.
- Added `clm_expand_type_generation`, which adds selected missing fields to an existing contract type matched by type generation.
- Re-pinned the contract fixture to the current tool catalog.
- Added a "Use when" line to the skill description and to the start of `SKILL.md`, so agents can tell when to load the skill.

## 1.2.6, 2026-11-11

- Added an [Events reference](skills/contracko/references/events.md): when a client supports MCP Events, subscribe instead of polling for imports, extraction and upcoming dates, and use the status tools only when it cannot. Import waiting guidance now points to it.
- Added the Reports dashboard tools and the external contract link tools to the tool index, with the preview, approval and deletion rules, and a route for building, editing and sharing dashboards.
- Corrected the tool counts and the guidance for older credentials: an admin can add the missing access to the key, or the user can re-consent.
- Documented the custom-fields-only re-read on `clm_reprocess_contract_document`, listed all four free-trial caps in the launcher help, and updated the Gemini and directory package descriptions for the single `contracko` skill.
- Re-pinned the contract fixture to the current tool catalog.
- Pinned the [stdio launcher examples](README.md#install) to the published `@contracko/mcp@1.2.5` package.
- Aligned public package versions at 1.2.6 and regenerated the directory package.

## 1.2.5, 2026-11-04

- The README install section now lists the Claude, ChatGPT and Cursor listings first and marks the manual skill and endpoint steps as the fallback.
- Clarified the Cursor plugin description for the single `contracko` skill and aligned public package versions at 1.2.5.

## 1.2.4, 2026-10-27

- Updated package metadata and aligned public package versions at 1.2.4.

## 1.2.3, 2026-10-27

- Updated the ChatGPT description, subtitle and capabilities list for contract review, repository search and deadline reminders.

## 1.2.2, 2026-10-27

- Updated plugin descriptions, including Cursor's shorter description, and aligned public package versions at 1.2.2. CLM and Parser guidance in the skills is unchanged.

## 1.2.1, 2026-10-25

- Added ChatGPT-specific skill variants without product purchasing instructions. Other platforms retain their existing skill content.

## 1.2.0, 2026-10-21

- **Breaking, 1.2.0:** consolidated four skills into one `contracko` skill with on-demand workflow references. Retired `contracko-import` (now `references/importing-contracts.md` and `references/onboarding.md`), `contracko-review` (now `references/notifications.md`, `references/reviewing-ai-analysis.md` and `references/portfolio-review.md`), and `contracko-create` (now `references/new-agreement.md`), all under `skills/contracko/`. Workspace organisation moved from the core into `references/organising-the-workspace.md`.
- **Migration:** reinstall or update the plugin. Claude chat users upload the single `contracko.zip` and can delete the old three skills. The core now relays server billing guidance instead of duplicating envelope fields.
- Aligned public package versions at 1.2.0 and regenerated the directory package. The ChatGPT manifest and ZIP layout are unchanged.

## 1.1.5, 2026-10-20

- Made [import versus sync](skills/contracko/references/importing-contracts.md#transfer-path-by-client) explicit: default to Contracko's extraction pipeline when a document exists; later agent field updates are possible but not recommended. Document-free entry in the app is the least-preferred path; sync requires an existing external record with real source identifiers.
- Clarified cloud-drive download/fetch before import and routed tool-choice guidance to the import skill.
- Bumped the unified public version to 1.1.5 and regenerated the directory package.

## 1.1.4, 2026-10-16

- Synced Release 17 [billing and allowances](skills/contracko/SKILL.md#billing): plain-text refusal envelopes, partial imports, current-reader Task notices, connection summaries and remaining allowances.
- Bumped the unified public version to 1.1.4 and regenerated the directory package.

## 1.1.3, 2026-10-15

- Synced Release 16 [CLM billing notices](skills/contracko/SKILL.md#billing): relay audience-specific messages and links verbatim, preserve accepted imports, and do not retry refused work.
- Updated launcher help to follow the returned billing notice instead of prescribing a subscription at every limit.
- Bumped the unified public version to 1.1.3 and regenerated the directory package.

## 1.1.2, 2026-10-14

- Synced Release 15 intake wording and read-only Parser balance checks; see [import and sync](skills/contracko/references/importing-contracts.md).
- Bumped the unified public version to 1.1.2 and regenerated the directory package.
- Added the [ChatGPT package](packaging/chatgpt/README.md), separate from the generic directory ZIP.

## 1.1.1, 2026-10-13

- Synced Release 11 [workspace consent](README.md#install) and [Contract Management refusal recovery](skills/contracko/SKILL.md#errors).
- Synced Release 12 part 1 [CIMD/DCR compatibility](README.md#install) and immediate refusal of revoked credentials.
- Added the missing generation, type re-read and upload-panel tools to the tool index, including costs and saved-state effects.
- Corrected [Claude chat transfer order](skills/contracko/references/importing-contracts.md#transfer-path-by-client) and [ChatGPT ZIP guidance](packaging/directory/README.md).
- Unified public versions and regenerated mirrors at 1.1.1; deduplicated instructions and trimmed the install prompt.

## 1.1.0, 2026-10-09

- Aligned public plugin, extension, MCP Registry and npm package versions at 1.1.0.
- Added the deterministic `contracko-agent-plugin.zip` package with canonical skills, an MCP descriptor and source metadata.
- Updated tool guidance: reprocess and reconciliation checks can change saved state, filing moves can remove inherited access and reassign notifications, and Parser balance/preflight can initialize the credit ledger. Document search and extraction guidance identifies external AI processing.

## 0.7.12 (Agent Plugins 0.8.7), 2026-10-08

- CLM and Contracko Parser are described as separate products. Adding, importing and managing contracts (`clm_*`), including bulk imports, never needs Parser credits. `parser_*` is separate bulk document processing that uses Parser credits.
- The 7-day CLM free trial is documented with its whole-trial caps: 3 AI extractions (imports and document re-reads count), 10 Clara messages and 1 signature request. At a cap, tell the user it is a plan notice, keep accepted work and do not retry. Subscribing lifts the caps and keeps the original free end date. Parser credits do not lift them.
- Parser's free allowance is 20 credits once per workspace without an eligible Parser subscription, not 20 extractions. An extraction costs 1 to 5 credits per document, and review doubles the cost.
- `npx -y @contracko/mcp --help` prints this guidance without connecting.

## 0.7.11 (Agent Plugins 0.8.6), 2026-10-07

- Claude chat (claude.ai, Claude Desktop chat, Cowork, mobile) blocks outbound hosts in the code-execution sandbox by default. The README and import skill now match what Contracko tells Claude users: if available, open Settings > Capabilities > Code execution and file creation, allow network egress, and add `app.contracko.com` under Additional allowed domains.
- On Team and Enterprise, an organization Owner allows it once for everyone under Organization settings > Capabilities > Package managers + specific domains, adding `app.contracko.com`.
- Local agents (Claude Code, Cursor, Codex CLI) upload from your own shell and only need the command approved. If a strict sandbox blocks network access, allow `app.contracko.com` in its sandbox or network settings. ChatGPT needs no setting.

## 0.7.10 (Agent Plugins 0.8.5), 2026-10-07

Matches the Contracko MCP behaviour live in production on 2026-10-07. Agents see no new tools.

- First contract: the skills describe the server's first-contract invitation (attach the file or give its path, ask permission before reading or uploading, use the person's own document).
- After an import or ingest is accepted, tell the user Contracko received their contract and is reading it now before any status check or wait. For several files, say how many were received.
- `clm_get_import_status` takes `processing.jobId` and returns a snapshot by default. `wait: true` waits at most 25 seconds. Still-reading results show elapsed time, with singular or plural wording and a count of contracts read for several files.
- Upload errors have recovery steps: `UPLOAD_NOT_RECEIVED` (run the upload again, or send a tiny file inline), `UPLOAD_EXPIRED` (prepare again) and `INVALID_FILE_CONTENT` (ask for the file again).
- Claude chat (web and desktop) order: upload from the sandbox with one `curl -T`, then inline base64 if the network is blocked, and the upload link only if neither works.
- Contracko serves MCP protocol 2026-07-28 alongside the earlier versions. No skill change is needed.
- Updated skill maintenance instructions.

## 0.7.9 (Agent Plugins 0.8.4), 2026-10-04

- Local uploads now use one literal curl command with the required Content-Type header and only the returned Contracko upload URL. This is the single-command upload that is now live in production; the README and the Cursor, Codex, and Claude notes use the same command.
- Contract files go only to the returned upload URL on `app.contracko.com`, never to a third-party host or file-sharing service, even to work around a blocked upload. If the upload fails or is blocked, the assistant stops and tells you.
- A finished curl command does not prove the bytes arrived. Filing is confirmed from the intake result and the contract read-back, and an `UPLOAD_NOT_RECEIVED` result stops the import.
- Added a README upload policy for Cursor, Codex, and Claude: allow only `app.contracko.com`, with a narrow Cursor shell entry and denials for extra destinations and unsafe curl flags.

## Maintenance, 2026-10-04

- CI now checks the complete canonical skill tree against the generated Agent Plugins package, including newly added skills that the generator would otherwise omit.

## 0.7.8 (Agent Plugins 0.8.3), 2026-10-04

Matches the Contracko MCP surface live since 2026-10-04 (52 tools, about 24k tokens of tool descriptions).

- Two new tools: `clm_import_files` imports files attached in ChatGPT, and `clm_create_upload_session` returns an upload link where the person adds files in their browser.
- After a signed upload, `clm_import_contracts` now accepts `kind: "upload"`, so Contracko extracts the file without its bytes passing through the assistant. Inline files go up to 35 MiB each; upload and remote files go up to 50 MiB.
- The import skills now choose the upload path by client: a shell with network uses the signed upload, ChatGPT uses attached-file import, and a client without network sends only tiny files inline and otherwise gives the user an upload link. Contract files go only to the returned Contracko upload address, never to a third-party host.
- The README explains how to add a contract on Claude web and desktop, Claude Code, ChatGPT, Codex, and Cursor.
- Comments now say that Contracko emails the contract's followers.

## 0.7.7, 2026-10-04

- Cursor now has its own shorter plugin description, because the Cursor marketplace truncated the full one mid-sentence. Every other client keeps the full description.

## 0.7.6 (Agent Plugins 0.8.2), 2026-10-03

- Added `clm_search_tools` guidance: use it when unsure which tool fits, before multi-step jobs, and for the first contract in an empty workspace.
- Added an "Add your first contract" job: `clm_create_upload_url`, upload, `clm_ingest_contract`, then read back.
- The tool index now lists all 50 tools, including document re-reads and their read-only findings. `clm_get_folder_access` is gone; `clm_get_folder` shows who can see a folder.
- Connect steps are now sign in or start the trial, then consent. There is no workspace choice.
- Event and notification writes now say that Contracko emails each notification to its recipient.
- Party tax and registration numbers are documented as organisation-only.
