# Project Thread Rules

A project thread is a topic that runs across many meeting cycles inside one customer workspace: a support case, an incident investigation, a migration, a PoC. `meeting-notes/` records a single meeting and `next-actions/` covers the gap to the next one, so neither can hold a topic that stays open for months.

## Split Checklist

Required:

- The topic spans multiple meeting cycles.

Plus at least one:

- It already has three or more files. Count what exists now; do not split on a forecast.
- It accumulates its own evidence: logs, packet captures, vendor or support replies, an external case ID.
- Its owners differ from the people who normally attend the recurring meeting, for example a vendor support team or a different customer department.

If the required condition fails, keep it in the meeting note. If only the required condition holds, use `next-actions/ongoing/`. Do not split a one-off question answered in one meeting, work that fits the next meeting's homework folder, or a topic that merely sounds like a project: an empty thread misleads readers into assuming the folder holds current state.

## Naming

- `pj_{topic}/`, `{topic}` in kebab-case (`pj_dns-resolution-case`). No date prefix.
- Do not put an external case ID in the folder name (IDs change owners and formats); record it in `README.md`.

## Layout

```text
pj_{topic}/
  README.md                      <- current state, timeline, open actions
  YYYYMMDD_{subject}.md          <- meeting record, analysis, or deliverable, in date order
  _evidence/                     <- optional: raw logs, captures, vendor replies as received
```

Keep raw evidence unedited under `_evidence/`, interpretation in the dated files, and no nested meeting-notes structure.

## README Required Sections

| Section       | Content                                                                         |
| ------------- | ------------------------------------------------------------------------------- |
| Overview      | What the topic is, in two or three lines                                        |
| External IDs  | Support case, ticket, or change request numbers, with the owning vendor or team |
| Current state | One line: the status and **who holds the ball right now**                       |
| Timeline      | Date, event, outcome. Newest entry last so the file appends cleanly             |
| Open actions  | Item, owner, due date, status                                                   |
| Related files | Links to the dated files and to the meeting notes that reference this thread    |

The current-state line is the point of the folder. If a reader has to reconstruct the status from the timeline, the README has failed. Include the verification date; if the formal status is not explicitly confirmed, record the last confirmed action and mark the formal status unconfirmed instead of carrying forward a stale `Open`, owner, or waiting party.

## Single Source of Truth

- The thread folder owns status and history. Meeting notes link to the thread and do not restate its status.
- When the topic comes up in a meeting, record the meeting-specific decision in the meeting note and append the outcome to the thread timeline. Do not copy the thread's analysis into the meeting note.
- The reverse also holds: do not copy meeting logistics, attendees, or unrelated agenda items into the thread.

## Migration

Move an existing topic into a thread when either trigger fires: the topic has been appended to the same meeting note across three or more meetings, or its section in that note is longer than all the other sections combined.

1. Create `pj_{topic}/` and write `README.md` first, so the current state is captured before anything moves.
2. Search the workspace for inbound references to the files being moved. Relative links, prompts, and scripts all break silently.
3. Move the files, then repair the links found in step 2 and re-check them.
4. Leave a one-line pointer in the original meeting note instead of deleting the mention.

## Closing a Thread

- Close when the underlying case is resolved, the work is cut over, or the topic is dropped. No open actions and no timeline entry for two meeting cycles makes it a closure candidate: raise it instead of letting it sit.
- On closure, put the outcome and closing date in the `README.md` current-state line and set every open action to `done` or `dropped`.
- Keep the folder in place (move under `_archive/` only once active threads become hard to scan, repairing inbound links). If the topic reopens, reuse the original folder; a second thread splits the history.

## Done Criteria

`README.md` exists and its current-state line names the current owner; every dated file is reachable from it; no later meeting note restates thread status; inbound links resolve after a migration; a closed thread states outcome and closing date with no open action.
