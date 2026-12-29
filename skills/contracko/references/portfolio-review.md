# Portfolio review

## Filter first, then page

Use `reviewStatus: "pending-review"` on `clm_list_contracts` to find contracts awaiting review.

- Narrow `clm_list_contracts` with the tightest supported server filters first, then follow `nextCursor` until `null` with unchanged filters (`limit` may vary; never edit cursors).
- All supplied filters combine with AND. `query` is a literal substring match on title and counterparty name, not semantic search.
- For unsupported local filters (value, currency, null-presence, custom fields), page the entire server-filtered set before filtering locally. Never use a date window to find missing dates because null dates are excluded.
- Use list row fields (including `noticeDate` and `updatedAt` as `expectedUpdatedAt`) without fetching `clm_get_contract` unless you need description, notes, notice/renewal periods, or files.
- If the filtered set is too large to page completely, say so before answering and propose a narrower filter.

## Read a contract family

With Parent Contracts enabled for the organisation, read `family.parent` in list rows and details. A child is a full contract with its own ID and fields. A null parent or an empty child list means there are no such relatives you can see. Describe only the relatives visible to the connected member.

Detail includes the first 50 visible direct children in `family.children`. If `family.hasMoreChildren` is true, call `clm_list_contracts` with that contract's ID as `parentContractId` and follow `nextCursor`, keeping the same filter. An unknown or unavailable parent returns a not-found error. With Parent Contracts off, responses omit `family` and the parent filter is forbidden.

A linked child can keep its own dates and parties or follow its parent's. Use the child's returned effective dates and party names when it follows. The family link alone does not show whether the child follows those terms. If followed terms are unavailable, `startDate` and `status` are null and date and status filters exclude the contract. Say “the dates are not available now,” and report that the filtered list may omit contracts whose terms are unavailable.

## Deadlines: notice and end dates

- **Get today's date from the environment before comparing dates.** Never rely on a remembered date.
- For contracts ending OR needing notice, run `endDateFrom`/`endDateTo` and `noticeDateFrom`/`noticeDateTo` as two separate calls and deduplicate by contract ID (combining both in one call requires both to match).
- Sort by `noticeDate`, not `endDate`.
- `isInNoticePeriod: true` is urgent (notice window is open now). `autoRenewing: true` indicates renewal; never call a contract committed without `noticeDate` evidence. `isOpenEnded: true` has no end date by design, not missing data.

## Priority audit and vendor rollups

Bucket paged results in this order (drop empty buckets), ranking inside each bucket by `noticeDate` then value, and state how many contracts you paged:

1. Notice window open (`isInNoticePeriod`)
2. Notice due in the next 90 days
3. Ending soon without auto-renew
4. Auto-renew with `noticeDate` evidence that it is already committed
5. `entityStatus: "pending-review"`
6. Missing `noticeDate` or `endDate` (and not `isOpenEnded`)
7. Missing `financialAnnualValue`
8. Unfiled contracts (`filing.kind === "unfiled"`)
9. Analysis missing (`risks: null` means no analysis, not no risk)

- **Vendor queries:** resolve the vendor with `clm_list_parties` first (confirm if ambiguous), then page `clm_list_contracts` with `counterpartyId`. Pass `id` to `clm_list_parties` for one party's full contact and address details.
- **Currencies:** check `financialValueCurrency` before summing. Sum per currency or state your conversion rate.

## Saved report dashboards

- Call `report_get_schema` for block templates and field capabilities, then validate with `report_preview_block` before `report_create_dashboard`, `report_add_block`, or `report_update_block`.
- To copy a saved dashboard, call `report_create_dashboard` with a `title` and `copyFromDashboardId`. Omit `blocks` when copying.
- Read dashboard blocks, live data, sharing grants, and eligible recipients together via `report_get_dashboard` (`include: ["data", "sharing", "principals"]`).
- Deletion is two-step (`report_propose_dashboard_deletion`, then `report_delete_dashboard` with its `expectedRevision`). Deletion and block removal (`report_remove_block`) are irreversible and ask for approval themselves. Sharing replacement (`report_set_sharing`) is irreversible and does not: get explicit approval in chat first.

## Compare proposals and versions

There is no playbook or redline-diff tool; assemble a table (`term | A | B | better position`) with `evidenceQuote` on decisive terms:

- **Two filed contracts:** read both with `clm_get_contract` (`include: ["analysis"]`) and search contested clauses (price, term, notice, liability, termination, data, IP).
- **Two unfiled proposals:** import them as two contracts via [importing contracts](importing-contracts.md), then compare.
- **Redline vs prior draft:** if not already attached, attach missing versions to one contract with `clm_add_contract_documents`; then read both texts. Analysis is per document, not a diff.
- Playbook scoring stays in the Contracko app; say so and still deliver the A/B table.
