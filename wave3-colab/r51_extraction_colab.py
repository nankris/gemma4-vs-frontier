"""R51. Put both files in /content, then run
!python /content/r51_extraction_colab.py --pilot
!python /content/r51_extraction_colab.py
Reuse the same output directory to resume. /content is ephemeral across VM resets.
--self-test needs only NumPy and the frozen JSONL. No inference or network.

Five posts per call as in prompts.extract. All fields are critical. Strict scoring
rejects malformed JSON and incorrect batch keys. Schema errors block shipping
for the affected post. Exact match uses the repository's ordered, trimmed H2s.
Field micro-F1 counts (post, field, value) triples, including extra predictions.
Historical field accuracy separately permits the original first-block recovery.
Intervals describe resampling this convenience set, conditional on saved outputs.
"""
import argparse
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np

DATA = Path(__file__).with_name("r51_items_50.jsonl")
SHA = "e3be212105440797e144176710645fab56ba3ee914fcbd55045fae4857839485"
MODELS = {
    "Qwen/Qwen3-4B": "1cfa9a7208912126459214e8b04321603b3df60c",
    "Qwen/Qwen3-8B": "b968826d9c46dd6066d109eabc6255188de91218",
}
TYPES = dict(title=str, section_headings=list, image_count=int,
             first_bold_number=str, has_source_code_section=bool)
DRAWS, SEED, LIMIT = 10000, 51, 1536
HEADER = """You are helping an engineer who writes a technical newsletter. Do not run any tools or commands; answer from the text below only.

Task: extract metadata from each post. Return ONLY a JSON object, no prose, no code fences, keyed by post id, where each value has EXACTLY these keys:
  "title": string, the text of the single '# ' heading, exactly as written (without '# ');
  "section_headings": array of strings, every '## ' heading in order, exactly as written (without '## ');
  "image_count": integer, number of '[[IMAGE' markers;
  "first_bold_number": string, the text inside the first **bold** span that contains a digit and is at most 40 characters long, exactly as written;
  "has_source_code_section": boolean, true if any '## ' heading starts with 'Source code'.
Example shape: {"ex1": {"title": "...", "section_headings": ["..."], "image_count": 2, "first_bold_number": "...", "has_source_code_section": false}, ...}

"""


def prompt(batch):
    return HEADER + "".join(f"##### POST {r['id']} #####\n{r['text']}\n\n" for r in batch)


def typed(key, value):
    return type(value) is TYPES[key] and (
        key != "section_headings" or all(type(h) is str for h in value))


def schema(obj):
    return (type(obj) is dict and obj.keys() == TYPES.keys()
            and all(typed(k, obj[k]) for k in TYPES))


def dataset(path=DATA):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Frozen dataset checksum mismatch")
    rows = [json.loads(line) for line in raw.splitlines()]
    if len(rows) != 50 or len({r["text"] for r in rows}) != 50:
        raise ValueError("Expected 50 unique documents")
    for i, row in enumerate(rows, 1):
        if (row["id"] != f"ex{i}" or row["is_original"] is not (i <= 5)
                or not schema(row["gold"])):
            raise ValueError(f"Bad row {i}")
    return rows


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def reject(value):
    raise ValueError(value)


def parse(raw, historical=False):
    try:
        if historical:
            return json.loads(raw)
        return json.loads(raw, object_pairs_hook=unique, parse_constant=reject)
    except (ValueError, RecursionError):
        if historical:
            m = re.search(r"```(?:json)?\s*(.*?)```", raw, re.S)
            try:
                return json.loads(m[1] if m else raw[raw.find("{"):raw.rfind("}")+1])
            except (ValueError, RecursionError):
                pass
        return None


def matches(obj, gold, historical=False):
    result = {}
    for k in TYPES:
        v = obj.get(k)
        if k == "section_headings" and typed(k, v):
            v = [s.strip() for s in v]
        result[k] = (historical or typed(k, v)) and v == gold[k]
    return result


def score(batch, raw):
    strict, recovered = parse(raw), parse(raw, True)
    keys_ok = isinstance(strict, dict) and set(strict) == {r["id"] for r in batch}
    results = []
    for row in batch:
        key, gold = row["id"], row["gold"]
        obj = strict[key] if keys_ok and isinstance(strict[key], dict) else {}
        old = recovered.get(key) if isinstance(recovered, dict) else None
        fields = matches(obj, gold)
        valid = schema(obj)
        exact = all(fields.values())
        errors = [k for k, ok in fields.items() if not ok]
        if not valid:
            errors.append("schema" if keys_ok else "batch_json_or_ids")
        results.append(dict(id=key, fields=fields, critical_errors=errors,
                            predicted=len(obj), schema_valid=valid, exact_match=exact,
                            ship_ready=not errors, accepted_wrong=valid and not exact,
                            historical_correct=sum(matches(old if isinstance(old, dict)
                                                           else {}, gold, True).values())))
    return results


def measures(rows, weights):
    hits = np.array([[r["fields"][k] for k in TYPES] for r in rows], dtype=float)
    n = weights.sum(axis=1)
    tp = weights @ hits.sum(axis=1)
    predicted = weights @ np.array([r["predicted"] for r in rows])
    metrics = {"field_accuracy": tp/(5*n), "field_micro_f1": 2*tp/(5*n+predicted)}
    for k in ("schema_valid", "exact_match", "ship_ready", "accepted_wrong", "historical_correct"):
        metrics[k] = weights @ np.array([r[k] for r in rows], dtype=float) / n
    metrics["historical_field_accuracy"] = metrics.pop("historical_correct") / 5
    for i, key in enumerate(TYPES):
        metrics["accuracy_" + key] = (weights @ hits[:, i]) / n
    return metrics


