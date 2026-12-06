"""CommonMark-based reference extractor, compared with saved gold, the hand-written parser, and saved model outputs."""
import json, re, sys
from pathlib import Path
from markdown_it import MarkdownIt
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'extraction-pipeline'))
from analyze import extract, parse, schema, KEYS  # hand-written parser under test
OUT = Path(__file__).parent
md = MarkdownIt()

def reference(text):
    toks = md.parse(text)
    h1, h2, strongs = [], [], []
    for i, t in enumerate(toks):
        if t.type == 'heading_open':
            inline = toks[i + 1]
            (h1 if t.tag == 'h1' else h2 if t.tag == 'h2' else []).append(inline.content.strip())
        if t.type == 'inline':
            kids, j = t.children or [], 0
            while j < len(kids):
                if kids[j].type == 'strong_open':
                    buf, j = '', j + 1
                    while j < len(kids) and kids[j].type != 'strong_close':
                        buf += kids[j].content; j += 1
                    strongs.append(buf)
                j += 1
    bold = next((s for s in strongs if any(c.isdigit() for c in s) and len(s) <= 40), '')
    return dict(title=h1[0] if h1 else '', section_headings=h2, image_count=text.count('[[IMAGE'),
                first_bold_number=bold, has_source_code_section=any(h.lower().startswith('source code') for h in h2))

EDGE = {
 'h2_in_code_fence': '# T\n**3 ms**\n## A\n```\n## Not a heading\n```\n## B\n',
 'h2_no_space': '# T\n**3 ms**\n##A\n## B\n',
 'h2_indented_1space': '# T\n**3 ms**\n ## A\n## B\n',
 'h2_indented_4space_code': '# T\n**3 ms**\n    ## A\n## B\n',
 'bold_in_code_span': '# T\n`**9 ms**` and **4 ms**\n## A\n',
 'bold_in_code_fence': '# T\n```\n**9 ms**\n```\n**4 ms**\n## A\n',
 'bold_split_lines': '# T\n**3\nms** then **5 ms**\n## A\n',
 'underscore_bold': '# T\n__3 ms__ then **5 ms**\n## A\n',
 'h1_in_fence_first': '# T\n```\n# Fake\n```\n**3 ms**\n## A\n',
 'setext_h2': '# T\n**3 ms**\nA heading\n---------\n## B\n',
 'trailing_hashes': '# T\n**3 ms**\n## A ##\n',
 'image_marker_in_fence': '# T\n**3 ms**\n## A\n```\n[[IMAGE 1: x.png]]\n```\n[[IMAGE 2: y.png]]\n',
}
EDGE_ARRAY = None

def rows_cmp(a, b): return {k: a[k] == b[k] for k in KEYS}

res = dict(originals={}, fixtures={}, edge=[], model_rescoring=[])
items = json.loads((ROOT / 'tasks/extract.json').read_text())
fixtures = [json.loads(l) for l in (ROOT / 'extraction-pipeline/results/fixtures.jsonl').read_text().splitlines()]
o = [dict(id=i['id'], ref_vs_gold=rows_cmp(reference(i['text']), i['gold']), parser_vs_ref=rows_cmp(extract(i['text']), reference(i['text']))) for i in items]
res['originals'] = dict(n=len(o), ref_equals_gold=sum(all(r['ref_vs_gold'].values()) for r in o),
                        parser_equals_ref=sum(all(r['parser_vs_ref'].values()) for r in o), detail=o)
res['fixtures'] = dict(n=len(fixtures),
    ref_equals_gold=sum(reference(f['text']) == f['gold'] for f in fixtures),
    parser_equals_ref=sum(extract(f['text']) == reference(f['text']) for f in fixtures),
    ref_without_limit_equals_gold=None)
for name, text in EDGE.items():
    r, p = reference(text), extract(text)
    res['edge'].append(dict(name=name, parser_equals_ref=(r == p), differing_fields=[k for k in KEYS if r[k] != p[k]], ref=r, parser=p))
res['edge_summary'] = dict(n=len(EDGE), parser_equals_ref=sum(e['parser_equals_ref'] for e in res['edge']))

# rescore saved model responses against the CommonMark reference (original first-block policy and fence-removed policy)
ref_gold = {i['id']: reference(i['text']) for i in items}
for path in sorted((ROOT / 'raw').glob('*.jsonl')):
    rs = [r for r in map(json.loads, path.read_text().splitlines()) if r.get('cat') == 'extract' and 'output' in r]
    for n, r in enumerate(rs, 1):
        for stage, strip in [('fence_removed', True), ('historical_first_block', 'first')]:
            d = parse(r['output'], strip); c_saved = c_ref = 0
            for it in items:
                o_ = d.get(it['id']) if type(d) is dict else None
                if schema(o_):
                    c_saved += all(o_[k] == it['gold'][k] for k in KEYS)
                    c_ref += all(o_[k] == ref_gold[it['id']][k] for k in KEYS)
            res['model_rescoring'].append(dict(model=path.stem, response=n, stage=stage, correct_vs_saved_gold=c_saved, correct_vs_commonmark_ref=c_ref))
(OUT / 'summary.json').write_text(json.dumps(res, indent=2, ensure_ascii=False) + '\n')
print(json.dumps({k: v for k, v in res.items() if k not in ('edge',)}, indent=1, ensure_ascii=False)[:3500])
for e in res['edge']: print(e['name'], e['parser_equals_ref'], e['differing_fields'])
