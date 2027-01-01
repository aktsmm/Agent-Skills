# Writing the storyboard

The storyboard is the blueprint: when, what is on screen, what is said. The quality of the video is decided here. Show it to the user before building the HTML (if it is a checkpoint).

## Mixed scenes

Keep one timeline. Record **scene ID, learner task, view, source, spoken or elapsed cue, change, hold and check** in the project’s existing format. In a short insert use the parent’s timing and style. When the whole piece follows a recording or continuous motion, build the still comparisons here and keep the recording’s action times. Do not rebuild the whole lesson just to animate one passage.

| # | Scene and task | View, source and cue | Change, hold and check |
|---|---|---|---|
| 1 | Find two rows | Still table with fictional partial counts 2 and 4 | Highlight the factory key. Hold long enough to read both rows. |
| 2 | Follow grouping | Silent animation on “group by factory” | Move those rows together once. Hold the grouped state. No total yet. |
| 3 | Explain the sum | Return to a still at the next speech cue | Reveal 6. Can the viewer point to the contributing rows? |

For a timed handoff, get the insert's start, end, frame rate and local cue offsets from the approved edit. If speech exists, subtract the scene start from the measured speech times. Use empty narration and elapsed animation cues for an insert with an existing voice track. Keep labels, masks and caption clearance consistent across both cuts.

For example, to supply a 1920×1080, 30 fps silent insert, build that scene at the agreed dimensions. Render with `node "$S/scripts/render.mjs" mp4 "$W/group.html" --fps 30 --out "$W/group.mp4"` in a fresh folder. Check the result has exactly one video stream. Deliver the filename, scene ID, measured frames, cue offsets and the intended final hold. Count the hold once. If a clip runs long, refit it before assembly. When a short clip ends on a readable still, the editor can extend that state explicitly. Check the frame before the insert, the first motion, the settled state and the return in the final master.

## Motion that explains a decision

Write the initial state, the single changed condition and the resulting state
beside the spoken cue. Trace a route for data flow, expand a branch for hierarchy,
highlight matches for a filter, or align bars to a deadline.
Give peers equal weight. Separate an overview from a process if aligned rows
would imply a false correspondence. Keep comparison positions stable.
Mark each audible phrase onset, its target and the intended change or hold,
including the opening and recap. Follow the recorded words. Hold a group described
together. When one caption covers two actions, make the second highlight wait
for its phrase. If the renderer changes only at cue boundaries, split the cue
at that phrase. Tie every sign of one event to one state change (e.g. opening a
file and incrementing its read count). Keep a request distinct from execution.
If a refresh fails, show whether the previous value is still usable. Check that
the label, highlight and next action agree before, during and after the failure.
Check each handoff at normal speed and on adjacent exported frames. Log early,
stale or misplaced emphasis by time and target. Retest orientation and reading
time after edits. Caption sync alone cannot prove this.
Hold the whole comparison still when viewers need to scan it.
Numbering only one side can imply a term and its definition. Use that layout when
the second side really explains the first. Check the count again in the recap.
For numeric comparisons, diff the inputs and recompute derived values in both
states. Verify the intended invariant (e.g. scaling a vector preserves direction),
units and scale. Use a static comparison when motion adds no information.

Compare adjacent scenes and lessons. If a repeated zoom or icon chain hides
a distinction, try branching at a decision, tracing a request and reply, or
changing one field. Keep familiar landmarks.

For a worked example, try annotating the same document as you speak.
On a separate layer, draw an arrow from a short margin note to the starting
value or underline the words that justify the decision. Lift the pen between
lines. For a running count, start with equally styled entries and circle only
those reached so far. Keep dates and figures on illustrations editable and
check them against the source.

Anchor the input. If one line describes several actions, cue each to its verb.
Let viewers trace the input to the result. Reverse the path when tracing evidence back.
When explaining a function call, keep the caller identifiable as you enter
the function. Route arguments clear of unrelated variables. If the result is
assigned, show it at the call before it moves to the target. Match each spoken
operation to the active code and its effect. In `x = read()`, highlight `x`
as it receives the value. Highlight `print(x)` only for display. When tracing
back, keep the original call count and side effects intact.
If a helper hides a decisive branch, show its condition and effect (e.g. a cache
hit skips a fetch). Distinguish an illustrated step from an executed line.
For comparisons, keep shared inputs across both cases. Mark independent runs
before values reset so a fresh count cannot look like lost data. For test results,
pair differences with coverage. Two checks with no differences, a partial run
and a skipped run need distinct labels. Leave untested results unknown.

