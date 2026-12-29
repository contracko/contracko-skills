# Reviewing AI analysis

Read analysis and metadata together via `clm_get_contract` with `include: ["analysis"]`.

## Contract types

Find pending types with `clm_list_contract_types` and `reviewStatus: "pending-review"`. Recommend the app for review. To confirm, edit or replace a type, follow [organising the workspace](organising-the-workspace.md).

## Pending-review and re-reads

- `entityStatus: "pending-review"` marks an unconfirmed extraction. Where a number decides something, state whether it is unreviewed; never present an unreviewed extracted value as confirmed fact.
- List completed re-reads read-only with `clm_list_contract_reconciliations`.
- Use the read-only `clm_get_job` with `kind: "reprocess"` to view the result of a re-read. A person approves each finding in Contracko or through `clm_apply_contract_reconciliation`. Pass the review's fingerprint as `expectedContractFingerprint`. Omit `selectedProposalIds` to offer all pending findings in a form. See [approvals](approvals.md).

## Risk and liability

- Quote `evidenceQuote` when the user is making a decision. Headlines without the supporting sentence produce confident wrong answers.
- A `null` field (such as `risks: null`) means analysis has not run or found nothing, not "no risk". State which you are looking at.
- For liability, check `liabilitySummary`, `liabilityCapAmount`, `liabilityCapCurrency`, `governingLaw`, and `jurisdiction` on the contract record.
- Contracts and analyses stay in their source language. Translate for the user and keep the original wording wherever you quote it as evidence.

## Ground answers in document text

- **Find a clause:** `clm_search_contract_documents` first (`contractId` when known; `documentId` requires `contractId`). Use `exact` when external query transfer is not authorised or when stable pagination is needed. Cap `limit` on library-wide searches to protect context.
- **Read sequentially:** `clm_read_contract_document` on one identified contract, following `nextCursor` rather than assuming you saw the whole text.
- **Report `completeness`:** `partial` means unindexed files, mixed searchable scope, or semantic/hybrid ranking, not an exhaustive search. Name what was searched and what was not.
- **Download file:** call `clm_get_contract_document_download_url` for the original or preview PDF. Let clients that support native downloads deliver the file. Otherwise, fetch the returned 15-minute app link if needed and keep the signed URL out of chat.

## Activity history

Use `clm_list_activity` for audit history (newest first):

- Pass one scope per call (`contractId`, up to 10 `contractIds`, `partyId`, `contractTypeId`, `folderId`, `locationId`), or only `actor` for workspace-wide contract activity (10 per page; non-contract events omitted).
- Use `view: "provenance"` (contracts only) for who or what last set each field; a field with no entry has no recorded origin. Use `view: "summary"` (requires a scope ID) for counts.
- If `complete: false`, older changes were not scanned; say so.
- Text diffs are redacted: report that the field changed, not unseen text.
- Name the `origin` when asked whether a person or AI set a value (`ai_extraction`, `ai_chat`, `ai_suggestion`, `mcp`, `integration_api`, or `app`, where `app` without an `actor` is a system event).
