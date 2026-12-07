# Storyboard (step 1)

The storyboard decides **what each scene says and how it moves** before any HTML is written.
Write it in Markdown in `working/<deck>/storyboard.md` and show it to the user in a short summary.

## 1. Frame the talk first (3 lines)

- **Audience & setting** — e.g. community meetup breakout, 20 min, mostly engineers.
- **One-sentence message** — what the audience should remember.
- **Arc** — hook → problem/change → points (3–5) → so-what / call to action.

If the user gave an outline (e.g. ①〜④), keep their order and wording; do not invent extra points.

## 2. One scene = one slide = one idea

| # | Scene title | Message (1 line) | On-screen elements | Motion (in order) | Morph pair to next | Speaker note |
|---|---|---|---|---|---|---|

Rules:
- **Moving elements per scene follow the step-0 motion amount** (控えめ ≤ 2 / 標準 ≤ 3 / 派手め ≤ 4).
  More motion reads as noise.
- **Text on screen is short**: title ≤ 20 全角 chars, bullets ≤ 25. Details go to speaker notes.
- **Motion has a meaning**: entrance = "new idea", motion path = "flow / change of state",
  zoom = "emphasis / number", wipe = "list building up". Write the meaning in the Motion column.
- **Name the continuous objects.** Anything that stays on screen across scenes (title, accent bar,
  background wave, a key icon) gets a stable name — in the pptx these become `!!name` so Morph
  pairs them. Mark them in "Morph pair to next".
- **Mark non-native ideas early** (number count-up, blur, particle, 3D). They will be replaced by
  the nearest PowerPoint effect in step 4 — note the intended substitute now.

## 3. Rhythm

- Open with an auto-playing scene (no click needed): background loop + title float-in.
- Alternate dense and airy scenes; put the "big number" or "versus" moment near the end.
- Close with one takeaway scene and (if any) a sources scene — every source carries a clickable URL.

## 4. Check before moving on

- [ ] Every scene has exactly one message
- [ ] Every motion has a stated meaning
- [ ] Continuous objects are named
- [ ] Non-native effects are flagged with a substitute
- [ ] Facts that need a source have one (URL), or are marked as the speaker's opinion