Compare short clips at
phone size with identical audio, timing and caption placement. When testing density,
include a type-only change to see whether the new layout adds useful evidence.
Remove redundant labels before shrinking evidence. Time the readable view
from the last essential detail settling until the next move. At normal speed,
can viewers trace the change and read the result? Simplify, settle earlier or
extend the hold if needed. Recheck the final cut after fitting speech.
For technical lessons, use a stable heading or nearby label when the topic would be lost. Keep controls visible. For exams match syllabus, UI and quiz wording. Check orientation midway without sound or captions. For a demo preserve the action and result, even when a persistent label would obscure them.
Check the diagram, speech and captions just before a question. If they solve the same
case, leave the result as “?” or teach with another example. Clear revealing
labels, colors and chapter links before the question’s first frame. Keep the
givens visible after the setup caption clears. Check the last thinking frame and reveal.
Carry IDs, order and baseline values through cuts and zooms. Trace arrows from
the specific changed row or code line to its result. If two labels point to the same object, try sharing one marker until the action creates a new object.
Keep choices neutral and stationary. Start the agreed thinking time once all
choices are visible and the last question cue has finished. In the final MP4,
match any spoken or displayed wait to the interval until the first audible
or visible answer clue (or the next task for deferred feedback). On reveal, show why
the result follows, including the effect of a plausible wrong choice. Inspect
onset, midpoint and landing at phone size for obscured labels or premature
answers. Match counts in titles, speech and graphics. Scrub suspect moves
frame by frame. If a label doubles, keep it still and move a marker. Delay
counts and verdicts until the visible items support them, even mid-animation.
Reveal a total only when the bar reaches the tick. If the caption already states the final ratio, hold the values steady and animate a pointer, or delay the spoken result and its caption together until the bars settle.
Use a neutral pending state if needed. Watch at normal speed too. A warning
color must wait for the fault, and a blocked action must never look completed.
At phone width with captions, trace a row or code line to its result.
If needed, enlarge the excerpt, highlight it on cue or shrink the avatar.
Replay at normal speed.

## Principles

For a certification demo, name the product and the decision learners will practice. Follow the feature from request to output and show what a person checks independently. If the example takes over, return to the control, change or result. For delegated work, try pairing the completion message with a diff or run log. Consider a sequence that exposes a plausible mistake, such as saving a lower score after a record and reopening the game. If the screen cannot distinguish the outcomes, inspect a test or diff. Label staged responses and hypothetical failures separately from live results. Use a diagram if controls add no evidence. For abstract principles, try varying one assumption on the same task. Show whose outcome changes, how the output affects them and which causes remain unproven. A second case can reopen that decision.

