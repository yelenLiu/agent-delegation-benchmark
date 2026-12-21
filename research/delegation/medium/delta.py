"""Line operations against the pinned source. No deleted lines or context are stored."""
from pathlib import Path
import hashlib,json,difflib
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None

def encode(base,src,files,out):
    edits={}
    for name,expected in files.items():
        old,new=base/name,src/name
        assert sha(new)==expected
        a=old.read_text().splitlines(True) if old.exists() else []
        b=new.read_text().splitlines(True) if new.exists() else []
        edits[name]={'before':sha(old),'after':expected,'operations':[
            [i,j,b[l:r]] for op,i,j,l,r in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']}
    out.write_text(json.dumps(edits,ensure_ascii=False,indent=2)+'\n')

def apply(src,path,files):
    edits=json.loads(path.read_text())
    assert edits.keys()==files.keys()
    for name,e in edits.items():
        dst=src/name
        assert src.resolve() in dst.resolve().parents and sha(dst)==e['before']
        lines=dst.read_text().splitlines(True) if dst.exists() else []
        for start,end,insert in reversed(e['operations']):
            lines[start:end]=insert
        if e['after'] is None:
            dst.unlink()
        else:
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_text(''.join(lines))
        assert sha(dst)==files[name]==e['after']
