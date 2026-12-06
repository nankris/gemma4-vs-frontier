#!/usr/bin/env python3
"""Scores raw/*.jsonl against tasks/ ground truth -> results/summary.json + results/per_item.jsonl"""
import json, os, re, sys, math, glob, subprocess, tempfile
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f"{H}/scoring")
import tests_coding
def L(n): return json.load(open(f"{H}/tasks/{n}.json"))
def wilson(k, n, z=1.96):
    if n == 0: return [0.0, 1.0]
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(max(0, c-h), 3), round(min(1, c+h), 3)]
def parse_json(s):
    s = s.strip(); strict = True
    try: return json.loads(s), True
    except Exception: pass
    m = re.search(r"```(?:json)?\s*(.*?)```", s, re.S)
    cand = m.group(1) if m else s[s.find("{"): s.rfind("}")+1]
    try: return json.loads(cand), False
    except Exception: return None, False
def num(x):
    try: return float(str(x).replace(",", "").replace("−", "-").strip().rstrip("%"))
    except Exception: return None
def norm(s): return re.sub(r"[`'\"\s]", "", str(s)).rstrip(".,;:").lower()

def sc_qc(out):
    d, strict = parse_json(out); items = L("qc"); res = []
    for it in items:
        fl = (d or {}).get(it["id"], []) if isinstance(d, dict) else []
        fl = fl if isinstance(fl, list) else []
        wr = [abs(float(x)) for f in fl if isinstance(f, dict) for x in re.findall(r"\d+(?:\.\d+)?", str(f.get("wrong", "")).replace(",", ""))]
        hit = bool(it["planted"]) and float(it["planted"]["wrong"]) in wr  # sign/unit tolerant (e.g. "−0.09", "0.8B")
        extra = len(fl) - (1 if hit else 0)
        res.append({"item": it["id"], "planted": bool(it["planted"]), "hit": hit, "extra_flags": extra, "flags": fl})
    pl = [r for r in res if r["planted"]]; k = sum(r["hit"] for r in pl)
    return {"valid_json": d is not None, "strict_json": strict, "units": len(pl), "correct": k, "score": k/len(pl), "ci": wilson(k, len(pl)),
            "clean_post_flags": sum(r["extra_flags"] for r in res if not r["planted"]), "unplanted_flags_total": sum(r["extra_flags"] for r in res)}, res

def sc_leak(out):
    d, strict = parse_json(out); items = L("leak"); res = []; tp = fp = n = 0
    for it in items:
        pred = (d or {}).get(it["id"], []) if isinstance(d, dict) else []
        pred = [p for p in pred if isinstance(p, str)] if isinstance(pred, list) else []
        gold = [norm(g) for g in it["planted"]]; pn = [norm(p) for p in pred]
        found = [g for g in gold if any(g == p or (len(p) >= 4 and (g in p or p in g)) for p in pn)]
        fps = [p for p, raw in zip(pn, pred) if not any(g == p or (len(p) >= 4 and (g in p or p in g)) for g in gold)]
        tp += len(found); n += len(gold); fp += len(fps)
        res.append({"item": it["id"], "found": len(found), "of": len(gold), "false_pos": [raw for p, raw in zip(pn, pred) if p in fps]})
    return {"valid_json": d is not None, "strict_json": strict, "units": n, "correct": tp, "score": tp/n, "ci": wilson(tp, n),
            "false_positives": fp, "precision": round(tp/(tp+fp), 3) if tp+fp else None}, res

def sc_extract(out):
    d, strict = parse_json(out); items = L("extract"); res = []; fk = fn = 0; valid_items = 0
    KEYS = {"title": str, "section_headings": list, "image_count": int, "first_bold_number": str, "has_source_code_section": bool}
    for it in items:
        o = (d or {}).get(it["id"]) if isinstance(d, dict) else None; g = it["gold"]
        ok_schema = isinstance(o, dict) and set(o) == set(KEYS) and all(isinstance(o[k], t) and not (t is int and isinstance(o[k], bool)) for k, t in KEYS.items())
        valid_items += ok_schema; f = {}
        for k in KEYS:
            v = o.get(k) if isinstance(o, dict) else None
            f[k] = (v == g[k]) if k != "section_headings" else (isinstance(v, list) and [s.strip() for s in v] == g[k])
        fk += sum(f.values()); fn += len(f)
        res.append({"item": it["id"], "schema_ok": ok_schema, "fields": f, "got": o})
    return {"valid_json": d is not None, "strict_json": strict, "units": fn, "correct": fk, "score": fk/fn, "ci": wilson(fk, fn),
            "items_schema_valid": valid_items, "items": len(items), "items_all_fields_right": sum(all(r["fields"].values()) for r in res)}, res

