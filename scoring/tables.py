#!/usr/bin/env python3
"""summary.json -> results/RESULTS_TABLE.md (+ verdicts per frozen rule) and results/verdicts.json"""
import json, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = json.load(open(f"{H}/results/summary.json"))
CATS = [("qc", "Post QC: planted wrong numbers found"), ("leak", "Leak detection: planted IDs/paths found"),
        ("extract", "JSON extraction: fields correct"), ("coding", "Small coding: functions passing all tests"),
        ("longctx", "Long context, ~17k tokens: exact answers"), ("longctx_b", "Long context, ~13k tokens (post-hoc): exact answers")]
M = [("gemma", "Gemma 4 31B"), ("gpt-6-astra", "GPT-6 Astra"), ("gpt-5.6-sol", "GPT-5.6 Sol")]
def cell(m, c, run="run1"):
    s = S.get(m, {}).get(c, {}).get(run)
    if not s: return None, ("could not run (free-tier cap)" if (m.startswith("gemma") and c == "longctx") else "not run")
    return s, f"{s['correct']}/{s['units']} ({s['score']*100:.0f}%) [{s['ci'][0]*100:.0f}–{s['ci'][1]*100:.0f}]"
rows = []; verd = {}
for c, lab in CATS:
    r = [lab]; sc = {}
    for m, _ in M:
        s, t = cell(m, c); r.append(t); sc[m] = s["score"] if s else None
    g = sc["gemma"]; best = max([v for k, v in sc.items() if k != "gemma" and v is not None], default=None)
    if g is None or best is None: v = "n/a"
    elif g >= 0.8 and best - g <= 0.10: v = "good enough"
    elif g < 0.6 or best - g > 0.20: v = "not good enough"
    else: v = "unclear"
    if c == "longctx_b" and v != "n/a": v += " (post-hoc task)"
    verd[c] = v; r.append(v); rows.append(r)
spread = []
for c, lab in CATS:
    runs = S.get("gemma", {}).get(c, {})
    if len(runs) > 1: spread.append(f"| {lab} | " + " · ".join(f"{runs[k]['correct']}/{runs[k]['units']}" for k in sorted(runs)) + " |")
think = [f"| {lab} | {cell('gemma', c)[1]} | {cell('gemma-think', c)[1]} |" for c, lab in CATS if S.get("gemma-think", {}).get(c)]
qcs = []
for m, ml in [("gemma", "Gemma 4 31B, thinking minimal"), ("gemma-think", "Gemma 4 31B, thinking high")]:
    b, bt = cell(m, "qc"); q = S.get(m, {}).get("qc_single", {}).get("run1")
    if q: qcs.append(f"| {ml} | {bt} | {q['correct']}/{q['units']} ({q['score']*100:.0f}%) [{q['ci'][0]*100:.0f}–{q['ci'][1]*100:.0f}] | {q.get('unplanted_flags_total', 0)} |")
lat = []
for m, ml in M + [("gemma-think", "Gemma 4 31B, thinking high")]:
    ls = [S[m][c]["run1"]["latency_s"] for c, _ in CATS if S.get(m, {}).get(c, {}).get("run1")]
    if ls: lat.append(f"| {ml} | {len(ls)} | {sorted(ls)[len(ls)//2]:.0f} s | {min(ls):.0f}–{max(ls):.0f} s |")
out = ["| Task (5–6 items each) | Gemma 4 31B (free) | GPT-6 Astra | GPT-5.6 Sol | Verdict for Gemma |", "|---|---|---|---|---|"]
out += ["| " + " | ".join(r) + " |" for r in rows]
out += ["", "Run-to-run spread for Gemma (runs 1·2·3, same prompt, temperature 0.2):", "", "| Task | Gemma runs |", "|---|---|"] + spread
out += ["", "Post-hoc: Gemma with thinking 'high' (does not change verdicts):", "", "| Task | Gemma, thinking minimal | Gemma, thinking high |", "|---|---|---|"] + think
if qcs: out += ["", "Exploratory: Gemma post QC with all five posts in one call vs one post per call (cannot change verdicts):", "", "| Gemma setting | five posts in one call | one post per call | wrong flags on correct numbers (one per call) |", "|---|---|---|---|"] + qcs
out += ["", "Latency per batched call (wall clock):", "", "| Model | calls | median | range |", "|---|---|---|---|"] + lat
open(f"{H}/results/RESULTS_TABLE.md", "w").write("\n".join(out) + "\n"); json.dump(verd, open(f"{H}/results/verdicts.json", "w"), indent=1)
print("\n".join(out))
