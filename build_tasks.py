#!/usr/bin/env python3
"""Builds tasks/*.json from finished posts (public text). Deterministic (seed 7)."""
import json, re, random, os
random.seed(7)
P = os.environ.get("TIG_POSTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "source-posts")); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks")
def post(slug):
    path = os.path.join(P, slug, "post.final.md")
    if not os.path.isfile(path):
        raise SystemExit(f"Missing source post: {path}. Set TIG_POSTS_DIR to the source-post directory.")
    return open(path, encoding="utf-8").read()
def strip_meta(t):  # drop image markers lines? keep them (they are part of public post)
    return t

# ---------- 1. QC with planted errors ----------
QC = [("119", "telugu-tokens"), ("120b", "hybrid-search"), ("122b", "q4-answer-letters"),
      ("132", "rag-chunk-size"), ("121", "kv-cache")]
NUMRE = re.compile(r"(?<![\w.])(\d+\.\d+)(?![\d])")
qc_items = []
for k, (slug, topic) in enumerate(QC):
    t = post(slug); i = t.index("\n## ")
    intro, body = t[:i], t[i:]
    item = {"id": f"qc{k+1}", "topic": topic, "planted": None}
    if k < 4:
        cands = [m for m in NUMRE.finditer(intro) if m.group(1) in body]
        cands = [m for m in cands if intro.count(m.group(1)) == 1]
        m = random.choice(cands); orig = m.group(1)
        dec = len(orig.split(".")[1]); new = f"{float(orig)*random.choice([1.3,0.7,1.45]):.{dec}f}"
        assert new not in t, new
        intro = intro[:m.start()] + new + intro[m.end():]
        item["planted"] = {"wrong": new, "correct": orig}
    item["text"] = intro + body
    qc_items.append(item)

# ---------- 2. Leak detection ----------
LEAKS = [["207c", "/home/dev/runs/kvtest/summary.json"],
         ["experiment 241", "results/v3_1022/scores.jsonl", "311b"],
         ["~/scratch/judge/out.csv", "run 188d"],
         ["094e", "/mnt/data/exp/pdfroute/pages.parquet", "experiment 302"],
         ["/tmp/qlora_seeds/log.txt", "276a", "data/raw/dbpedia_14.csv"]]
SRC = [("101c", 3), ("102d", 3), ("133", 3), ("131", 4), ("044b", 3)]
leak_items = []
for k, ((slug, sec), leaks) in enumerate(zip(SRC, LEAKS)):
    secs = post(slug).split("\n## ")
    paras = [p for p in secs[sec].split("\n\n")[1:] if len(p) > 200 and not p.startswith(("[[", "|", "*Left", ">"))][:3]
    paras = paras[:3]
    tmpl = [f"I logged this as {{}} before rerunning it.", "The raw numbers are in {} if you want to check them.",
            "This matches what {} showed last week.", "(see {})", "Compare with {} for the earlier version."]
    out = []
    for j, lk in enumerate(leaks):
        p = paras[j % len(paras)]
        s = random.choice(tmpl).format(lk)
        paras[j % len(paras)] = p.rstrip() + " " + s
    leak_items.append({"id": f"leak{k+1}", "text": "\n\n".join(paras), "planted": leaks})

# ---------- 3. JSON extraction ----------
EX = [("044b", "four-bit-qwen"), ("101c", "qlora-memory"), ("102d", "lora-math"), ("118b", "hanoi"), ("133", "refund-worker")]
ex_items = []
for k, (slug, topic) in enumerate(EX):
    t = post(slug)
    title = next(l[2:].strip() for l in t.splitlines() if l.startswith("# "))
    heads = [l[3:].strip() for l in t.splitlines() if l.startswith("## ")]
    imgs = len(re.findall(r"\[\[IMAGE", t))
    fb = next(m.group(1) for m in re.finditer(r"\*\*([^*\n]{1,40}?)\*\*", t) if re.search(r"\d", m.group(1)))
    ex_items.append({"id": f"ex{k+1}", "topic": topic, "text": t,
                     "gold": {"title": title, "section_headings": heads, "image_count": imgs,
                              "first_bold_number": fb,
                              "has_source_code_section": any(h.lower().startswith("source code") for h in heads)}})

# ---------- 5. Long context ----------
LC = ["035b", "095c", "126", "132", "judge-bias-full-sample", "vision-1"]
doc = "\n\n".join(f"=== ARTICLE {i+1} ===\n" + post(s) for i, s in enumerate(LC))
qs = [("In the article about self-consistency voting on math problems, what accuracy (%) did order-averaged voting over eight answers score?", 78.97),
      ("In the steering-vector article, at strength 3.1, how many of 100 answers passed both the topic and usefulness checks?", 6),
      ("In the article about the two-point gap between test sets, what percentage of Sports articles did the model get right in the fresh pool?", 97.8),
      ("In the RAG chunk-size article, what was the mean evidence length in tokens with large chunks on MuSiQue?", 1215),
      ("In the AI-judge article, for Qwen3-8B, on what percentage of pairs did reversing the labels change the winner?", 25.1),
      ("In the document-classifier article, what was d1's macro-F1 advantage (points) over zero-shot SigLIP?", 17.0)]
ANCH=["scored **78.97%**","only **6 of 100**","**97.8% of Sports","**1,215** with large","**25.1%**","**17.0 points"]
lc = {"id": "lc", "doc": doc, "questions": [{"qid": f"q{i+1}", "q": q, "gold": g, "pos_frac": round(doc.find(a)/len(doc),3)} for i,((q,g),a) in enumerate(zip(qs,ANCH))]}

for name, obj in [("qc", qc_items), ("leak", leak_items), ("extract", ex_items), ("longctx", lc)]:
    json.dump(obj, open(f"{OUT}/{name}.json", "w"), indent=1, ensure_ascii=False)
print("qc planted:", [i["planted"] for i in qc_items])
print("leaks:", sum(len(i["planted"]) for i in leak_items), "doc words", len(doc.split()), [q["pos_frac"] for q in lc["questions"]])
print("extract gold:", [ (e["gold"]["image_count"], e["gold"]["first_bold_number"], len(e["gold"]["section_headings"])) for e in ex_items])

# ---------- 5b. Long context that fits the free-tier 16k input-tokens-per-minute cap (post-hoc) ----------
doc_b = "\n\n".join(f"=== ARTICLE {i+1} ===\n" + post(s) for i, s in enumerate(LC[:5]))
lcb = {"id": "lcb", "doc": doc_b, "questions": [{"qid": f"q{i+1}", "q": q.replace("six articles", "five articles"), "gold": g, "pos_frac": round(doc_b.find(a)/len(doc_b), 3)}
       for i, ((q, g), a) in enumerate(zip(qs[:5], ANCH[:5]))]}
json.dump(lcb, open(f"{OUT}/longctx_b.json", "w"), indent=1, ensure_ascii=False)
print("longctx_b chars", len(doc_b), [q["pos_frac"] for q in lcb["questions"]])
