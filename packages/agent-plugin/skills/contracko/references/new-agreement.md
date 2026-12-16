# A new agreement

Help with the questionnaire and draft text, explain app-only template and signature steps, then file the executed copy via [importing contracts](importing-contracts.md).

## Human legal review

**A contract a model wrote is a draft, and it needs a human with legal competence to review it before anyone signs.** State this plainly before the user acts on output and again at handoff. Start from the organisation's reviewed template whenever one exists; never present draft clauses or negotiation positions as legal advice.

## Questionnaire

Ask in order and stop once decided, then read answers back before drafting:

1. Owned entity and counterparty (check `clm_list_parties`).
2. Subject matter, value, currency, and payment rhythm.
3. Start date (signature or fixed), fixed end or open-ended, and auto-renewal term.
4. **Notice period: ask explicitly, never default it.** Confirm the resulting notice deadline.
5. Liability cap and mutuality; governing law and jurisdiction; termination for convenience; confidentiality, data processing, and IP.
6. Contract type and required custom fields (check `clm_list_contract_types`).

## Handoff: destination and consent

A draft has no Contracko record until signed. Before writing a handoff for a later session:

- Show the exact fields to record (parties, owned entity, dates/open-ended, renewal, notice period/deadline, value/currency/payment rhythm, liability cap, governing law/jurisdiction, filing type, rejected terms with reasons) and ask the user to choose a destination: an exact local path they can secure, an encrypted vault/notebook they name, or a chat-only copy.
- State the exact destination and contents and get explicit consent before writing.
- Do not write to the working directory, temp folders, plugin data, logs, transcripts, remote stores, or Contracko without that choice and consent.
- Never include credentials or full contract text unless asked.
- If the user does not choose a destination and give consent, do not write the handoff; provide a redacted block in chat and state it is not stored.

## Drafting, signature, and filing executed copies

- Creating from templates and signature workflows (sending, tracking, chasing signers) are app-only; name the app step and never claim you created or sent anything in Contracko.
- Check `clm_list_contracts` and `clm_get_contract` before assuming an unsigned agreement is missing. For existing contracts, `clm_update_contract` supports metadata, custom-field and lifecycle-status changes (`active`, `expired`, `terminated`, `notice-given`), while preserving preference for extracted values over manual supplementation.
- Once executed, import the signed copy via [importing contracts](importing-contracts.md), compare extracted terms against the handoff, surface any differences in notice, renewal, or liability, file into any requested folder, and set notifications via [notifications](notifications.md) (`notice` to keep an exit option, `end` for renewal alerts).
