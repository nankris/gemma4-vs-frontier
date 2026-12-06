# Number audit — post.final.md (2026-10-26)

Recomputed from raw: `verification/recompute_from_raw.py` re-scores every `raw/*.jsonl` response with
`scoring/score.py`; result `verification/recomputed_from_raw.json` has 0 mismatches against `results/summary.json`.
Extraction analysis re-run in a scratch copy: pipeline, baseline and fixture rows byte-identical to `extraction-pipeline/results/`.
Wilson intervals recomputed independently (z=1.96). Table PNGs checked against their `.md` sources and `summary.json`.
S = `results/summary.json`; E = `extraction-pipeline/results/summary.json`; C = `verification/commonmark_reference_control/summary.json`.

| Claim | In post | Source | Recomputed | Status |
|---|---|---|---|---|
| Gemma min. thinking extraction fields, run 1 | 23 of 25, 92% | S gemma/extract/run1 | 23/25 = 0.92 | OK |
| Gemma fields, CI | (not quoted) | — | 75–98 | n/a |
| Fully correct docs, first-block policy | 3 of 5 | E pipeline gemma r1 historical_first_block | 3 | OK |
| Wilson 3/5 | 23–88% | E | 23–88 | OK |
| Schema-accepted docs, same policy | four | E accepted | 4 | OK |
| Accepted but wrong, same policy | one | E accepted_wrong | 1 | OK |
| Strict JSON rejects response 1 | rejected | E parseable false; raw has two fenced blocks | confirmed | OK |
| Five docs / five fields per doc | 5 / 5 | tasks/extract.json | 5 docs, 5 keys | OK |
| Synthetic checks | 120, 120/120 | E baseline fixtures_full | 120/120 | OK |
| Original docs parser | 5/5 | E original_full | 5/5 | OK |
| Without length limit | 4 originals, 100/120, 0/20 long-bold | E | 4, 100, 0 (long_bold family) | OK |
| Long-bold checks (20) | 20 | E families | 20 | OK |
| High thinking docs correct | 4/5, 38–96% | E gemma-think | 4/5; 38–96 | OK |
| Both GPT docs correct | 5/5, 57–100% | E | 5/5; 57–100 | OK |
| Later Gemma responses | 3/5 and 2/5 correct; 2 and 3 accepted wrong | E r2, r3 fence_removed | 3, 2; 2, 3 | OK |
| Later responses need fence removal | stated | E strict parseable false; fence_removed true | confirmed | OK |
| QC batched, Gemma minimal | 0/4 in each of 3 responses | S gemma/qc run1-3 | 0,0,0 of 4 | OK |
| QC batched, both GPT | 4/4, no extra flags | S | 4/4; clean 0, unplanted 0 | OK |
| QC high thinking batched | 2/4 | S gemma-think/qc | 2/4 | OK |
| QC single-call, both settings | 3/4, 30–95% | S qc_single | 3/4; 30–95 | OK |
| Same post missed; false flag at minimal | qc3 missed; 1 flag | results/per_item.jsonl | qc3 hit=false both; extra_flags=1 (minimal) | OK |
| 0/4 CI (not quoted) / 4/4 CI | (not quoted) | — | 0–49 / 51–100 | n/a |
| Leaks | 13/13, no false positives, 3 responses | S gemma/leak run1-3 | 13/13, fp 0 | OK |
| Coding Gemma | 4/5, 4/5, 3/5 | S gemma/coding | 4,4,3 of 5 | OK |
| Coding GPT | 5/5 both | S | 5/5 | OK |
| Long context shortened | 5/5 all models | S longctx_b | 5/5 each, Gemma 3 runs | OK |
| Temperature | 0.2 | docs/decision-rules.md | 0.2 | OK |
| Bold-span limit | 40 characters | tasks/extract.json contract, docs/decision-rules.md | 40 | OK |
| Planted-error setup | four posts changed, fifth unchanged | tasks/qc.json | 4 planted, qc5 None | OK |
| CommonMark: originals | 5/5, 5/5 | C originals | 5, 5 | OK (new) |
| CommonMark: synthetic | 120/120 | C fixtures | 120, 120 | OK (new) |
| "all 125 saved inputs" | 125 | 5 + 120 | 125 | OK (new) |
| Edge cases | 12; parser matches 4; 8 differ | C edge_summary | 12; 4; 8 | OK (new) |
| "At least five of the 8 are plain parser errors" | 5 | C edge list (fence heading, 1-space indent, trailing #, code-span bold, fenced bold) | 5 | OK (new) |
| Re-scoring against reference changes no count | none | C model_rescoring | 12 combinations, all equal | OK (new) |
| Arithmetic 0.92^5 | about 66% | computed | 0.659 | OK (new) |
| Observed per-document rate | 60% (3/5) | E | 0.60 | OK |
| Table PNG 1 values | all rows | E + pipeline_table.md | match | OK |
| Table PNG 2 values | all rows | E + ablation_table.md | match | OK |
| Table PNG 3 values | all rows | C | match | OK (new) |
| Subtitle length | 179 characters | post.final.md line 3 | 179 (<=190) | OK |

Totals: 47 rows checked; 0 numeric mismatches. Wording fixes (not numbers) made this pass: the claim that
batching "explains much of" the QC miss was hedged (one run, n=4, overlapping intervals, prompt length
also changed); "the parser matched ... demonstrates" claims now cite the independent CommonMark control and
its 4/12 edge-case result; 92%-to-60% gap now explained as mostly arithmetic.
Note: `raw/*.jsonl` grew after the extraction summary was written (later one-post-per-call and long-context
rows were appended), so the SHA-256 values in `extraction-pipeline/results/summary.json` no longer match the files; extraction
rows themselves reproduce exactly.