def bootstrap(a, b, block=1):
    n = len(a)
    if not n or n % block or [r["id"] for r in a] != [r["id"] for r in b]:
        raise ValueError("Expected aligned pairs and whole blocks")
    groups = n // block
    rng = np.random.default_rng(SEED)
    counts = rng.multinomial(groups, np.full(groups, 1/groups), size=DRAWS)
    weights = np.vstack([np.ones(n), counts.repeat(block, axis=1)])
    left, right = measures(a, weights), measures(b, weights)

    def interval(x):
        return dict(estimate=float(x[0]), ci95=np.quantile(x[1:], [.025, .975]).tolist())

    return {k: {"4B": interval(left[k]), "8B": interval(right[k]),
                "8B_minus_4B": interval(right[k]-left[k])} for k in left}


def save(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def generate(model_id, revision, pending):
    if importlib.util.find_spec("bitsandbytes") is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                        "bitsandbytes>=0.48.0"], check=True)
    import torch
    import transformers
    import bitsandbytes as bnb
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, GenerationConfig
    if not torch.cuda.is_available():
        raise RuntimeError("Select a GPU runtime in Colab")
    options = dict(revision=revision, token=False, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(model_id, **options)
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                               bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, **options, device_map={"": 0}, dtype=torch.float16,
        quantization_config=quant, attn_implementation="sdpa").eval()
    config = GenerationConfig(do_sample=False, num_beams=1, max_new_tokens=LIMIT,
                              use_cache=True, pad_token_id=tokenizer.pad_token_id,
                              eos_token_id=model.generation_config.eos_token_id)
    with torch.inference_mode():
        for path, meta, batch in pending:
            rendered = tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt(batch)}], tokenize=False,
                add_generation_prompt=True, enable_thinking=False)
            inputs = tokenizer(rendered, return_tensors="pt", add_special_tokens=False).to("cuda")
            length = inputs.input_ids.shape[1]
            if length + LIMIT > model.config.max_position_embeddings:
                raise ValueError("Context overflow; refusing to truncate")
            torch.cuda.reset_peak_memory_stats()
            start = time.monotonic()
            tokens = model.generate(**inputs, generation_config=config, logits_to_keep=1)[0, length:].tolist()
            eos = config.eos_token_id
            stops = eos if isinstance(eos, list) else [eos]
            stopped = bool(tokens and tokens[-1] in stops)
            raw = tokenizer.decode(tokens[:-1] if stopped else tokens, skip_special_tokens=False,
                                   clean_up_tokenization_spaces=False)
            save(path, dict(meta=meta, raw=raw, output_ids=tokens, input_tokens=length,
                            stopped=stopped, seconds=time.monotonic()-start,
                            peak_bytes=torch.cuda.max_memory_allocated(), gpu=torch.cuda.get_device_name(),
                            torch=torch.__version__, transformers=transformers.__version__,
                            bitsandbytes=bnb.__version__))
            print(path.name, length, len(tokens), "EOS" if stopped else "CAP", flush=True)


def run(rows, out):
    out.mkdir(parents=True, exist_ok=True)
    scores = []
    for model_id, rev in MODELS.items():
        jobs, pending = [], []
        for i in range(0, len(rows), 5):
            batch = rows[i:i+5]
            path = out / f"{model_id.split('/')[-1]}_{i//5:02}.json"
            meta = dict(model=model_id, revision=rev, data=SHA, max_new_tokens=LIMIT,
                        prompt_sha256=hashlib.sha256(prompt(batch).encode()).hexdigest(),
                        recipe="nf4-double-fp16-sdpa-greedy-no-thinking-v1")
            jobs.append((path, meta, batch))
            if not path.exists():
                pending.append(jobs[-1])
            elif json.loads(path.read_text())["meta"] != meta:
                raise ValueError(f"Incompatible checkpoint {path}")
        if pending:
            generate(model_id, rev, pending)
            import torch
            gc.collect()
            torch.cuda.empty_cache()
        scores.append([s for path, _, batch in jobs
                       for s in score(batch, json.loads(path.read_text())["raw"])])
    a, b = scores
    result = dict(n=len(rows), models=MODELS, dataset_sha256=SHA, seed=SEED,
                  paired_percentile_draws=DRAWS, per_post=dict(zip(MODELS, scores)),
                  paired_posts=bootstrap(a, b))
    if len(rows) == 50:
        result["paired_batches_of_five"] = bootstrap(a, b, 5)
        result["subgroups"] = {name: bootstrap(a[i:j], b[i:j]) for name, i, j in
                               [("original", 0, 5), ("other_repo", 5, 15), ("synthetic", 15, 50)]}
    path = out / ("pilot.json" if len(rows) == 5 else "full.json")
    save(path, result)
    print(path, json.dumps(result["paired_posts"]["ship_ready"], indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--out", type=Path, default=Path("/content/r51_out"))
    args = p.parse_args()
    raw_bytes = args.data.read_bytes()
    assert hashlib.sha256(raw_bytes).hexdigest() == SHA, "Dataset SHA mismatch"
    rows = [json.loads(l) for l in raw_bytes.decode().splitlines() if l.strip()]
    if args.pilot:
        rows = rows[:5]
    run(rows, args.out)


if __name__ == "__main__":
    main()
