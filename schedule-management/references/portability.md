# Portability and Calendar Routes

What another environment needs to run `schedule-management` end to end.

## Assets

| Kind | Item | Notes |
|---|---|---|
| Rules | `SKILL.md` | Copy the whole skill folder. |
| Preferences | Default destinations, address verification, provisional-hold style | Live in the user's memory, not here; restate them in the target harness's instructions. |
| Outlook | A Microsoft Graph calendar route (WorkIQ MCP or Graph API) | Read, create, update, availability, sensitivity. |
| Google | `scripts/google_calendar_upsert.py` | Env `GOOGLE_CALENDAR_SA_JSON`, `GOOGLE_CALENDAR_ID`; the service account must have owner access to the target calendar. |
| TimeTree | `scripts/start-calendar-browser.ps1` + `scripts/timetree_create_event.py` | Env `TIMETREE_CALENDAR_URL`, `CALENDAR_BROWSER_CDP`; needs a persistent signed-in Edge profile. |
| Secrets | Service-account key, TimeTree login | Never copy into the repo; re-provision per machine and keep only the location in the host's private notes. |
| Packages | `google-api-python-client`, `google-auth`, `playwright` (Python) | Install on first failure only. |

## Gotchas

- TimeTree has no supported write API; the CDP browser writes through the visible UI. The browser may need a relaunch and a re-check of the signed-in calendar before use.
- TimeTree restores an unsaved draft after a relaunch. Navigate to a fresh `events/new` URL and confirm the form fields before saving, or a draft of another event can be saved by mistake.
- The TimeTree Note field opens a modal that blocks Save until OK is pressed.
- A screenshot taken right after a click can show the previous state; read field values from the DOM before trusting it.
- Time dropdown options exist as hidden duplicates (tiny month-cell labels also match the text); click only the dropdown item (width > 100 px), then confirm both times in the form before saving.
- The create form remembers the previous All-day switch: read `input[type=checkbox]` before filling and toggle it (with `e.click()`) until it matches the request, or the time fields never appear and a timed event cannot be saved. In the date picker the same day number also shows as a greyed day of the neighbouring month: check the picker header month, pick the cell of that month, and read the start and end date inputs back before saving.
- A timed-out readback does not mean the save failed. Re-running the creation after a timeout or a partial form creates duplicates (one retry produced four events with wrong end times). Count same-title events in the month view first, edit or delete by event URL, and never blindly retry.
- The month view may still show the previous month right after navigation, and its header renders before the events do (a count taken too early returns a false 0 and leads to a duplicate); wait for the header plus a few seconds before counting events.
- To delete in the TimeTree UI: open the event, Menu, Delete, then click the confirmation Delete (a forced click is needed because an overlay intercepts it). Delete only by event id after reading its time.
- Google event ids accept only a-v and 0-9 (base32hex); the script rejects other keys before calling the API. Letters w-z, hyphens and underscores are invalid (a key built from a word like "gym" fails).
- `google_calendar_upsert.py --all-day [--end-date <last day>]` writes all-day and multi-day events; Google stores the end date as the day after the last day.
- `timetree_create_event.py` creates timed or single-day all-day events (`--all-day`), allows the same title on different dates, and aborts when the title already exists on that date. The details panel shows the date as `Dec 4 2026` for timed events and `Dec 4, 2026` for all-day ones; match both. Multi-day spans and edits of existing events are done by hand in the UI.
- Editing an existing TimeTree event (time, place, label): open it, Menu, Edit. Change the start time first and the end after it: changing the start can push the end date to the next day. Fix a wrong end date by opening the end-date field and clicking the day in the picker (its position changes between sessions, so look at a screenshot first), then re-read all four date and time inputs before Save.
- The dedicated browser can stop responding (navigation hangs, screenshots time out). Closing its last remaining page ends the browser. Recover by opening a new tab first and then closing the old one; if that fails, relaunch it with `start-calendar-browser.ps1` and reopen the calendar URL.
- A Google calendar named like a sync target is a separate calendar, not proof of sync.
- Do not attach a page `dialog` handler to the shared CDP page: after it fires once, every later call on that page fails with `No dialog is showing`. Run TimeTree writes from a standalone script without a handler, and after the first Save click confirm the form closed (`[data-test-id=event-form-submit-button]` gone) before a second click; the first click can only blur a field. A click on an existing event opens its details panel and typing then goes into the comment box; open `Create an event` first, then pick the date in its picker.
- Outlook (Graph) create through a connector: two observations stored a `start`/`end` sent as local wall time with `timeZone: Asia/Tokyo` (20:00 requested, 20:00 UTC saved, `originalStartTimeZone` UTC) and with the Windows name `Tokyo Standard Time` (10:30 requested, 10:30 UTC saved) as that same time in UTC, shifting the event by 9 hours; the Windows name is not a workaround. Always read back the saved start in the user's zone; if shifted, update with explicit UTC values converted from local time and recheck the neighbouring slot for conflicts.

## Shared Availability Sheets

- Rows are people; names may differ from the user's by one character. Confirm which row is the user's before writing.
- Treat a cell marked partially available with a stated limit (for example "after 18:00") as available only inside that limit and block just that window; note the original range in the notes.
- Register provisional holds with a leading `【仮】`, showAs tentative, no attendees and no location.
- Work-related holds go to the work calendar first; ask before copying them to personal calendars.

## Recurring Events

- Outlook (Graph): recurrence pattern `relativeMonthly` with `index: second` and `daysOfWeek: [monday]`, range `noEnd`; the series master carries the recurrence, instances show `null`.
- Google: `recurrence: ["RRULE:FREQ=MONTHLY;BYDAY=2MO"]` on the first occurrence; list with `singleEvents` to check the expansion.
- TimeTree: the Repeat menu offers `2nd Monday each month`; editing a series then asks `Edit this event only` or `Edit all repeating events`, so choose deliberately.
- None of them can skip holidays: write the skip rule in the body and tell the user.