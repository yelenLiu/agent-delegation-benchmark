from pathlib import Path
from collections import Counter
import json,hashlib,random
h=Path(__file__).resolve().parent
for name in ['preset.sha','checks.sha']:
    for line in (h/name).read_text().splitlines():
        expected,path=line.split()
        assert hashlib.sha256((h/path).read_bytes()).hexdigest()==expected,path
runs=sorted([json.loads(p.read_text()) for p in (h/'data').glob('*.json')],key=lambda d:d['order'])
assert len(runs) in (2,4,6,8,10,12,14,16,18)
r=random.Random(1221)
tasks=['env','tags','db'];r.shuffle(tasks)
order=r.sample(['AB','BA','AB'],3)
schedule=[(t,a) for i in range(3) for t,o in zip(tasks,order) for a in (o if i!=1 else o[::-1])]
for i,d in enumerate(runs):
    assert d['order']==i+1
    key=f"{i//6+1}-{d['task']}-{d['arm']}"
    assert d['scope_note']==json.loads((h/'scope.json').read_text()).get(key)
    assert d['strict']==(d['passed'] and not d['scope_note'])
    assert schedule[i]==(d['task'],d['arm'])
    prompt='\n'.join((h/(name+'.txt')).read_text().strip() for name in ['common',d['task']]+(['leaf'] if d['arm']=='B' else []))
    assert hashlib.sha256(prompt.encode()).hexdigest()==d['prompt_sha256']
    total=Counter()
    assert len(d['threads'])==1+len(d['threads'][0]['spawn'])
    for t in d['threads']:
        assert t['models']==[['gpt-6.3-astra','medium']]
        for j,k in enumerate(d['fields'][1:],1):
            assert sum(q[j] for q in t['requests'])==t['usage'][k]
        assert all(q[6]==q[1]+q[4] and q[1]>=q[2] and q[4]>=q[5] for q in t['requests'])
        total.update(t['usage'])
    assert total==Counter(d['total']) and total['total_tokens']==d['tokens']
    g=d['grade']
    assert g['automatic']==(not any([*g['self'].values(),*g['external'].values(),g['outside']]) and g['passes']==g['target'])
    assert d['passed']==(g['automatic'] and d['review']['ok'])
print('validated',len(runs),'runs',sum(d['tokens'] for d in runs),'tokens')
