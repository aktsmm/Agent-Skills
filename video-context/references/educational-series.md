# Educational Series and Assessment Gates

These are authoring/review contracts, not fields supported automatically by the
bundled short-video builder. Locate the project's parser, renderer and validators;
extend all affected stages and regression coverage before relying on new metadata.

## Freeze the Package

- Agree episode count, each episode's learning/funnel role, title/order, target
  duration, sources and the definition of upload-ready for the whole package.
  Distinguish a news hook, demand-test pilot and full course; one rendered pilot
  does not complete a series. Label an introductory hook separately when needed.
- Map the system, its value and how the topics connect in the first lesson.
  Open each teaching episode with its topic and one takeaway. Highlight the
  relevant relationship and reuse its labels in the example. A callback may
  supply context if all necessary facts are on hand. For quizzes give the task
  and rules without revealing the answer.
- Set length for learning value, not ad inventory alone. Add material only for a
  new testable distinction, scenario or boundary that can change the learner's
  answer; give slides distinct functions rather than padding repeated narration.
- Pilot the densest comparison, environment map, question premise and answer
  card using real wording through the production renderer before batch work.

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
- At viewing size, trace one input through the operation to its result in
  rendered cells or adjacent slides. Keep matching IDs and baseline values in
  view. Replace repeated headings with missing evidence before reducing type.
  Qualifiers in unused script fields do not count.
- For a comparison, check that only the intended inputs changed and recompute
  both outcomes. Before revealing an applied task's answer, verify that the
  visible facts suffice to solve it. Test the promised decision on a fresh case
  and show the reason for rejecting all options if the task permits it.

## Quiz and Mock-Exam Contract

Agree question count, domain coverage, thinking duration and answer-reveal mode.
Do not hardcode a previous course's question count or domain percentages.

| Gate | Required evidence |
|---|---|
| Unique assessment | One ordered question ID per question, no gaps/duplicates; each tests a distinct sub-concept; study-strategy questions do not count as subject-domain coverage |
| Fair choices | Answer-neutral heading, labels and spoken premise; plausible same-domain distractors; exactly one defensible answer under stated prerequisites |
| Answer consistency | Correct concept, letter, rationale and spoken explanation remain aligned after reordering; distribute correct positions without changing correctness |
| Visible question | Complete premise and all options remain readable while thinking; one question per screen, no merged questions |
| Full mock | All questions finish before any correct letter/option/reveal; review blocks appear afterward |
| Guided practice | Each answer follows its own question; title/framing discloses immediate answers; no contradictory grouped answer block |
| Thinking hold | Prefer a hold on the existing question; if a separate thinking screen is used, retain the premise/options. Never insert both for a configured hold |

For a four-choice mock, use four equally weighted independent cards, not an
answer-emphasizing layout. Count questions/domain allocations and reconstruct the
answer key from current content, not a stale ledger. A layout/JSON PASS proves
neither assessment fairness nor product applicability.

## Independent Review

Have an independent reviewer inspect every instructional/quiz PNG at readable scale together with narration and
transitions. Record slide ID, visible/spoken scope, source/date, actual opened
image path and verdict/fix. Missing scope, answer leakage or unreadable choices
blocks render-ready approval. Inspect every question/reveal in the final MP4 too.
After fixes, reopen changed images plus affected neighbors and separately review
changed narration. Carry forward only hash-identical evidence; label fresh versus
carried-forward review instead of claiming a new full pass.
