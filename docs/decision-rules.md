# Decision rules and follow-up controls

Written 2026-10-25 00:37 IST, before any model call in this study.

## Question
On small, scoreable versions of my real recurring newsletter work, is Google's free open model
Gemma 4 31B (`gemma-4-31b-it`, free Gemini API) good enough to rely on, compared with two OpenAI
frontier models run through the Codex CLI (GPT-6 Astra, GPT-5.6 Sol)?

## Models
- Gemma 4 31B (`gemma-4-31b-it`), free API tier, temperature 0.2, thinking "minimal". Cost $0.
- GPT-6 Astra and GPT-5.6 Sol via `codex exec` (plan-included, no per-token bill), read-only sandbox,
  empty scratch directory, prompt says "do not run tools". Their default reasoning settings.

## Tasks (5 categories, 5-6 items each, all with deterministic ground truth)
1. **Post QC (claims vs numbers):** 5 finished posts. In the summary at the top, I planted one wrong
   number in 4 of them (the correct value appears later in the same post); 1 post is unchanged.
   Score: planted errors found (recall, n=4) and number of flags on the clean post / unplanted flags.
2. **Leak detection:** 5 paragraphs from posts with 13 planted leaks (fake internal experiment IDs and raw local
   file paths). Score: recall over planted strings; precision over everything flagged.
3. **Structured JSON extraction:** 5 posts -> strict JSON (exact keys/types). Score: schema validity
   (whole output and per item) and field accuracy (title, section headings in order, image-marker
   count, first bold span containing a digit (<=40 chars), has-source-code-section).
4. **Small coding:** 5 Python functions with hidden unit tests. Score: pass@1 per function (all tests).
5. **Long context:** 6 published posts concatenated (~10k words); 6 questions whose answer is one
   number stated deep inside. Score: exact-match accuracy (numeric tolerance 0.01).

Every model gets the same prompt per category: all items of that category in one call ("batched"),
so the comparison is apples to apples. Gemma, being free, is run 3 times per category to measure
run-to-run variation; the primary Gemma score is run 1 (fixed in advance), the others are reported
as a spread. Codex models get one run each (~10 calls total; cap 40).

## Metrics
Per category: primary score (above), 95% Wilson CI over items/units, latency (wall clock per call),
tokens where reported. For n=5 the CIs will be very wide; I will say so.

## Decision rule (per category, frozen)
- **Good enough:** Gemma's primary score >= 80% AND within 10 points of the better Codex model.
- **Not good enough:** Gemma's score < 60% OR more than 20 points behind the better Codex model.
- **Unclear:** anything else.
For the leak category the primary score is recall; for QC it is recall with false-alarm count
reported next to it (a clean-post flag is a cost, not hidden). For JSON it is the mean field accuracy,
with validity < 100% treated as a failure mode to report. These verdicts are about *these* items only;
with 5 items they are directional, not proof.

## Not in scope
Subjective writing tasks (titles, idea summaries) were dropped for time; no pairwise judging was run.

## Addendum (post-hoc, 2026-10-25 00:50 IST, after seeing Gemma's run-1 QC output)
Gemma (thinking "minimal") returned an empty list for all five QC posts. As an EXPLORATORY,
clearly-labelled extra, I also run Gemma with thinking set to "high" ("gemma-think") on the same
prompts. The pre-registered verdicts use only the frozen settings above; the thinking runs are
reported separately and cannot change a verdict.

## Addendum 2 (post-hoc, 2026-10-25 01:00 IST): free-tier input cap
The pre-registered long-context prompt (~17k Gemma tokens) is rejected on the free tier: HTTP 429,
quota `GenerateContentInputTokensPerModelPerMinute-FreeTier`, limit 16,000 input tokens per minute for
gemma-4-31b. So on the free API, Gemma scores 0 runnable on that task (recorded as "could not run").
As a secondary task I cut the document to the first five articles (~54k characters, ~13k tokens, 5 of
the same questions) and run it on all three models ("longctx_b").

## Addendum 3 (post-hoc, 2026-10-25 01:15 IST)
Because batched QC (five posts in one prompt) may be an unfair way to use a smaller model, I also run
Gemma on QC with one post per call ("qc_single"), both thinking settings. Exploratory; frozen verdicts
still use the batched run 1.


