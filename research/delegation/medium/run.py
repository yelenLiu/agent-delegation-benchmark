"""python3 run.py BASE 0 1, then BASE 1 9 (or 6). Output kept outside source."""
from pathlib import Path
import sys, time, json, os, subprocess as sp, shutil, secrets, signal, datetime, hashlib, random
H=Path(__file__).resolve().parent
T=Path(sys.argv[1]).resolve()
cli=os.environ.get("CODEX_BIN","codex")
initial=float(os.environ["START_WEEKLY_PERCENT"])
if not 0 <= initial < 48:
    sys.exit("Check starting usage against protocol budget")
r=random.Random(1221)
tasks=['env','tags','db'];r.shuffle(tasks)
order=r.sample(['AB','BA','AB'],3)
pairs=[(k,o if i!=1 else o[::-1]) for i in range(3) for k,o in zip(tasks,order)]
logs=Path.home()/'.codex/sessions'
def usage(d):
    quotas=[];counts={}
    for f in sorted(logs.glob('????/??/??/rollout-*.jsonl'),key=lambda f:f.name,reverse=True):
        if f.name[8:18]<d['date']:break
        with f.open() as stream:
            if d['path']+'/src' not in stream.readline():continue
            for line in stream:
                if '"token_count"' not in line or not line.endswith('\n'):continue
                p=json.loads(line)['payload']
                if p.get('type')!='token_count':continue
                if p.get('info'):counts[f.name]=p['info']['total_token_usage']['total_tokens']
                q=(p.get('rate_limits') or {}).get('primary') or {}
                if q.get('window_minutes')==10080:quotas.append(q['used_percent'])
    return sum(counts.values()),max(quotas,default=None)
def trial(k,a):
    d=T/secrets.token_hex(5);w=d/'src'
    shutil.copytree(T/'base'/k,w,symlinks=True,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache') if k!='db' else (lambda folder,names: ['lib'] if Path(folder)==T/'base/db' else []))
    prompt='\n'.join((H/(name+'.txt')).read_text().strip() for name in ['common',k]+(['leaf'] if a=='B' else []))
    (d/'prompt').write_text(prompt)
    cmd=[cli,'exec','--ignore-user-config','--disable','memories','--enable','multi_agent_v2','-c','agents.max_depth=1','-c','agents.max_threads=5','-m','gpt-6.3-astra','-c','model_reasoning_effort="medium"','-s','workspace-write','--skip-git-repo-check','--json',prompt]
    meta=dict(path=str(d),date=str(datetime.date.today()),arm=a,task=k)
    print('start',k,d.name,flush=True)
    start=time.monotonic()
    with (d/'events').open('w') as out,(d/'err').open('w') as err:
        p=sp.Popen(cmd,cwd=w,stdin=sp.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        while True:
            try:rc=p.wait(timeout=12);break
            except sp.TimeoutExpired:
                if time.monotonic()-start>=900 or (usage(meta)[1] or 0)>=50:
                    os.killpg(p.pid,signal.SIGTERM);p.wait();rc=124;break
    meta.update(seconds=time.monotonic()-start,rc=rc)
    meta['tokens'],meta['weekly']=usage(meta)
    (d/'meta').write_text(json.dumps(meta))
    print('done',d.name,rc,round(meta['seconds']),meta['tokens'],meta['weekly'],flush=True)
    return meta
ledger=T/'ledger'
runs=json.loads(ledger.read_text()) if ledger.exists() else []
assert len(runs)==int(sys.argv[2])*2
for i in range(int(sys.argv[2]),int(sys.argv[3])):
    k,arms=pairs[i]
    for a in arms:
        m=trial(k,a)
        runs.append(m);ledger.write_text(json.dumps(runs))
        if m['rc'] not in [0,124] or not m['tokens'] or m['weekly'] is None or m['weekly']>=50:sys.exit('stop: check CLI or quota')
    spent=sum(x['tokens'] for x in runs)
    q=[initial]+[x['weekly'] for x in runs]
    worst=max(q[j]-q[j-2] for j in range(2,len(q),2))
    if spent>=32000000 or q[-1]>=48 or q[-1]+worst>50 or (i==0 and (spent>7000000 or worst>5)):
        print('stop: budget');break