- **Follow the agreed opening**, including title or agenda (`hearing-plan.md`). In each lesson or demo, show the topic and learning goal on the first frame and say both in the first sentence if narrated. For comparisons, name the alternatives. A result can do this without a title slide. Explain why listed features matter. Use a case only when it clarifies the goal. Keep names visible and pair each with its role before showing interactions.
- Close a concept lesson with one takeaway about meaning, purpose and use. For a comparison, return to the opening decision after the answer and show what distinguishes the alternatives. Feedback can share the final shot. Hold the evidence through sign-off and check it reads on mute. Play adjacent endings to catch repetition.
- Build the explanation through diagrams, flows, comparisons, timelines or charts. Use motion to show one relationship at a time. Keep one idea per screen.
- For product comparisons, show the same task side by side or in adjacent shots. Show each product’s steps and result even after a summary table. Follow the item by name or record key across cuts. Panels can swap sides and similar screens can show unrelated records. Label separate examples, unique steps, verified gaps and unknowns. Timing may vary.
- **Spatial & camera direction (3D / Hybrid mode)**: decide in each 3D scene's `Motion` line (a) the spatial metaphor (layered plates, hub-and-spoke nodes, curved packet flow), (b) a hold or a camera move timed to the action or speech (`camDolly` from wide overview to active node, `camOrbit`, or `camTiltUp`), and (c) which labels/icons stay in the crisp 2D HUD (`st.project`). Switch to a flat 2D scene whenever dense tables, exact numbers, or real screenshots must be read (`references/threejs-guide.md`).
- Provide local context for independent viewing. For a sequenced lesson or insert, respect the agreed entry and exit. Close on what was actually shown and what remains unverified. Avoid promising unperformed work.
- Time by the operation and by what viewers must read. For spoken cuts replace rough estimates with measured delivery and pauses. For other cuts use explicit scene durations. Split at meaningful transitions. For a narrated comparison, try letting the first value settle before revealing the second. After a question, consider holding the neutral view until the viewer can think, then showing the outcome just before explaining it. Check that neither the animation nor the caption gives the answer away early. Never pad to meet a target.
- **Match the reference** if the user supplied one.
- **No facts beyond the source.** Mark invented illustrations "(example)". Keep dates for figures in the storyboard notes (on screen, at most one closing "as of <date>" line). Product/feature claims need an official-documentation URL under Sources; preview/beta features get a "preview" caption.
- Include real icons when recognition matters. Follow `icons.md` for sourcing. Use a clear text label when icons would add clutter or cannot be cleared.
- **Name the product in full.** Use its official full name at first mention and keep the distinguishing part afterwards ("SRE agent", not "the agent"); never shorten to a generic noun other products share. Apply it to narration, captions, section labels and subtitles. Ask the user for the localized official name if unsure.
- **Attribute to the owner, not the document site.** Narrate "Microsoft recommends ..." rather than "the docs site says ..."; the document title and URL go under Sources. Show an on-screen source line only when the user asks for one.
- **Numbers on screen** come from the HTML data. Check the rendered labels against speech, including left/right after layout changes. If rounding obscures a total, rank or cutoff, show more precision or mark approximations. Decide using unrounded values.
- **Match the view to the question.** Use icons to track entities, cleared photos to identify models or historical devices and a reference-checked cutaway for hidden parts. Flag scale distortion on screen. Disclose generated views in the agreed credits or description when allowed. Label them in frame when required or easily mistaken for evidence.
- **Trace the change.** Name the obstacle. Show a small, safe sample on each arrow. A request can carry an ID while the reply carries the data it selects. Check that image margins leave labels visible.
- Locate controls in a sanitized editor or public page with navigation. A screenshot establishes location. Show a tested result or label the expected outcome.
- **Capture the labels learners will see.** For demos, prefer a local capture in the learners’ language when the version and task allow. Prefer matching official pages for citations. Check the first image’s menus and target control. If they differ from the plan, try checking launch flags and language packs in the capture profile. For unavailable translations or deliberate original labels, keep the image intact and explain the label beside it.
- For a live workflow, consider following one run in the target interface from selection and submission through progress to output. Trim idle time, preserving meaningful prompts. Name the app and control before the first action and at switches. Label changes of run. When a feature spans clients, distinguish setup, use and execution. Verify other routes and their prerequisites before claiming exclusivity.
- For narrated actions, try holding the same crop across the input and visible response. In the final cut, compare the spoken verb, action and first frame showing the effect at normal speed. If “the value changed” plays over the old value, retime the reveal or rephrase the cue. Caption sync alone misses this.
- **Zoom for a reason.** Push in (`zoomFrame`, `engine-guide.md`) on the spoken or active detail with a highlight chip or card beside it. Hold prompts, results and tables still for at least their reading time. Move again only for a new action or point. If a wide frame still holds a tiny image, try growing its height too. Compare visible image and target sizes before and after the move. Nonessential background can sit under captions if the action stays clear. Try a shot with no optional note. At zoom onset, midway and on return, check for empty boxes, stray `undefined`, missing labels and caption overlap.
- **Define a term where it first appears.** In narrated teaching, name each essential feature or concept aloud and explain its role in one line. Pair the spoken name with its written form, e.g. 「セルフアテンション」 with Self-Attention. For beginner and glossary lessons, pull target abbreviations from the objectives, headings and diagrams, even in a recut. At first explanation in each lesson, show the verified original full name, short form and local equivalent together. Say both forms once if narrated. Highlight the words that explain the difference as you say them, e.g. **Large** Language Model (LLM) vs **Small** Language Model (SLM). Check each introduction on screen and by ear in the final cut. A translation and spoken initials alone miss the expansion. A long expansion can follow the opening sentence at the first explanation, before the case. Preview later concepts by role. For quizzes, keep the task visible and defer the takeaway and any answer clues until the reveal. Preserve exact UI or official labels and avoid invented shorthand.
- **Use the term in action.** Pair the local term practitioners use with a plain explanation. Name the concept again as learners apply it or revisit the result. Cue the matching diagram element or exact identifier as the name is spoken. Compare diagram, voice and captions at the decision. If a translation or analogy hides the distinction, restore the specific names. For example, separate “task” and “job” if both became “work”. When two controls are easy to confuse (for example access level vs run mode), say once that they are separate axes and never explain one in the other's words. If a demo's "match" relies on a trace the test setup itself left (an injected fault that appears in an audit log), say so on screen.
- **Check the link between concept and implementation.** When product choice matters, show a verified example beside the concept or in the diagram. Check the input and result against that specific feature. Keep legacy status visible with its name. Clear stale labels and diagram text at transitions, including quiz entry. Test both a standalone excerpt and a silent frame.
- **Distinguish demo scope from product limits.** Writing "it does not change VMs or file tickets" reads like a product limitation when it was only the demo's chosen guardrail. Frame it as "this demo stops at analysis and reporting; with scoped permissions or runbooks you can extend it to guided remediation."
- **Mechanics need an official source.** For how something works (when it updates, which actions need approval, whether it is real-time), confirm the vendor's description before writing the line. If the docs are silent (for example an update frequency), do not state it; say what was observed, or present a documented-but-untested option as "one way to do it".
- **Choose what the learner needs to notice.** For a glossary, introduce each term by kind and purpose. Show how the parts relate before following one case. Check that the diagram still explains the terms without the story. If practice is planned, test the distinction in a fresh example. A story, result or map may suit other goals. Give takeaways early unless the answer is deferred. Before a dense demo, explain unfamiliar terms. Point out the result and try replaying the key step. Show problem, principle and remedy together. Vary one fact to contrast remedies or show what a familiar word means as a technical setting. Carry the same example through the diagram, values and formula. When reusing a calculation, label what stays fixed and which items contribute to the total. Cut side calculations and plot details unless they teach the task or clarify a cause, constraint, responsibility or consequence. For transfer practice, try the rule in another setting.
- **Demos of an AI or automation result**: show input -> what it did -> result, then close with an answer check (what was really injected or true vs what the tool reported; which parts matched, which a person still verifies). Check the same artifact that is shown on screen; if the verified one differs (another format or run), verify the shown one or say which was checked. When the tool itself says "unconfirmed", write "narrowed down", not "identified"; say what the tool was or was not given only if the owner confirmed it.
- Keep conditions that affect interpretation with the claim, including sample size when relevant. Retain details in notes. Never overstate a limited observation.
- **Frame limits as the next step.** Write "specify X / give Y / scope Z and it works" instead of "failed", "was not checked", "was reverted" or "remained". Do this only for a remedy that was observed; show an untested remedy as "one way to do it" without claiming its effect. Rewording never adds a success: keep the evidence for each reworded line in the storyboard notes.

