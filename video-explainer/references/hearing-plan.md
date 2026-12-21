# Brief and production plan (Step 1)

When asked for a video, do not start building. Do **a short brief -> a production plan -> the user's OK**, then the storyboard. This prevents rework.

## 1. Read first (before asking)

Fill in everything the request, attachments and conversation already answer. Do not ask about those.

| Item | Where to look |
|---|---|
| Source | attached/linked files, pasted text, "about X" topic |
| Pattern | Use C for a supplied or feasible new recording/screenshot, B for a recurring brief, A for a source-led explanation. A lesson can combine evidence scene by scene. |
| Audience / goal | "for executives", "for customers", "internal training", "for social" |
| Length | "about 3 minutes", "short", "one minute" |
| Voice / language | "male voice", "no narration", "in English", "Japanese version" |
| Reference | "like this video" (attached video/HTML) |

Skim the source for size and structure (used to propose length and episode count).

## 2. The brief (one round, multiple choice)

Use the agent's question tool (multiple choice with a recommended default first). Ask the open items by importance, **max 4 questions in one round**. If there is no question tool, send one short numbered message with defaults and accept "defaults are fine".

When the course look or use of real screens is open, offer two or three treatments of one passage. For each, say what viewers see and learn, what capture is available or needs verification, and why you recommend it. Invite a different idea, a combination or delegation. For example, use a real run for the action and its result, a cropped screenshot for a control, an enlarged official paragraph for an exact rule, or motion to explain why two results differ. Name the shots and their place in the lesson; a screenshot count alone cannot specify them. Label a simulated operation as an illustration.

For a course, use the agreed section, lesson goal and assessment location to choose the representative shot. In a structure-first brief, describe the opening and sample until the outline is settled. If an early sample is requested to decide the structure, produce only that passage. Hold script, voice and pace constant: use a still for layout or a clip for timing. Carry approved or delegated settings and lesson exceptions into later episodes.

Ask two distinct questions when the answers are open. **Which look fits?** Show the same content in two or three layouts, e.g. a light editorial spread, a dark workbench or a document with margin notes, plus a custom or combined direction. **How should viewers read the narration?** Offer always-visible captions, player-toggleable captions, key terms only, or none; accept combinations and free text. For visible text, compare size, line breaks and position on the target screen with player controls shown. Identify the caption file/player needed for switchable text and verify playback before claiming it works.

| Order | Question | Options (first = recommended default) |
|---|---|---|
| 1 | Who is the audience? | Executives / decision makers; practitioners; general public; internal team; learners |
| 2 | Length and count? | One video, 2-3 min; short (<= 1 min); one video, ~5 min; series of several |
| 3 | Visual mode & FX tier? | **2D diagram** (clean & fastest, default); **Hybrid** (3D Three.js key scenes + 2D detail); **3D motion** (Three.js throughout). When 3D/Hybrid is chosen, pick look (**Dark Neon** or **Clean Studio**) and FX tier (**`standard`** fast default, or **`rich`** with bloom, Fresnel rim & space dust; `--draft` auto-skips heavy FX) |
| 4 | Voice and music? | Pick from backends available in this environment (`edge` free default, `openai`, `azure` incl. DragonHD, `voicevox` local) + BGM (`pop` default, `pad` calm, `tech` driving, voice only, or silent) |
| 4b | Speaking pace? | Reuse the agreed project pace. Offer standard playback for new Japanese narration (1.0x = raw voice ×1.1) and ask if the listener prefers a different pace. Other languages default to raw ×0.88. Record thinking pauses in seconds. |
| 5 | Where will it be used? | Public / customer-facing (no confidential data); internal only |
| 6 | Language? | Same as the request; English; Japanese; both |
| 7 | Must include / avoid? | Nothing special; free text |
| * | **Where should I pause for your approval?** (after the plan) | Storyboard only, then build to MP4 (recommended); storyboard and motion preview; no pauses; motion preview only |
| ** | **How should the video open?** (tailored suggestions + title card / agenda; see below) | 3-4 openings written for this topic, recommended first; title card / agenda: title card only; title card + agenda; neither |

- Group related choices into up to four short prompts. Include open decisions about the opening and checkpoints alongside the course or scene choices they affect. Reuse the opening fixed by the request, series brief, storyboard or reference.
- **Forks come first.** If the request can reasonably go two ways (self-contained video vs a series with "next" teasers, real recordings vs illustrated screens, how much of a real environment to mask, which of two claims to lead with), ask it in this round instead of picking one and fixing it later; put forks ahead of the generic items 1-7. Recommended default for the first: each video stands alone (see `storyboard.md`).
- **Caveat placement** (a fork for videos built from observations): none in the video, with counts and conditions kept in the storyboard notes and the report (recommended); once in the closing line; or per claim.
- **Several videos in one set** (series, deck inserts): before building, list each video with its placement (linked from the deck / shared afterwards), length, overlap and which version it supersedes; compare the total with the time available, merge overlapping ones and ask the owner once.
- Items 5-7 can be defaulted from context; list them in the plan under "defaults used" (default: public-safe, language of the request, nothing special).
- After the first round, draft the plan from answered or explicitly delegated choices. Mark any material choice still open for the plan review; settle it before producing the affected segment.
- If there is no source at all, also ask what the topic/material is. Without an answer, stop; do not guess.

### Opening style (suggest, never default to a question)

