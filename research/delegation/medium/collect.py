"""Join sealed scores to policy labels after review. Keep private patches out of git."""
from pathlib import Path
import sys,json,subprocess as sp,hashlib,datetime,shutil
H=Path(__file__).resolve().parent
T=Path(sys.argv[1]).resolve()
data=H/'data'
runs=json.loads((T/'ledger').read_text())
checks=json.loads((T/'review.json').read_text())
for i,m in enumerate(runs):
    d=Path(m['path'])
    label=f"{i//6+1}-{m['task']}-{m['arm']}"
    result=json.loads((T/'blind'/d.name/'result.json').read_text())
    assert result['task']==m['task']
    review=checks[d.name]
    assert isinstance(review['ok'],bool)
    dates=[(datetime.date.fromisoformat(m['date'])+datetime.timedelta(days=j)).strftime('%Y/%m/%d') for j in range(2)]
    stats=json.loads(sp.check_output([sys.executable,H.parent/'feed/export.py',d,*dates]))
    assert m['tokens']==stats['total']['total_tokens']
    assert not {'path','weekly'} & stats.keys()
    stats.update(order=i+1,grade=result,review=review,passed=result['automatic'] and review['ok'])
    stats['scope_note']=json.loads((H/'scope.json').read_text()).get(label)
    stats['strict']=stats['passed'] and not stats['scope_note']
    assert all(t['models']==[['gpt-6.3-astra','medium']] for t in stats['threads'])
    assert '/private/' not in json.dumps(stats) and '/Users/' not in json.dumps(stats)
    patch=T/'blind'/d.name/'diff.patch'
    stats['patch_sha256']=hashlib.sha256(patch.read_bytes()).hexdigest()
    (data/(label+'.json')).write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    (T/'patches').mkdir(exist_ok=True)
    shutil.copyfile(patch,T/'patches'/(label+'.patch'))
