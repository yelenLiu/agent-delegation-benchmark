"""Usage: python3 export.py /path/to/trial 2026/12/20 > B.json"""
import sys, json, datetime, hashlib
from pathlib import Path
from collections import Counter
d=Path(sys.argv[1]).resolve()
meta=json.loads((d/'meta').read_text())
meta={k:meta[k] for k in ('date','arm','task','seconds','rc','tokens')}
events=[json.loads(s) for s in (d/'events').read_text().splitlines()]
root=events[0]['thread_id']
assert meta['rc']==0 and events[-1]['type']=='turn.completed'
expected={root}
for e in events:
    i=e.get('item',{})
    if i.get('tool')=='spawn_agent':
        expected.update(i['receiver_thread_ids'])
logs=Path.home()/'.codex/sessions'
sid_rows={}
for date in sys.argv[2:]:
    for file in (logs/date).glob('rollout-*.jsonl'):
        if file.stem[-36:] not in expected: continue
        rows=[json.loads(s) for s in file.read_text().splitlines()]
        info=rows[0]['payload']
        assert info['cwd']==str(d/'src')
        sid=info['id']
        assert sid not in sid_rows
        sid_rows[sid]=rows
assert sid_rows.keys()==expected
def stamp(r):
    return datetime.datetime.fromisoformat(r['timestamp'].replace('Z','+00:00'))
zero=stamp(sid_rows[root][0])
def elapsed(r):
    return round((stamp(r)-zero).total_seconds(),3)
keys=['input_tokens','cached_input_tokens','cache_write_input_tokens','output_tokens','reasoning_output_tokens','total_tokens']
all_usage=Counter()
threads=[]
for sid,rows in sorted(sid_rows.items(),key=lambda kv: stamp(kv[1][0])):
    info=rows[0]['payload']
    role='main'
    if sid!=root:
        child=info['source']['subagent']['thread_spawn']
        assert child['parent_thread_id']==root and child['depth']==1
        role=child['agent_path']
    requests=[]
    counts=Counter()
    cumulative=Counter()
    models=set()
    forks=[]
    for r in rows:
        p=r['payload']
        if r['type']=='turn_context':
            models.add((p.get('model'),p.get('effort')))
        if r['type']=='response_item' and p.get('name')=='spawn_agent' and p.get('type')=='function_call':
            args=json.loads(p['arguments'])
            forks.append([elapsed(r),args.get('task_name'),args.get('fork_turns','default')])
        if r['type']!='event_msg':continue
        counts[p['type']]+=1
        if p['type']!='token_count' or not p.get('info'):continue
        u=p['info']
        if u['total_token_usage']['total_tokens']==cumulative['total_tokens']:continue
        q=u['last_token_usage']
        cumulative.update(q)
        assert all(cumulative[k]==u['total_token_usage'][k] for k in keys)
        assert q['input_tokens']+q['output_tokens']==q['total_tokens']
        requests.append([elapsed(r)]+[q[k] for k in keys])
    assert requests and counts['task_complete']>=1
    if sid==root:assert all(cumulative[k]==v for k,v in events[-1]['usage'].items())
    all_usage.update(cumulative)
    threads.append(dict(role=role,models=sorted(models),start=elapsed(rows[0]),end=elapsed(rows[-1]),
                        compactions=sum(r['type']=='compacted' for r in rows),spawn=forks,
                        usage=dict(cumulative),requests=requests))
print(json.dumps(dict(**meta,cli=info['cli_version'],prompt_sha256=hashlib.sha256((d/'prompt').read_bytes()).hexdigest(),
                      fields=['elapsed_s']+keys,total=dict(all_usage),threads=threads),indent=2))
