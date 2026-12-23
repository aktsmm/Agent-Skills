# Educational Series and Assessment Gates

These are authoring/review contracts, not fields supported automatically by the
bundled short-video builder. Locate the project's parser, renderer and validators;
extend all affected stages and regression coverage before relying on new metadata.

## Freeze the Package

- For a new course, ask about the intended learner, promised outcome and watch-along or hands-on practice. For unresolved choices offer two or three concrete options, a reasoned recommendation and room for a different answer, combination or delegation. Preserve approved settings and ask only about changes in later episodes.
- Show the course map and why the first two or three lessons appear in that order. Record separately which passage to prototype first and why. When the slide design or delivery is undecided, compare the same opening and representative frame with consistent narration. Offer a worked diagram, a verified screenshot or an enlarged source excerpt according to what learners must see. If following an operation needs a recording, flag the capture required before promising a demo. Record the agreed look, voice, pace and lesson exceptions before the full render.
- When design or subtitle preferences are open, compare two or three layouts of the same slide and offer always-visible captions, viewer-toggleable subtitles, key terms only, none, or a custom combination. In the finished video, verify the chosen mode, text size and position with controls shown. A sidecar SRT requires a compatible player; test both on and off for switchable subtitles.
- Agree episode count, each episode's learning/funnel role, title/order, target
  duration, sources and the definition of upload-ready for the whole package.
  Distinguish a news hook, demand-test pilot and full course; one rendered pilot
  does not complete a series. Label an introductory hook separately when needed.
- Open the first lesson with the course map before any demo or story. Show the
  system, its value and how the topics connect.
  If the title and subtitle are read aloud, let them carry the agreed introduction. Avoid repeating it on the first content slide.
  Locate the takeaway on the map early. Sequence by what viewers can interpret.
  In later lessons, a brief demo can lead. Give a viewing cue, show the result,
  then immediately point to the relevant part of the map and preview the explanation.
  If a term blocks understanding, give its role and a small example first.
  Show the problem, principle and remedy together. Vary one condition
  to distinguish similar principles. Omit arithmetic unless it informs the
  decision or is the task. For calculations, try one changing row.
  When a different approach could prevent confusion, propose a sample slide
  and explain what it clarifies. Respect the agreed format and reuse map labels.
  Remove the setting and test what becomes unclear. Keep the facts needed
  to understand a cause, constraint, responsibility or consequence. Restate
  the rule. Supply prerequisites locally. Place practice and feedback where agreed.
  Keep the demonstrated result readable on the last slide through the final words, including any agreed sign-off.
- Match the audience and agreed depth. Reuse a heading, a label beside the operation or a stable term above changing actions when it helps orientation. Keep evidence visible. Check topic recognition mid-scene without sound or captions. Reconcile syllabus, UI and assessment wording.
- Choose a short explanation, a worked section or a shared primer for recurring concepts. Restore essential premises for independent viewing. Keep optional details in a glossary. Where required by the course or learning goal, show and say verified full names and abbreviations together with their role.
  Introduce each when needed, before the first task that depends on it. On a
  preview map, use plain roles for terms taught later. Explain names without
  invented expansions. For quizzes preview the task and rules only. Defer any
  revealing name, expansion or emphasis until the explanation. Clear clues
  before the question appears. Check the transition and last thinking frame.
- Set length for learning value, not ad inventory alone. Add material only for a
  new testable distinction, scenario or boundary that can change the learner's
  answer; give slides distinct functions rather than padding repeated narration.
- Before batch work, pilot the densest comparison and environment map when present, using real wording through the production renderer. Include question and answer cards when the video carries them. An explicitly requested early sample covers only the selected passage.

## Verify Applicability, Not Merely Citations

For each instructional claim, keep a dated source record of the product surface
(IDE/CLI/web), feature/mode, execution location, configuration/policy scope,
prerequisites and version/preview status. UI location does not establish where an
agent runs. Explain renames at first use; unqualified product/agent names can hide
materially different behavior.