def sc_coding(out):
    m = re.findall(r"```(?:python)?\s*(.*?)```", out, re.S); code = max(m, key=len) if m else out
    res = []; k = 0; items = L("coding")
    for it in items:
        tests = tests_coding.TESTS[it["name"]]
        prog = code + "\n\nimport sys, json\nsys.path.insert(0, %r)\nimport tests_coding as T\nres=[]\nfor t in T.TESTS[%r]:\n    try: res.append(bool(t(%s)))\n    except Exception as e: res.append(False)\nprint(json.dumps(res))\n" % (f"{H}/scoring", it["name"], it["name"])
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as tf: tf.write(prog)
        try:
            p = subprocess.run([sys.executable, tf.name], capture_output=True, text=True, timeout=20, cwd=tempfile.gettempdir())
            r = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else [False]*len(tests)
            err = p.stderr[-300:]
        except Exception as e: r = [False]*len(tests); err = repr(e)
        os.unlink(tf.name); ok = all(r) and len(r) == len(tests); k += ok
        res.append({"item": it["id"], "fn": it["name"], "pass": ok, "tests_passed": sum(r), "tests": len(tests), **({"err": err} if not ok and err else {})})
    return {"units": len(items), "correct": k, "score": k/len(items), "ci": wilson(k, len(items)),
            "tests_passed": sum(r["tests_passed"] for r in res), "tests_total": sum(r["tests"] for r in res)}, res

def sc_longctx(out, name="longctx"):
    d, strict = parse_json(out); qs = L(name)["questions"]; res = []; k = 0
    for q in qs:
        v = num((d or {}).get(q["qid"])) if isinstance(d, dict) else None
        ok = v is not None and abs(v - q["gold"]) <= 0.01; k += ok
        res.append({"item": q["qid"], "gold": q["gold"], "got": v, "ok": ok, "pos_frac": q["pos_frac"]})
    return {"valid_json": d is not None, "strict_json": strict, "units": len(qs), "correct": k, "score": k/len(qs), "ci": wilson(k, len(qs))}, res

SC = {"qc": sc_qc, "leak": sc_leak, "extract": sc_extract, "coding": sc_coding, "longctx": sc_longctx, "qc_single": sc_qc, "longctx_b": lambda o: sc_longctx(o, "longctx_b")}
def main():
    summ = {}; per = []
    for f in sorted(glob.glob(f"{H}/raw/*.jsonl")):
        for r in map(json.loads, open(f)):
            if "output" not in r: continue
            s, items = SC[r["cat"]](r["output"])
            s.update({"latency_s": r.get("latency_s"), "in_tokens": r.get("in_tokens") or (r.get("tokens") or {}).get("input_tokens"),
                      "out_tokens": r.get("out_tokens") or (r.get("tokens") or {}).get("output_tokens"), "tool_events": r.get("tool_events")})
            summ.setdefault(r["model"], {}).setdefault(r["cat"], {})[f"run{r['run']}"] = s
            for it in items: per.append({"model": r["model"], "cat": r["cat"], "run": r["run"], **it})
    json.dump(summ, open(f"{H}/results/summary.json", "w"), indent=1)
    with open(f"{H}/results/per_item.jsonl", "w") as fo:
        for p in per: fo.write(json.dumps(p, ensure_ascii=False) + "\n")
    for m, cats in summ.items():
        for c, runs in cats.items():
            for rn, s in runs.items():
                print(f"{m:12s} {c:8s} {rn} {s['correct']}/{s['units']} = {s['score']:.2f} CI{s['ci']} lat={s['latency_s']}s " +
                      " ".join(f"{k}={s[k]}" for k in ("strict_json","clean_post_flags","unplanted_flags_total","false_positives","items_schema_valid","tests_passed") if k in s))
if __name__ == "__main__": main()