Keep a course's first map fixed when comparing options for that opening. Do not open every video with a question to the viewer, and do not offer a fixed menu. Read the source and propose 3-4 openings that fit **this** topic, one recommended first, each with a one-line sample of the actual opening written for it. Invent options when they suit the material; the list below is only inspiration:

- Question: the viewer's situation or doubt
- Title + summary: the video title and what it will cover ("This video explains A, B and C")
- Conclusion first: the answer or takeaway, then why
- News / fact first: the headline, date or key number
- Scenario: a short case where a constraint, perspective or consequence helps explain the choice
- Result first: the finished result or demo, then how
- Others that fit (a striking number, a before/after, a quote from the source)

Compare ways to teach the same point, including the route from opening to explanation. If a stronger option emerges, show the first frame or line, what it clarifies and what it costs. For instance, show a delay and replay a timeline if viewers can spot the wait. If they cannot yet read the timeline, label the start and finish on one request first. Mix approaches by section. Preserve agreed constraints and review points.

Open the first lesson with the course map before a demo or story. Show the subject, audience, promise and learning path. For a later demo-led lesson, name one thing to watch, show the result, then immediately zoom into its place on the map and preview how the lesson will explain it. Show the action viewers will practise. For code, locate the operation in the input-to-output flow. Close on the demonstrated result. If assessment is a separate section quiz, identify the evidence scene for review and leave the scored question and reveal in the quiz. If both are requested, distinguish any in-video practice from the separate graded item. For an in-video assessment, preview only its task and rules. Reports can open with a summary, news with a fact and recordings with a result. Respect a preference against question openings.

Ask the **opening structure** in the same round, as a second part of this question: a title card (cover) at the start, an agenda (table of contents) scene after it, both, or neither. Recommend by length and type: short or single-topic videos -> neither or title card only; multi-section reports -> title card + agenda. Record the choices under "defaults used" and apply them to scene 1 of the outline and storyboard.

### Skip the brief when

- The user says "just do it", "no questions", "decide for me".
- A storyboard or production brief is already supplied (only voice/BGM left to decide).
- The request is a fix to an existing video ("change scene 3").

Still show a short plan and get OK (except for fixes to an existing video). If there is no source or topic, always ask what to make.

## 3. The production plan

Write `{slug}_plan.md` from the template, summarize it in chat, and ask whether to proceed.

- Outline only (scene titles and purposes). Narration lines come with the storyboard.
- For long/large material propose "build episode 1 (or the first minute) first".
- Include time estimates.

### Template

```markdown
# {Video title (working)} production plan

## 1. Purpose
- Audience:
- What viewers should understand afterwards: (1-3 points)
- Where it will be used:

## 2. Specification
| Item | Content |
|---|---|
| Pattern | A: from material / B: with production brief / C: from demo recordings |
| Visual mode, look & FX | 2D diagram (default) / Hybrid (3D key scenes + 2D detail) / 3D motion — Look (if 3D): Dark Neon or Clean Studio; FX: `standard` (fast default) or `rich` (bloom & particles) |
| Count and length | e.g. 1 video, ~2:30 (about 6 scenes) |
| Source | file names / URLs (versions, dates) |
| Tone | e.g. calm and professional; color meaning: green = company, orange = decline |
| Language and voice | e.g. Japanese, `ja-JP-NanamiNeural` (`edge`), or `ja-JP-Masaru:DragonHDLatestNeural` (`azure`) |
| Speaking pace | Record the approved raw-voice multiplier and a separate playback rate of 1.0x for the finished audio. Keep whole lines. |
| Design and captions | Chosen layout or reference, caption mode and appearance, representative shot, and the evidence that must stay visible |
| BGM | synthesized `pop` BGM, ducked under the voice (no rights issues) |
| Quality | Full HD 1920x1080, 24 fps default (15 fps `--draft` for quick motion preview; 30 fps optional) |
| Logos / icons | user set > web (license recorded) > line icons |
| Visibility | public-safe / internal |

## 3. Outline (draft)
| # | Scene | Purpose | Approx. |
|---|---|---|---|
| 1 | Opening ({agreed opening; title card / agenda if chosen}) | e.g. title + what this video covers | 15 s |

## 4. Process and checkpoints
- Deliverable and stopping point: plan only / specified sample / full narrated MP4
- Pause for approval at: (e.g. storyboard only; then straight to MP4)
1. Storyboard  2. HTML animation + motion preview  3. Narration + BGM, final MP4

## 5. Estimates
- Narration: N lines, one TTS call each (backend); durations are estimated at the chosen pace
- Rendering time: about 1.3-2x the video length
- Note: real narration often changes total length by 10-20% versus the estimate

## 6. Defaults used / open points
- Defaults used:
- Not in the source (so not included):

## 7. Deliverables and file names
- List only the commissioned outputs. For a full video: `{Title}_YYYYMMDD.mp4`, `.srt`, editable `.html`, contact sheet `.png`, storyboard, plan
- Final screen: "Information as of {date}"
```

## 4. After approval

- For commissioned production, proceed to the storyboard and stop at the agreed sample or full cut. Pause only at the agreed checkpoints; elsewhere give a short update and continue.
- If the user asks for changes, update the plan and confirm once more.
- Audience, tone, length, voice and visibility chosen here apply to storyboard, HTML and narration. Update the plan before deviating.
