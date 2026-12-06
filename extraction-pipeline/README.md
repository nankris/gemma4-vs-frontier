# Extraction needs a contract, not just valid JSON

Two offline follow-ups: validation-policy ablation on six saved model responses
(five documents each), and a deterministic parser with a length-constraint ablation
on five original documents plus 120 synthetic contract checks.

Decision rules: the dated extraction section of [decision rules](../docs/decision-rules.md).
The pilot exposed multiple JSON blocks in the first Gemma response; the additional
historical-first-block diagnostic is explicitly post-pilot. Main policies stayed fixed.

## Reproduce

```sh
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false python3 extraction-pipeline/analyze.py
```

Run from the repository root. No packages beyond the Python standard library,
model inference, credentials or network are required. Results are written to
`results/`; preserve that directory before a rerun. Historical input files are read
only, with SHA-256 fingerprints saved in the summary. Original raw responses remain
in `../raw/`; document-level decisions are in `results/pipeline_documents.jsonl` and
`results/baseline_documents.jsonl`. Synthetic inputs and independent expected values
are in `results/fixtures.jsonl`. Pilot artifacts are in `pilot/`.

## Results

The original Gemma response fails both strict parsing and enclosing-fence removal:
it contains two fenced objects separated by prose. Taking the first block, as the
historical scorer does, yields four schema-valid documents, three correct documents,
and one schema-valid wrong document. The later two responses yield three and two
correct documents after fence removal, with two and three accepted errors.
High thinking yields four correct documents and one accepted error.
Each frontier response yields five correct documents.

The deterministic parser matches all five originals and all 120 fixtures. Removing
only the bold-span length constraint reduces this to four originals and 100 fixtures;
all 20 long-bold fixtures fail. This is a mechanism demonstration for the contract,
not evidence about model internals. The parser resembles the known label generator;
its perfect score shows the task is algorithmic, not broad extraction capability.

Wilson intervals use five documents: 3/5 = 23–88%, 4/5 = 38–96%, 5/5 = 57–100%.
These convenience documents and shared prompts do not justify population inference.
Repeated responses and synthetic variants are not additional independent documents.
Full analysis took under one second with peak process RSS under 20 MiB; see the
saved summary for exact measurements. No slot wrapper was needed for this small job.
