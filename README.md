# Extraction Reliability at Scale (n = 5 → n = 50): Why 78% Field Accuracy Still Leaves 66% of Posts Unshippable

Controlled 10× expansion of the 5-field newsletter metadata extraction benchmark (`5` original real newsletter posts + `10` additional real repo posts + `35` clean synthetic posts = **`50` frozen posts**, **`250` field decisions per model**) evaluating **`Qwen/Qwen3-4B`** and **`Qwen/Qwen3-8B`** (NF4, greedy FP16 compute, thinking OFF) with `10,000`-resample paired percentile bootstrap 95% confidence intervals.

---

## Executive Summary (Wave 3 `n = 50` GPU Expansion)

- **High field accuracy masks low ship-readiness:** `Qwen3-4B` achieved **100.0%** schema-valid JSON and **78.0%** field accuracy (`[72.0%, 83.6%]`), yet only **34.0%** (`17/50`, `[22%, 48%]`) of posts were **ship-ready** (all 5 fields exact) — leaving **66.0% silently accepted wrong records**.
- **Scaling 2× to `Qwen3-8B` did not improve ship-readiness:** `90.0%` schema-valid JSON (`−10.0 pp`), `72.4%` field accuracy (`−5.6 pp`), and the **identical 34.0% ship-ready rate** (`17/50`, delta `0.0 pp`).
- **Real messy Markdown broke both models (`0/15` ship-ready):** Both models achieved `87.4%` field F1 and `48.6%` ship-ready (`17/35`) on clean synthetic Markdown, vs. **`0/15`** on real technical articles — where a single JSON formatting slip on the `12,411`-token `ex1–ex5` batch caused `Qwen3-8B` to drop all 5 original posts at once.
- **Single-rule bottleneck:** Both models scored `90%–98%` on `title` and `84%–92%` on `image_count`, but collapsed to **`48.0%`** on `first_bold_number` (`**bold**` span containing a digit and `<= 40` chars).

---

## Main Results (`n = 50` Posts, `250` Fields per Model)

| Metric | Qwen3-4B (95% CI) | Qwen3-8B (95% CI) | Delta 8B − 4B (95% CI) |
|---|---:|---:|---:|
| **Schema-Valid JSON** | **100.0%** [100.0, 100.0] | 90.0% [80.0, 98.0] | −10.0 pp [−20.0, −2.0] |
| **Field Accuracy** | **78.0%** [72.0, 83.6] | 72.4% [63.6, 80.4] | −5.6 pp [−11.2, +0.0] |
| **Field Micro-F1** | **78.0%** [72.0, 83.6] | 76.2% [69.6, 82.4] | −1.8 pp [−6.3, +2.7] |
| **Ship-Ready (All 5 Exact)** | **34.0%** [22.0, 48.0] | **34.0%** [20.0, 48.0] | 0.0 pp [−14.0, +14.0] |
| **Silently Accepted Wrong** | 66.0% [52.0, 78.0] | 56.0% [42.0, 70.0] | −10.0 pp [−26.0, +6.0] |

![Ship-Readiness Funnel on 50 Posts](wave3-colab/figures/r51_ship_readiness_funnel.png)

![Per-Field Accuracy Breakdown](wave3-colab/figures/r51_per_field_breakdown.png)

---

## Reproduce

```bash
pip install torch transformers bitsandbytes accelerate numpy
python wave3-colab/r51_extraction_colab.py --pilot   # 5-post smoke check
python wave3-colab/r51_extraction_colab.py           # Full 50-post GPU run (~18 min on T4)
```

Frozen dataset (`wave3-colab/r51_items_50.jsonl`), all 20 raw batch outputs (`wave3-colab/results/`), charts (`wave3-colab/figures/`), and v4 draft (`editorial/substack_222141506_v4.md`) are included alongside the original 5-post pilot.
