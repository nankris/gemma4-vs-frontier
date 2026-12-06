# Gemma 4 31B vs frontier models on newsletter tasks

A small comparison of model outputs on newsletter quality checks, leak detection, extraction, coding, and long-context questions.

**Write-up:** A write-up is planned on [Tech in General](https://nandigamharikrishna.substack.com) (not yet published).

## Question

How well does Gemma handle small, objectively scored versions of recurring newsletter work compared with two frontier models? The [decision rules](docs/decision-rules.md) distinguish the original evaluation from subsequent exploratory checks.

## Setup

The saved tasks contain five posts for quality control, five paragraphs for leak detection, five posts for extraction, five coding functions, and six long-context questions. The shortened long-context task has five questions. See `tasks/` for the inputs and labels. The tasks use published newsletter text and planted synthetic examples; there is no external benchmark dataset.

Gemma (`gemma-4-31b-it`) was called through the Gemini free API at temperature 0.2 with minimal thinking for three runs; the first is primary. GPT-6 Astra and GPT-5.6 Sol were called through the Codex CLI once each with default reasoning. The high-thinking and single-post quality-control checks are exploratory. Calls used hosted inference; local analysis runs on CPU. The original hardware used by the services is not recorded.

## Results

Primary scores are copied from [results/RESULTS_TABLE.md](results/RESULTS_TABLE.md); the table also reports intervals and run-to-run variation.

| Task | Gemma | GPT-6 Astra | GPT-5.6 Sol |
|---|---:|---:|---:|
| Planted QC errors found | 0/4 | 4/4 | 4/4 |
| Planted leaks found | 13/13 | 13/13 | 13/13 |
| Extraction fields correct | 23/25 | 25/25 | 25/25 |
| Coding functions passing | 4/5 | 5/5 | 5/5 |
| Long-context answers | could not run | 6/6 | 6/6 |
| Shortened long-context answers, post-hoc | 5/5 | 5/5 | 5/5 |

The later [extraction analysis](extraction-pipeline/README.md) shows that schema validation can accept incorrect fields. The deterministic parser matches the saved documents and fixtures but has known Markdown edge cases ([control](verification/commonmark_reference_control/README.md)).

## Reproduce

From a fresh clone, create an environment and install the dependencies for the optional charts and CommonMark control:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scoring/score.py
python scoring/tables.py
python scoring/figures.py
python extraction-pipeline/analyze.py
python verification/recompute_from_raw.py
python verification/commonmark_reference_control/run_control.py
```

These commands use CPU and committed tasks and responses, require no model calls, and overwrite generated outputs in the clone. The scorer executes saved model-generated Python: run it only with trusted inputs and in an isolated environment. The extraction summary also records runtime, memory use, and input hashes, which can differ across runs.

To collect fresh responses, install and authenticate the Codex CLI for the frontier models, or set `GEMINI_API_KEY` in the environment for Gemma. Calls use external hosted services and may incur charges or require a paid subscription; no local GPU is required. For example, `python run.py gemma qc 1` runs one category unless that model/category/run is already saved. Use a new run number to append a fresh response. Available categories are defined in `prompts.py`; `qc_single` is a Gemma-only exploratory category. Fresh responses can differ from the saved results.

`build_tasks.py` reconstructs the text-derived tasks only if the original source-post directory is supplied as `TIG_POSTS_DIR`, with each post at `<slug>/post.final.md`. These source files are not included; the committed task files suffice for offline scoring. The builder does not regenerate the coding task.

## Repository layout

- `tasks/`, `prompts.py`, and `build_tasks.py`: task inputs, prompts, and task construction.
- `raw/`, `run.py`: saved model responses and collection script.
- `scoring/`, `results/`, `figures/`: scoring, tables, and plots.
- `extraction-pipeline/`, `verification/`: offline follow-ups and checks.

## Licences

Code is under the [MIT licence](LICENSE). Gemma was accessed as a hosted model; its model-card licence terms have not been verified in this offline review. GPT-6 Astra and GPT-5.6 Sol were accessed as hosted services; their model-card licence terms are not recorded here and service terms apply. The newsletter text in the task files is included, but its redistribution licence is not specified; the rights to any third-party material embedded in it need review. No model weights or source-post collection are redistributed. Model and text rights should be confirmed before further distribution.

## Caveats

The sample is small and task-specific, with wide uncertainty intervals; the task builder uses a single seed. The shortened long-context task, high-thinking runs, and single-post QC were added after the initial setup. Gemma could not run the original long-context prompt on the free tier. The QC single-post comparison does not establish that batching caused the difference. Field accuracy does not establish document reliability. The parser is tailored to the contract and fails some CommonMark edge cases. Original extraction input hashes predate later appended raw responses; the analysis rows still reproduce. Source-post and model licensing details remain to be verified.
