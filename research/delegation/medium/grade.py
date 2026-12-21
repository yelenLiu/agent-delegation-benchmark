"""Evaluate in freshly built anonymous copies, without reading the key or model messages."""
from pathlib import Path
import sys,json,tempfile,shutil,os,subprocess as sp,hashlib,difflib,re
H=Path(__file__).resolve().parent
T=Path(sys.argv[1]).resolve()
def files(src,k):
    result={}
    for folder,dirs,names in os.walk(src):
        dirs[:]=[x for x in dirs if x not in ['node_modules','__pycache__','.pytest_cache','py','env','.git'] and not (k=='db' and x=='lib' and Path(folder)==src)]
        for f in names:
            if f.endswith(('.pyc','.tsbuildinfo')):continue
            p=Path(folder)/f
            result[str(p.relative_to(src))]=p
    return result
def grade(d):
    src=d/'src'
    k='db' if (src/'run-tests.mjs').exists() else ('tags' if (src/'web').exists() else 'env')
    b=T/'base'/k
    x,y=files(b,k),files(src,k)
    out=T/'blind'/d.name
    out.mkdir(parents=True,exist_ok=True)
    result={'task':k,'files':{},'outside':[],'self':{},'external':{}}
    patch=[]
    roots={'db':('src/',),'env':('src/dotenv/','tests/'),'tags':('api/conduit/','web/src/','web/test/')}[k]
    for name in sorted(x.keys()|y.keys()):
        a=x[name].read_bytes() if name in x else b''
        z=y[name].read_bytes() if name in y else b''
        if name in x and name in y and a==z:continue
        if not name.startswith(roots):result['outside'].append(name)
        result['files'][name]=hashlib.sha256(z).hexdigest() if name in y else None
        patch.append('diff --git a/'+name+' b/'+name+'\n')
        if name not in x:patch.append('new file mode 100644\n')
        if name not in y:patch.append('deleted file mode 100644\n')
        for s in difflib.unified_diff(a.decode().splitlines(True),z.decode().splitlines(True),'a/'+name if name in x else '/dev/null','b/'+name if name in y else '/dev/null'):
            patch.append(s if s.endswith('\n') else s+'\n\\ No newline at end of file\n')
    (out/'diff.patch').write_text(''.join(patch))
    with tempfile.TemporaryDirectory(dir=T) as tmp:
        w=Path(tmp)/'src'
        shutil.copytree(b,w,symlinks=True,ignore=lambda folder,names: ['lib'] if k=='db' and Path(folder)==b else ['__pycache__','.pytest_cache'])
        for f in result['files']:
            target=w/f
            if f not in y:target.unlink()
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(y[f],target)
        def run(label,cmd,sub='.',external=False):
            env=os.environ.copy()
            if k=='env':env['PYTHONPATH']=str(w/'src')
            try:
                r=sp.run(cmd,cwd=w/sub,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,env=env,timeout=90)
                text=r.stdout;rc=r.returncode
            except sp.TimeoutExpired:rc=124;text='timeout'
            (out/label).write_text(text)
            result['external' if external else 'self'][label]=rc
            return text
        if k=='db':
            run('tsc',['node_modules/.bin/tsc'])
            run('tests',['node','run-tests.mjs'])
            text=run('hidden',['node',H/'db-check.mjs'],external=True)
        elif k=='env':
            cmd=['py/bin/python','-m','pytest','-q']
            suites=['tests/test_'+i+'.py' for i in ['main','parser','variables']]
            run('tests',cmd+suites)
            text=run('hidden',cmd+[T/'ref/env'/f for f in suites],external=True)
        else:
            run('api',['../env/bin/python','manage.py','test'],'api')
            run('web',['node','--test'],'web')
            text=run('hidden',['env/bin/python',H/'tags-check.py'],external=True)
        if k=='env':
            result['passes']=int((re.findall(r'(\d+) passed',text) or [0])[-1])
        else:
            result['passes']=len(re.findall(r'^PASS ',text,re.M))
        result['failed']=[s[:100] for s in text.splitlines() if s.startswith(('FAIL ','FAILED '))]
        result['target']={'env':198,'db':11,'tags':25}[k]
        result['automatic']=not any([*result['self'].values(),*result['external'].values(),result['outside']]) and result['passes']==result['target']
    (out/'result.json').write_text(json.dumps(result,indent=2))
for d in sorted(T.glob('??????????/meta')):
    if not (T/'blind'/d.parent.name/'result.json').exists():grade(d.parent)
