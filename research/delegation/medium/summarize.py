"""One line per run plus paired descriptive statistics. No inferential assumptions."""
import json,statistics,csv,sys
from pathlib import Path
h=Path(__file__).resolve().parent
runs=sorted((json.loads(f.read_text()) for f in (h/'data').glob('*.json')),key=lambda d:d['order'])
rows=[]
for d in runs:
    main=d['threads'][0]
    u=d['total']
    g=d['grade']
    rows.append(dict(order=d['order'],task=d['task'],round=(d['order']-1)//6+1,arm=d['arm'],passed=int(d['passed']),strict=int(d['strict']),
        checks=g['passes'],target=g['target'],agents=len(d['threads'])-1,seconds=d['seconds'],
        total=d['tokens'],uncached=u['input_tokens']-u['cached_input_tokens'],cached=u['cached_input_tokens'],output=u['output_tokens'],
        main_total=main['usage']['total_tokens'],peak=max(q[1] for q in main['requests']),first=main['requests'][0][1],
        main_requests=len(main['requests']),all_requests=sum(len(t['requests']) for t in d['threads']),compactions=sum(t['compactions'] for t in d['threads'])))
if '--csv' in sys.argv:
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows);sys.exit()
for row in rows:
    print(*list(row.values())[:12])
for task in ('db','tags','env','all'):
    print(task)
    a,b=[[x for x in rows if x['arm']==arm and task in ('all',x['task'])] for arm in 'AB']
    assert [(x['round'],x['task']) for x in a]==[(x['round'],x['task']) for x in b]
    for k in ('passed','total','seconds','peak','uncached','cached','output','main_total','agents','main_requests','all_requests'):
        av=[x[k] for x in a];bv=[x[k] for x in b]
        ratios=[y/x for x,y in zip(av,bv) if x]
        print(k,'sum',round(sum(av),2),round(sum(bv),2),'median',statistics.median(av),statistics.median(bv),'B>A',sum(x<y for x,y in zip(av,bv)),'median ratio',round(statistics.median(ratios),4) if len(ratios)==len(a) else '-')
