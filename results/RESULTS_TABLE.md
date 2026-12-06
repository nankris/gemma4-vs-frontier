| Task (5–6 items each) | Gemma 4 31B (free) | GPT-6 Astra | GPT-5.6 Sol | Verdict for Gemma |
|---|---|---|---|---|
| Post QC: planted wrong numbers found | 0/4 (0%) [0–49] | 4/4 (100%) [51–100] | 4/4 (100%) [51–100] | not good enough |
| Leak detection: planted IDs/paths found | 13/13 (100%) [77–100] | 13/13 (100%) [77–100] | 13/13 (100%) [77–100] | good enough |
| JSON extraction: fields correct | 23/25 (92%) [75–98] | 25/25 (100%) [87–100] | 25/25 (100%) [87–100] | good enough |
| Small coding: functions passing all tests | 4/5 (80%) [38–96] | 5/5 (100%) [57–100] | 5/5 (100%) [57–100] | unclear |
| Long context, ~17k tokens: exact answers | could not run (free-tier cap) | 6/6 (100%) [61–100] | 6/6 (100%) [61–100] | n/a |
| Long context, ~13k tokens (post-hoc): exact answers | 5/5 (100%) [57–100] | 5/5 (100%) [57–100] | 5/5 (100%) [57–100] | good enough (post-hoc task) |

Run-to-run spread for Gemma (runs 1·2·3, same prompt, temperature 0.2):

| Task | Gemma runs |
|---|---|
| Post QC: planted wrong numbers found | 0/4 · 0/4 · 0/4 |
| Leak detection: planted IDs/paths found | 13/13 · 13/13 · 13/13 |
| JSON extraction: fields correct | 23/25 · 23/25 · 22/25 |
| Small coding: functions passing all tests | 4/5 · 4/5 · 3/5 |
| Long context, ~13k tokens (post-hoc): exact answers | 5/5 · 5/5 · 5/5 |

Post-hoc: Gemma with thinking 'high' (does not change verdicts):

| Task | Gemma, thinking minimal | Gemma, thinking high |
|---|---|---|
| Post QC: planted wrong numbers found | 0/4 (0%) [0–49] | 2/4 (50%) [15–85] |
| Leak detection: planted IDs/paths found | 13/13 (100%) [77–100] | 13/13 (100%) [77–100] |
| JSON extraction: fields correct | 23/25 (92%) [75–98] | 24/25 (96%) [80–99] |
| Small coding: functions passing all tests | 4/5 (80%) [38–96] | 4/5 (80%) [38–96] |
| Long context, ~13k tokens (post-hoc): exact answers | 5/5 (100%) [57–100] | 5/5 (100%) [57–100] |

Exploratory: Gemma post QC with all five posts in one call vs one post per call (cannot change verdicts):

| Gemma setting | five posts in one call | one post per call | wrong flags on correct numbers (one per call) |
|---|---|---|---|
| Gemma 4 31B, thinking minimal | 0/4 (0%) [0–49] | 3/4 (75%) [30–95] | 1 |
| Gemma 4 31B, thinking high | 2/4 (50%) [15–85] | 3/4 (75%) [30–95] | 0 |

Latency per batched call (wall clock):

| Model | calls | median | range |
|---|---|---|---|
| Gemma 4 31B | 5 | 47 s | 30–126 s |
| GPT-6 Astra | 6 | 8 s | 5–20 s |
| GPT-5.6 Sol | 6 | 12 s | 5–24 s |
| Gemma 4 31B, thinking high | 5 | 139 s | 73–245 s |
