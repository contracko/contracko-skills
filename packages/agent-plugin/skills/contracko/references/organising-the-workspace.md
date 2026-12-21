# Organising the workspace

## Import before modelling

Import a few real contracts first so Contracko's extraction shows what native fields already cover. Inspect `clm_list_contract_types` and `clm_list_parties` before proposing new types, fields, or parties. Propose the field list and wait for confirmation before creating or changing it.

- Prefer native dates, parties, and values over duplicate custom fields; use `select` or `multi_select` for known option sets.
- `clm_update_contract_type` replaces the full `fields` set when supplied: include every field to keep. List before creating to avoid duplicate-name 409 conflicts.
- **Type generation and batch re-reads:** use `clm_start_type_generation` to derive a type from a prepared example (`clm_create_upload_url`, `purpose: "type_generation"`) or saved document, then expand matched types with `clm_expand_type_generation`. After type edits, use `clm_reread_contract_type` (or `clm_reprocess_contract_document` with `readMode: "custom_fields_only"`) to extract new fields on existing contracts. Each contract counts as one AI extraction, and changes save only after human approval. See [events](events.md) for waiting on generation and re-read jobs.

## Parties

- `isOwned` marks the user's own legal entity; `name` is display name, `legalName` is registered name. Resolve existing parties before creating a duplicate.
- Set `taxId` and `registrationNumber` only on `company`, `non-profit`, or `government` parties, never on an `individual`, and never put a personal identifier in them. Switching a party to `individual` must clear both in the same `clm_update_party` call.

## Folders and filing

- `clm_list_folders` with no `parentFolderId` (or `null`) returns only the visible root. Root pages are not the full tree: page each parent with `cursor` / `nextCursor` until `null`, then recurse into visible child folders.
- Hidden folders and their ancestors are omitted. Never claim a hidden folder exists or does not exist.
- `filing.kind` is `unfiled`, `folder`, or `unavailable`. `unavailable` is not `unfiled`; never invent a hidden folder ID. To audit unfiled contracts, page `clm_list_contracts` and check `filing.kind` locally (`folderId: null` is not a list filter).

### Filing and folder changes

1. Select the target folder with `clm_list_folders`. Pass `id` for one folder's path, permissions, and bounded member details. Use `clm_get_contract` with `include: ["access"]` when effective contract access matters.
2. State the visible destination path and every affected folder or contract. Disclose that moves can drop inherited access and reassign scheduled email notifications to the contract owner, and that moving a folder to root disables limited access without restoring it if moved back. Confirm the destination and every bulk change before writing.
3. Create folders with `clm_create_folder`; rename or move folders with `clm_update_folder`; file or unfile 1 to 100 contracts with `clm_move_contract` (`contractIds`, `folderId` or `null` only when unfiling is requested).
4. Folder deletion and direct access administration stay in the Contracko app.

## Registers

Recurring registers (SaaS contracts, leases, permits, certificates, insurance policies, warranties, domains) follow one pattern: a contract type, countable custom fields, native renewal dates, and notifications.