- **Timeless wording.** Dates and "last time / this time" make a video look stale. In narration, captions and on-screen contrasts, compare conditions (the setting, scope or instruction that differs) instead of test days; keep dates in the storyboard notes. A real screenshot's own timestamp stays, and "last time" is fine when it refers to something the product remembers. Search for date and "last/this time" wording as part of the stray-wording check.
- **Figures that disagree across sources.** Before building a comparison, find why they differ (what each counts: unit, scope, state, time of reading) from the evidence. Show "what each one counts" and how to choose or specify it, not a bar chart of mismatching totals that makes the viewer wonder which is right. Never stack raw figures from different scopes (e.g. a full end-to-end run vs a single-step synthetic test) on adjacent cards — viewers read the smaller step-only number as cheaper overall; state the billing unit explicitly (such as per agent/run, not per VM) and show the single-step comparison as a ratio or input-size contrast. Claim "they match" only for a case that was verified; if the cause is only inferred, say so in the storyboard notes and ask for a verification before the video claims it.

## Fix the meaning of colors

Keep color roles stable (e.g. green for gains, red only for danger). Compare palettes on identical frames, including neutral choices and recaps. Check fixed text separately from changing backgrounds.

## Template

```markdown
# {Title} storyboard v0.1

## 0. Premise
- Goal: (who, what to convey, what they should think afterwards)
- Audience:
- Target length: (e.g. 2:30) / 16:9 (1920x1080)
- Source: (files, URLs, dates)
- Reference: (if any)

## 1. Look and rules
- Color meaning:
- Text, captions and optional labels in the agreed positions, legible on the target device
- Avoid: feature lists, unsupported numbers, exaggeration, speculation about people

## 2. Scenes

### Scene 1: {title} (about {s} s)
- Optional label: (purpose, placement and visibility during questions)
- Screen: (what is where and how it moves; which action or line triggers what)
- Captions: "..." (sub: "...")
- Narration:
  1. "..."
  2. "..."
- Motion: (fade-in, line draws, highlight frame, ...)

### Scene 2: ...

## 3. Readings (for TTS)
| Written | Spoken |
|---|---|

## 4. Sources
| # | Source | URL / date |
```

## Several episodes

Separate course position from lesson content. For reorderable lessons, use topics instead of episode numbers or adjacent-lesson cues in visuals, speech, captions and chapters. Keep the topic visible beside changing scene headings. Compare adjacent openings on mute. If a generic icon hides the distinction, sketch the relationship taught, such as one row matching two. Check each finished lesson without player titles. Can you identify the topic and goal from the first frame on mute without captions, and from the first sentence by ear? Recheck the topic midway and at the close. Keep map layouts stable, highlight each branch as taught and revisit it with evidence. Keep clips standalone, restore omitted setup in full lessons and supply premises for callbacks. Show terms with their evidence.

For assessments, preview only tasks and rules. From question to reveal, hide clues such as labels or map highlights that give away the answer. Restore them with feedback. Leave reviewable evidence for external tests. Check the final frame, speech and audio tail together. Suggest a pilot for untested designs. Reuse approved HTML or proceed within delegated batch scope without asking again. Honor review stops and resolve out-of-scope changes before reuse. End samples at the agreed cut.
