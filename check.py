"""Offline consistency checks. No network, API, or pip packages."""
import sys, subprocess as sp, json, hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
h=root/'research/delegation/medium'
if not __debug__: sys.exit('Run without -O')
def run(*args):
    return sp.check_output([sys.executable,*args],cwd=h)
print(run('verify.py').decode().strip())
assert run('summarize.py','--csv')==(h/'runs.csv').read_bytes()
assert run('report.py')==(root/'index.html').read_bytes()
def records(folder):
    return {p.stem:json.loads(p.read_text()) for p in folder.glob('*.json')}
runs,edits=records(h/'data'),records(root/'edits')
assert len(runs)==18 and edits.keys()==runs.keys()
for key,d in runs.items():
    assert key==f"{1+(d['order']-1)//6}-{d['task']}-{d['arm']}"
    assert d['grade']['files']=={n:v['after'] for n,v in edits[key].items()}
for line in (root/'SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ',1)
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
print('OK: CSV, HTML, edits and file digests')

# Guard the hand-written interpretation in this specific report against data drift.
from statistics import median
pairs=[(runs[f'{r}-{t}-A'],runs[f'{r}-{t}-B']) for r in range(1,4) for t in ['db','tags','env']]
a,b=zip(*pairs)
assert all(x['passed'] for x in a+b)
assert [sum(x['strict'] for x in group) for group in (a,b)]==[9,7]
assert sum(len(x['threads']) for x in a+b)==50
assert sum(len(t['requests']) for x in a+b for t in x['threads'])==423
assert all(len(x['threads'])==1 for x in a)
assert [len(x['threads'])-1 for x in b if x['task']=='tags']==[11,4,4]
for f,expected in [(lambda d:d['tokens'],3.66),(lambda d:d['seconds'],1.98),
                   (lambda d:max(r[1] for r in d['threads'][0]['requests']),1.13)]:
    ratios=[f(y)/f(x) for x,y in pairs]
    assert min(ratios)>1 and round(median(ratios),2)==expected
assert round(median(y['seconds']-x['seconds'] for x,y in pairs))==60
ta,tb=[sum(d['tokens'] for d in g) for g in (a,b)]
assert (ta,tb)==(1672234,7869833)
assert round(100*(sum(d['threads'][0]['usage']['total_tokens'] for d in b)-ta)/(tb-ta))==38
assert not any(t['compactions'] for x in a+b for t in x['threads'])
assert [k for k,v in json.loads((h/'switch.json').read_text()).items() if v['sent'][1]=='two']==['1B']
assert all(not {'path','weekly','thread_id','session_id'} & x.keys() for x in a+b)
print('OK: headline comparisons, timing, thread totals and exploratory result')
assert run('github_report.py')==(root/'REPORT.md').read_bytes()
