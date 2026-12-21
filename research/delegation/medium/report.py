"""Build a portable HTML result viewer, including every recorded request."""
import json
from pathlib import Path
h=Path(__file__).resolve().parent
runs=sorted((json.loads(f.read_text()) for f in (h/'data').glob('*.json')),key=lambda d:d['order'])
notes={k:(h/(k+'.txt')).read_text() for k in ['common','leaf','db','tags','env']}
print((h/'report.html.in').read_text().replace('/*SWITCH*/',(h/'switch.json').read_text()).replace('/*RUNS*/',json.dumps(runs,ensure_ascii=False).replace('<',r'\u003c')).replace('/*NOTES*/',json.dumps(notes,ensure_ascii=False).replace('<',r'\u003c')),end='')
