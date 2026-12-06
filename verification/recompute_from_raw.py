"""Recompute headline scores from raw/*.jsonl with the saved scorer (writes only into verification/)."""
import glob, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scoring'))
import score
out = {}
for f in sorted(glob.glob(str(ROOT / 'raw/*.jsonl'))):
    n = {}
    for r in map(json.loads, open(f)):
        if 'output' not in r: continue
        s, _ = score.SC[r['cat']](r['output'])
        key = r['cat'] if r['cat'] != 'qc_single' else 'qc_single'
        n_ = n.setdefault(key, [])
        n_.append({k: s[k] for k in ('correct', 'units', 'ci') } | {k: s[k] for k in ('clean_post_flags', 'unplanted_flags_total', 'false_positives', 'tests_passed', 'tests_total', 'items_all_fields_right', 'items_schema_valid') if k in s})
    out[Path(f).stem] = n
saved = json.load(open(ROOT / 'results/summary.json'))
mism = []
for m, cats in out.items():
    for c, runs in cats.items():
        for i, s in enumerate(runs, 1):
            sv = saved[m][c][f'run{i}']
            for k, v in s.items():
                if sv.get(k) != v: mism.append((m, c, i, k, v, sv.get(k)))
json.dump(dict(recomputed=out, mismatches_vs_saved_summary=mism), open(Path(__file__).parent / 'recomputed_from_raw.json', 'w'), indent=1)
print('mismatches:', mism)