- Classify slides by environment, shared principle or comparison. Make scope legible on every slide and on both sides of comparisons. Narrate scope changes.
- Review slides and narration in sequence. Flag shared examples that cover only one product after a comparison table. Check each product’s steps and result there, or an explicit gap or unknown. Allow unequal time and labeled product-specific detours.
- Check supported/unsupported/unknown per feature. Missing docs or one failed
  observation is not proof of non-support. Qualify unresolved contradictions.
- A capability is not necessarily a mutually exclusive mode. Separate policy
  applicability from technical availability and verify the actual target surface.
- In Japanese, say the established name (including loanwords) and explain its
  role plainly. Skip uncommon literal glosses. Show original spelling for lookup
  or official labels. Localize prompts and sample values, preserving identifiers
  and syntax. Verify exam language. Keep TTS readings separate from display text.
- Have the narrator explain the constraint that makes a step useful. At viewing
  size, trace one input through the operation to its result in rendered cells
  or adjacent slides. Show a safe sample in each form. For example, when an
  image must fit a Base64 text field, show the sender encoding image bytes
  (PNG prefix `89 50 4E 47 0D 0A`) into text (`iVBORw0K`). When a service
  returns a generated image as Base64, show the client decoding the text
  back to bytes. Label the actor, direction and any shortened excerpts.
  Keep matching IDs and baseline values in view. Replace repeated headings
  with missing evidence before reducing type.
  Qualifiers in unused script fields do not count.
- For a comparison, check that only the intended inputs changed and recompute
  both outcomes. Before revealing an applied task's answer, verify that the
  visible facts suffice to solve it. Test the promised decision on a fresh case
  and show the reason for rejecting all options if the task permits it.

## Quiz and Mock-Exam Contract

Distinguish assessment location from feedback timing. For a separate section quiz, keep each item, its feedback and review-lesson link in the quiz plan; review the evidence taught in the video. If both are used, distinguish in-video practice from the external scored items. Apply screen, hold and reveal checks below only to questions shown in the video. Set count, coverage and feedback timing for this course; for in-video questions also agree on thinking time. Skip quiz checks for ungraded lessons without questions.

| Gate | Required evidence |
|---|---|
| Unique assessment | One ordered question ID per question, no gaps/duplicates; each tests a distinct sub-concept; study-strategy questions do not count as subject-domain coverage |
| Fair choices | Answer-neutral heading, labels and spoken premise; plausible same-domain distractors; the defensible options match the stated single- or multiple-selection rule and required count |
| Answer consistency | Correct concept, letter, rationale and spoken explanation remain aligned after reordering; distribute correct positions without changing correctness |
| Visible question | Complete premise and all options remain readable while thinking; one question per screen, no merged questions |
| Full mock | All questions finish before any correct letter/option/reveal; review blocks appear afterward |
| Guided practice | Each answer follows its own question; title/framing discloses immediate answers; no contradictory grouped answer block |
| Thinking hold | Start the agreed interval once the final question cue ends and the whole question is readable. Prefer holding that frame. A separate thinking screen must retain the premise and options. Apply the wait once and use the same duration for any spoken or displayed instructions, countdown and QA. |

For a four-choice mock, use four equally weighted independent cards, not an
answer-emphasizing layout. Count questions/domain allocations and reconstruct the
answer key from current content, not a stale ledger. A layout/JSON PASS proves
neither assessment fairness nor product applicability.

## Independent Review

Have an independent reviewer inspect every instructional/quiz PNG at readable scale together with narration and
transitions. Record slide ID, visible/spoken scope, source/date, actual opened
image path and verdict/fix. Missing scope, answer leakage or unreadable choices
blocks render-ready approval. Inspect every in-video question and reveal in the final MP4. For separate quizzes verify the item, feedback and review destination in the authorized quiz preview, or mark preview unverified.
After fixes, reopen changed images plus affected neighbors and separately review
changed narration. Carry forward only hash-identical evidence; label fresh versus
carried-forward review instead of claiming a new full pass.
