# Availability Poll (Chouseisan etc.)

Build a date-poll event from chat context and the user's own calendars.

## Pick candidates

- Start from dates stated in the chat (NG weeks, preferred days). Do not drop a date just because it is a weekday; judge each date and each slot (daytime start ~13:00, evening start ~19:00) separately.
- Read every calendar before listing. Outlook: query each candidate date directly, including tentative and OOF items. A natural-language answer can omit entries; re-query per date when a result looks short. TimeTree (all calendars selected): month view hides entries behind a `+N` badge, so check the badge on candidate days, and open event details because the month cell shows only the start time. Read the end time and notes before deciding a slot.
- An event whose title or notes imply an evening (after-party, guest stay, dinner) blocks the evening even if its listed time ends earlier.
- A slot is a candidate only when no event overlaps it and no event ends within an hour before it. A sparse unknown end time (for example a gym block) is a doubt: shift the start (for example 20:00) and say so.
- A disabled time field on an existing TimeTree event was seen once; the cause (creator, calendar permission) is unconfirmed. Do not work around it; report it and ask the user to edit or to create their own event.
- Show the user a table (# / date / daytime / evening / reason) before or with the result, and list excluded dates with the reason. Treat the user's own calendar answers as final.

## Create

1. Log in first (the poll site works anonymously, but an anonymous event has no recoverable admin URL and cannot be deleted later). Type the known login ID; the user types the password/MFA. Confirm the signed-in user name in the header.
2. Page snapshots go stale after reload and validation; re-snapshot before filling. Fill name, memo (state the start-time assumption), and the candidate textarea (one per line, e.g. `12/19(土) 昼 13:00〜`).
3. Candidates must be in chronological order, daytime before evening. The add form appends, so to reorder before any responses, delete every existing candidate (pace clicks ~400 ms apart) and add the full sorted list in one save.
4. The add form has a suffix checkbox that appends a default time; uncheck it when each line already carries its time.
5. Edit via the organizer menu (イベントを編集) on the event page; read back the rendered page after a short wait and compare the distinct candidate set with the intended list.
6. Share only the participant URL; do not post to a group chat without the user's approval.
