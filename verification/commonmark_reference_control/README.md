# CommonMark reference control

Question: is the "parser matches all five originals and 120 checks" result circular, because the
saved labels and the hand-written parser share similar Markdown rules?

Rules were frozen in `docs/decision-rules.md` ("2026-10-26 second pass") before the run. No model calls.

Run (from repo root, ~1 s, <50 MB):
`python3 verification/commonmark_reference_control/run_control.py`

Reference extractor: `markdown-it-py` 4.2.0 (CommonMark), written from the five-field contract.

| Input set | n | reference = saved gold | hand-written parser = reference |
|---|---:|---:|---:|
| Original documents | 5 | 5/5 | 5/5 |
| Synthetic contract checks | 120 | 120/120 | 120/120 |
| Hand-written edge cases | 12 | n/a | 4/12 |

- Re-scoring all saved model responses (12 response/policy combinations) against the reference gives
  the same fully-correct counts as the saved gold in every case; no document count changes.
- Edge-case differences (8): heading inside a code fence, indented (1 space) heading, `## A ##`
  trailing hashes, bold inside a code span, bold inside a code fence are parser errors. Underscore
  bold is a contract ambiguity; a heading directly under a paragraph (setext) and bold split across
  lines depend on CommonMark details the contract never specified.
- Decision rule outcome: rule 1 not triggered (gold confirmed); rule 2 holds for the saved inputs only;
  rule 3 applies: the post may not call the parser robust beyond the tested format.
- Files: `summary.json` (all details), `control_table.png/.md`, `run_control.py`.
