# Approvals

Tools with an `approved` input ask the user for approval themselves. State the workspace, what is affected, and any AI extractions it uses, then call the tool without `approved`. Do not ask in chat first; that makes the user approve twice.

`clm_update_contract` asks only when it updates two or more contracts. One contract saves directly. Tools without an `approved` input do not ask, so get approval in chat before consequential changes such as `report_set_sharing`, `clm_move_contract`, or a bulk import.

## Respond to the approval step

- **Form:** the person decides in the form.
- **`status: "approval_required"`:** relay the message and ask in chat. Only after an explicit yes, repeat the call with the confirmed arguments and `approved: true`:
  - `clm_replace_contract_type`: include the returned `previewId`.
  - `clm_apply_contract_reconciliation`: include `expectedContractFingerprint` and only the confirmed `selectedProposalIds`.
  - `clm_update_contract`: include only the confirmed `updates`.
- **Declined, cancelled, or `status: "no_changes"`:** stop and say nothing changed. Never use `approved: true` to get around it.

Approval covers one call. A form expires within ten minutes.

## Selection forms

Review findings and updates to several contracts show a checkbox for each item. Nothing is preselected, and only checked items apply. The contract form names each contract and the fields that change, not the new values, so list each contract's changes in chat first.

A form shows up to 25 items. For the rest, read the current state first, then send only the items not yet shown. Never resubmit items the user left unchecked.

- Findings: read `clm_get_job` with `kind: "reprocess"` for the new fingerprint, then pass only the IDs of findings not yet shown.
- Contracts: read each remaining contract's `updatedAt` and send it as `expectedUpdatedAt`. If only one contract remains, get explicit approval in chat before calling `clm_update_contract`, because it saves directly. Never split a bulk update into single updates to avoid the approval step.
