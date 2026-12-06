#!/usr/bin/env python3
"""Run one category on one model, append a record to raw/<model>.jsonl. Resumable: skips (cat, run) already saved.
Usage: run.py MODEL CAT [RUN]   MODEL in gemma | gemma-think (post-hoc, thinking high) | gpt-6-astra | gpt-5.6-sol"""
import json, os, re, sys, time, subprocess, glob, fcntl, urllib.request, urllib.error, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import prompts
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = f"{HERE}/raw"
LOCK = os.environ.get("GEMMA_LOCK_FILE", os.path.join(tempfile.gettempdir(), "gemma_gap.lock")); GAP = 3.0
def gap_wait():  # shared spacing with other Gemma users on this key
    with open(LOCK, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = re.findall(r"\d{10}\.\d+", f.read()); last = max(map(float, t)) if t else 0
        w = last + GAP - time.time()
        if w > 0: time.sleep(w)
        f.truncate(0); f.write(f"{time.time():.4f}\n"); f.flush(); fcntl.flock(f, fcntl.LOCK_UN)
def gemma(prompt, think=False):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Set GEMINI_API_KEY to run Gemma.")
    body = json.dumps({"contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 16000 if think else 8000, **({"thinkingConfig": {"thinkingLevel": "high"}} if think else {"thinkingConfig": {"thinkingLevel": "minimal"}})}}).encode()
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemma-4-31b-it:generateContent"
    for attempt in range(4):
        gap_wait(); t0 = time.time()
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key}), timeout=600))
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="ignore")[:3000]
            if e.code in (429, 500, 503) and attempt < 3: print("HTTP", e.code, "retry in 65s", flush=True); time.sleep(65); continue
            return {"error": f"HTTP {e.code} {msg}", "latency_s": time.time()-t0}
        c = (d.get("candidates") or [{}])[0]; u = d.get("usageMetadata", {})
        out = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
        return {"output": out, "latency_s": round(time.time()-t0, 2), "finish": c.get("finishReason"),
                "in_tokens": u.get("promptTokenCount"), "out_tokens": u.get("candidatesTokenCount"), "thought_tokens": u.get("thoughtsTokenCount")}
    return {"error": "retries exhausted"}
def codex(model, prompt):
    d = tempfile.mkdtemp(prefix="cx_"); outf = f"{d}/last.txt"
    t0 = time.time()
    p = subprocess.run(["codex", "exec", "-m", model, "--skip-git-repo-check", "-s", "read-only", "-C", d, "--json", "-o", outf, "-"],
                       input=prompt, capture_output=True, text=True, timeout=1500)
    lat = time.time() - t0; tok = {}
    for line in p.stdout.splitlines():
        if '"usage"' in line:
            try: tok = json.loads(line).get("usage", tok)
            except Exception: pass
    out = open(outf).read() if os.path.exists(outf) else ""
    tools = sum(1 for l in p.stdout.splitlines() if '"command_execution"' in l)
    return {"output": out, "latency_s": round(lat, 2), "tokens": tok,
            "tool_events": tools, "rc": p.returncode, **({"stderr": p.stderr[-400:]} if p.returncode else {})}
def main():
    model, cat = sys.argv[1], sys.argv[2]; run = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    f = f"{RAW}/{model}.jsonl"
    if os.path.exists(f) and any((r["cat"], r["run"]) == (cat, run) and "output" in r for r in map(json.loads, open(f))):
        print("exists", model, cat, run); return
    if cat == "qc_single" and model not in ("gemma", "gemma-think"):
        raise SystemExit("qc_single is supported only for Gemma models")
    if cat == "qc_single":  # post-hoc: one post per call, outputs merged into one JSON object
        merged, lat, parts = {}, 0.0, []
        for k in range(1, 6):
            rr = gemma(prompts.qc(f"qc{k}"), think=(model == "gemma-think")); parts.append(rr)
            if "output" not in rr: break
            sys.path.insert(0, f"{HERE}/scoring"); from score import parse_json
            d, _ = parse_json(rr["output"]); merged[f"qc{k}"] = d.get(f"qc{k}", []) if isinstance(d, dict) else []; lat += rr["latency_s"]
        r = ({"output": json.dumps(merged), "latency_s": round(lat, 2), "calls": parts} if all("output" in p for p in parts) and len(parts) == 5
             else {"error": "a single-post call failed", "calls": parts})
        prompt = prompts.qc("qc1")
    else:
        prompt = prompts.CATS[cat]()
    r = r if cat == "qc_single" else gemma(prompt) if model == "gemma" else gemma(prompt, think=True) if model == "gemma-think" else codex(model, prompt)
    rec = {"model": model, "cat": cat, "run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S IST"), "prompt_chars": len(prompt), **r}
    open(f, "a").write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(model, cat, run, {k: v for k, v in rec.items() if k not in ("output",)}, flush=True)
if __name__ == "__main__": main()
