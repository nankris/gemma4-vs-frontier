#!/usr/bin/env python3
import json, os, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = json.load(open(f"{H}/results/summary.json"))
CATS = [("qc", "Post QC\n(planted errors found)"), ("leak", "Leak detection\n(recall)"), ("extract", "JSON extraction\n(field accuracy)"),
        ("coding", "Small coding\n(pass@1)"), ("longctx", "Long context, ~17k tokens\n(exact answers)")]
MODELS = [("gemma", "Gemma 4 31B (free)", "#4C8BF5"), ("gpt-6-astra", "GPT-6 Astra", "#333333"), ("gpt-5.6-sol", "GPT-5.6 Sol", "#9A9A9A")]
fig, ax = plt.subplots(figsize=(10, 4.6), dpi=150); x = np.arange(len(CATS)); w = 0.26
for j, (m, lab, col) in enumerate(MODELS):
    v, lo, hi = [], [], []
    for c, _ in CATS:
        s = S.get(m, {}).get(c, {}).get("run1")
        if s: v.append(s["score"]); lo.append(s["score"] - s["ci"][0]); hi.append(s["ci"][1] - s["score"])
        else: v.append(np.nan); lo.append(0); hi.append(0)
    ax.bar(x + (j-1)*w, v, w, yerr=[lo, hi], capsize=3, color=col, label=lab, error_kw={"lw": 0.8})
    for xi, vi in zip(x + (j-1)*w, v):
        if not np.isnan(vi) and vi == 0: ax.text(xi, 0.02, "0", ha="center", va="bottom", fontsize=8, color=col); continue
        if np.isnan(vi) and m == "gemma": ax.text(xi, 0.03, "could not run:\nprompt over the\nfree-tier cap", ha="center", va="bottom", fontsize=7, color=col, rotation=90)
        if not np.isnan(vi): ax.text(xi, 0.02, f"{vi*100:.0f}", ha="center", va="bottom", fontsize=8, color="white" if col != "#9A9A9A" else "black")
ax.set_xticks(x); ax.set_xticklabels([l for _, l in CATS], fontsize=9); ax.set_ylim(0, 1.08); ax.set_ylabel("score (95% Wilson CI)")
ax.set_title("Same prompts, same items: free Gemma 4 31B vs two OpenAI frontier models", fontsize=11)
ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3); ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(f"{H}/figures/scores_by_category.png"); print("ok")
