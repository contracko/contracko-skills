# Notifications

Every notification hangs off a contract event. List existing events first via `clm_get_contract` with `include: ["events"]`.

## List before proposing

Name every existing notification to the user before proposing any new one (workspace defaults often add notifications at import, especially on the notice date). Never propose a duplicate with the same event, offset, direction, and recipient; offer only what adds value (another recipient, a different lead time, or the end date).

## System vs custom events

- **System events** (`notice`, `end`, `open_ended_review`) already exist; never create them. Renewal alerts target `end`. Attach notifications with `clm_create_notifications` (`anchorType: "system"`, matching `systemType`).
- **Custom events** (review meetings, option windows, insurance expiries) are created with `clm_create_contract_events`, optionally with nested notifications in the same call.
- **Annual review:** On an open-ended contract, use `open_ended_review`. Otherwise create a custom event, or fall back to a review custom field or the anniversary of `startDate`, and state which rule you used.

## Disclose emails and manage versions

- Contracko emails recipients when due. Before creating or changing a notification, say who will be emailed and when. Deleting a notification or its event stops that email.
- Updates and deletes require `expectedUpdatedAt` (UTC ending in `Z`). Changing notifications on a custom event advances that event's version: re-read events via `clm_get_contract` (`include: ["events"]`) before replacing its notification set with `clm_update_contract_events`.
- Deleting an event deletes all its notifications; `clm_delete_notifications` removes notifications while keeping the event.
- A client that supports [Events](events.md) can subscribe to `contract.event.upcoming` and `contract.notification.sent` instead of polling dates.
