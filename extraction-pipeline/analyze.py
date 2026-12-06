"""Offline extraction pipeline ablation; never modifies historical artifacts."""
import argparse, hashlib, json, math, re, time, resource
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
KEYS = {'title': str, 'section_headings': list, 'image_count': int,
        'first_bold_number': str, 'has_source_code_section': bool}
def wilson(k,n):
    z=1.96; p=k/n; d=1+z*z/n
    c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,c-h),min(1,c+h)]
def schema(o):
    return (type(o) is dict and set(o)==set(KEYS) and
            all(type(o[k]) is t for k,t in KEYS.items()) and
            all(type(h) is str for h in o['section_headings']))
def parse(s, strip):
    if strip == 'first':
        m=re.search(r'```(?:json)?\s*(.*?)```',s,re.S)
        if m:s=m.group(1)
    elif strip:
        m=re.fullmatch(r'\s*```(?:json)?\s*\n(.*?)\n```\s*',s,re.S)
        if m:s=m.group(1)
    try:return json.loads(s)
    except (ValueError,TypeError):return None

def extract(text, length_limit=True):
    lines=text.splitlines()
    heads=[l[3:].strip() for l in lines if l.startswith('## ')]
    spans=re.findall(r'\*\*([^*\n]+)\*\*',text)
    bold=next((s for s in spans if any(c.isdigit() for c in s) and
               (not length_limit or len(s)<=40)), '')
    return dict(title=next((l[2:].strip() for l in lines if l.startswith('# ')),''),
                section_headings=heads,image_count=text.count('[[IMAGE'),
                first_bold_number=bold,
                has_source_code_section=any(h.lower().startswith('source code') for h in heads))

def fixtures():
    for family in ['ordinary','long_bold','nonnumeric_bold','heading_order','image_repeat','source_heading']:
        for i in range(20):
            title=f'A measurement of latency {i}'; bold=f'{i+1} milliseconds'
            heads=['Setup','Results']; images=1; prefix=''
            if family=='long_bold':prefix='**'+('Measured latency across repeated requests '*2)+str(i)+'**\n'
            if family=='nonnumeric_bold':prefix='**Read this first**\n'
            if family=='heading_order':heads=['Results','Setup','Results']
            if family=='image_repeat':images=i%5
            if family=='source_heading':heads+=['Source code and data']
            text='# '+title+'\n'+prefix+'**'+bold+'**\n'+'\n'.join('## '+h for h in heads)+'\n'+'[[IMAGE: chart.png]]\n'*images
            gold=dict(title=title,section_headings=heads,image_count=images,
                      first_bold_number=bold,has_source_code_section=family=='source_heading')
            yield dict(family=family,variant=i,text=text,gold=gold)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');a=ap.parse_args()
    start=time.perf_counter(); out=Path(__file__).parent/('pilot' if a.pilot else 'results');out.mkdir(exist_ok=True)
    items=json.loads((ROOT/'tasks/extract.json').read_text()); rows=[]; summary={'pipeline':[],'baseline':{}}
    hashes={}
    for path in sorted((ROOT/'raw').glob('*.jsonl')):
        hashes[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        responses=[json.loads(l) for l in path.read_text().splitlines()]
        responses=[r for r in responses if r.get('cat')=='extract' and 'output' in r]
        if a.pilot:responses=responses[:1]
        for ordinal,r in enumerate(responses,1):
            for stage,strip in [('strict',False),('fence_removed',True),('historical_first_block','first')]:
                d=parse(r['output'],strip); accepted=correct=silent=fields=0
                for j,it in enumerate(items):
                    o=d.get(it['id']) if type(d) is dict else None
                    valid=schema(o); matches={k:type(o) is dict and o.get(k)==it['gold'][k] for k in KEYS}
                    good=valid and all(matches.values()); bad=valid and not all(matches.values())
                    accepted+=valid;correct+=good;silent+=bad;fields+=sum(matches.values())
                    rows.append(dict(model=path.stem,response=ordinal,stage=stage,document=j+1,
                                     schema_valid=valid,all_fields_correct=all(matches.values()),field_matches=matches,
                                     accepted_wrong=bad))
                summary['pipeline'].append(dict(model=path.stem,response=ordinal,stage=stage,n=len(items),
                    parseable=type(d) is dict,accepted=accepted,correct=correct,accepted_wrong=silent,
                    field_correct=fields,ci=wilson(correct,len(items))))
    fr=list(fixtures()); fr=[f for f in fr if f['variant']==0] if a.pilot else fr
    baseline_rows=[]
    for corpus, examples in [('original',items),('fixtures',fr)]:
        for arm,limit in [('full',True),('without_length_limit',False)]:
            k=0;family_counts={}
            for j,it in enumerate(examples):
                got=extract(it['text'],limit);ok=got==it['gold'];k+=ok
                family=it.get('family','original');counts=family_counts.setdefault(family,{'correct':0,'n':0});counts['correct']+=ok;counts['n']+=1
                baseline_rows.append(dict(corpus=corpus,arm=arm,document=j+1,family=family,correct=ok,
                                          field_matches={key:got[key]==it['gold'][key] for key in KEYS}))
            summary['baseline'][corpus+'_'+arm]=dict(correct=k,n=len(examples),families=family_counts,
                **({'ci':wilson(k,len(examples))} if corpus=='original' else {}))
    (out/'pipeline_documents.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    (out/'baseline_documents.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in baseline_rows))
    (out/'fixtures.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in fr))
    hashes['tasks/extract.json']=hashlib.sha256((ROOT/'tasks/extract.json').read_bytes()).hexdigest()
    summary['input_sha256']=hashes
    summary['elapsed_seconds']=time.perf_counter()-start
    summary['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
