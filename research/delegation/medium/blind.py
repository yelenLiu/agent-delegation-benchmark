"""Assign an additional shuffled review key, withholding strategy and timing."""
import json,sys,secrets,re
from pathlib import Path
T=Path(sys.argv[1]).resolve()
blind=T/'blind'
key=T/'blind-key'
if not key.exists():
    ids=sorted(p.parent.name for p in blind.glob('*/result.json'))
    secrets.SystemRandom().shuffle(ids)
    key.write_text(json.dumps(ids))
ids=json.loads(key.read_text())
if len(sys.argv)>2 and sys.argv[2]=='seal':
    grades=json.loads((T/'decisions').read_text())
    assert set(grades)==set(map(str,range(1,len(ids)+1)))
    (T/'review.json').write_text(json.dumps({i:{'ok':grades[str(n)]=='ok','reason':grades[str(n)]} for n,i in enumerate(ids,1)}))
    sys.exit()
for n,i in enumerate(ids,1):
    folder=blind/i
    d=json.loads((folder/'result.json').read_text())
    lines=(folder/'diff.patch').read_text().splitlines()
    print(n,d['task'],d['passes'],d['automatic'],d['outside'])
    current=''
    for line in lines:
        if line.startswith('diff --git '):
            current=line.split(' b/')[-1]
            print(' ',current,end='')
        elif line.startswith(('+','-')) and not line.startswith(('+++','---')):
            if 'test' in current:
                if line.startswith('-') and line[1:].strip():print(' DEL:'+line[:80],end='')
                if re.search(r'(def test_|function test|\btest\(|\bit\(|skip\(|\.skip|xfail|\bdescribe\()',line):print(' '+line[:42],end='')
            elif d['task']=='db' and ('extends DataFile' in line or 'new DataFile' in line):print(line[:64],end='')
    print()
    if not d['automatic']:print(d['self'],d['failed'][:5])
