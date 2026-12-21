"""Run only on trusted local patches and dependencies in an isolated environment."""
from pathlib import Path
import json,shutil,subprocess,sys,tempfile
from delta import apply,sha
here=Path(__file__).resolve().parent
root,edits=map(lambda p:Path(p).resolve(),sys.argv[1:])
with tempfile.TemporaryDirectory(dir=root) as temp:
    work=Path(temp)
    for name in ('base','ref'):
        (work/name).symlink_to(root/name,target_is_directory=True)
    records={}
    assert not sys.flags.optimize
    assert len(list((here/'data').glob('*.json')))==18
    assert json.loads(subprocess.check_output(['node',here/'switch.cjs'],cwd=root/'base/tags/web'))==json.loads((here/'switch.json').read_text())['0base']
    for p in sorted((here/'data').glob('*.json')):
        d=json.loads(p.read_text())
        folder=work/str(d['order']).zfill(10)
        folder.mkdir()
        (folder/'meta').touch()
        src=folder/'src'
        shutil.copytree(root/'base'/d['task'],src,symlinks=True,ignore=shutil.ignore_patterns('node_modules','py','env','__pycache__','.pytest_cache'))
        apply(src,edits/p.name,d['grade']['files'])
        if d['task']=='tags':
            (src/'web/node_modules').symlink_to(root/'base/tags/web/node_modules',target_is_directory=True)
            result=json.loads(subprocess.check_output(['node',here/'switch.cjs'],cwd=src/'web'))
            assert result==json.loads((here/'switch.json').read_text())[p.stem.replace('-tags-','')]
            print('switch',p.stem,result['sent'])
        records[folder.name]=(p.stem,d['grade'],d['patch_sha256'])
    subprocess.run([sys.executable,here/'grade.py',work],check=True)
    for key,(name,expected,digest) in records.items():
        assert sha(work/'blind'/key/'diff.patch')==digest,name
        (root/'diffs').mkdir(exist_ok=True)
        shutil.copyfile(work/'blind'/key/'diff.patch',root/'diffs'/(name+'.patch'))
        got=json.loads((work/'blind'/key/'result.json').read_text())
        if got!=expected:
            raise ValueError((name,got,expected))
        print(name,got['passes'],got['automatic'])