## Follow-up: extraction as an engineering pipeline — 2026-10-25

Frozen before executing the new analysis. Existing outputs and labels have already
been inspected; this is a retrospective diagnostic, not a fresh model evaluation.
No model calls, credentials, or network access are needed.

### CPU: validation ablation on saved extraction responses
Hypothesis: stripping fences improves parseability but leaves silent semantic errors.
Use all five documents in each complete saved extraction response, reporting each
response separately; primary comparison is the original first response per model.
Stages: strict JSON; remove only a single enclosing Markdown fence; then exact
schema validation (including list element types). No value repair or key deletion.
Success requires schema validity AND all five fields matching saved gold. Also
report accepted-but-wrong documents. Decision: withdraw the extraction deployment
recommendation if primary Gemma has any accepted-but-wrong document. A zero-error
result supports only these five documents. Wilson intervals use documents, never
25 fields or repeated calls as independent observations. Five documents cannot
establish reliability: even five successes have a lower bound near 57%.
Compute: under one CPU minute, under 200 MB. Pilot on one response, then all.
Headline changes if validation hides errors rather than eliminating them.

### CPU: deterministic Markdown baseline and constraint ablation
Hypothesis: the literal extraction contract needs no language model, and the
40-character bold-span constraint explains part of the model error.
Implement from the written contract; existing label generation is known, so this
is a task-matched baseline, not independent evidence of general Markdown accuracy.
Score five original documents, then 120 generated fixtures (six declared families,
20 variants each): ordinary text, long bold distractor, nonnumeric bold distractor,
heading order, repeated image marker, source-code heading. Expected fields are
constructed independently from fixture components. Compare full parser against
one that drops only the 40-character restriction. Exact document match is primary.
Decision: recommend the parser for this narrow format only if it matches all five
originals and all 120 fixtures; otherwise report failures without tuning after
scoring. Ablation supports the constraint explanation only if full parsing beats
the ablation on long-bold fixtures and at least one original document.
Fixtures are dependent contract checks, not 120 new natural documents; no population
CI or power claim for them. Original-document Wilson intervals are descriptive.
Compute: under one CPU minute, under 200 MB. Pilot one fixture per family, then all.
Headline changes if simple code matches the frontier extraction score.

No GPU work is needed for this narrower question. The unfinished one-post-per-call
QC comparison remains unresolved and cannot support a causal batching claim.

Pilot observation: the first Gemma extraction response contains two fenced blocks
and intervening prose. The frozen enclosing-fence policy correctly rejects it.
Add a separately labelled historical-first-block diagnostic to reproduce the old
scorer's extraction choice; do not replace the frozen policy. Count schema-valid
but wrong documents under that policy too. Pilot outputs remain saved unchanged.


## 2026-10-26 second pass

Frozen before the control below was run. No model calls, no network, no credentials.

### CPU control: independent CommonMark reference for the extraction gold and the parser
Question: the hand-written parser and the saved gold were produced with similar
Markdown rules, so "5/5 and 120/120" is partly circular. Control: build a second reference
extractor from a real CommonMark parser (`markdown-it-py`), written from the five-field
contract only (not from `analyze.py`):
- title = text of the first level-1 heading; headings = text of every level-2 heading in
  document order; image count = occurrences of the literal marker `[[IMAGE` in the source;
  first bold span = first `strong` element whose text contains a digit and has <= 40 characters;
  source-code flag = any level-2 heading starting with "source code" (case-insensitive).
Inputs: the 5 saved documents, the 120 saved fixtures, and 12 hand-written edge documents
(level-2 heading inside a code fence, `##` without a space, indented heading, bold inside a
code span, bold split across lines, emphasis with underscores, title appearing in a fence, etc.).
Frozen rules:
1. If the CommonMark reference disagrees with the saved gold on any of the 5 originals, the
   gold is in doubt: re-score every saved model response against the reference and report both.
2. If the reference agrees with the saved gold and the deterministic parser on all 125
   saved documents, the "parser matches" claim stands for the saved inputs only.
3. Disagreements on the 12 edge documents are reported as the parser's known boundary; the
   post may not claim the parser is robust beyond the tested format. Edge documents are
   not scored as evidence about any model.
Compute: under one CPU minute, under 200 MB. Output: `verification/commonmark_reference_control/`.
