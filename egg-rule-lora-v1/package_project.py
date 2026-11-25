"""Package reviewed source/data/UI without runtime connection logs or model weights."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parent

def main():
    files={}
    for p in sorted(ROOT.iterdir()):
        if p.is_file() and (p.suffix in ('.py','.cmd','.sh','.md','.html') or p.name=='training_plan.json'):
            files['BUILD_MATE_EGG/'+p.name]=p.read_bytes()
    for directory in ('data','vendor','tokenizer','screenshots','evidence'):
        for p in sorted((ROOT/directory).rglob('*')):
            if p.is_file():files['BUILD_MATE_EGG/'+p.relative_to(ROOT).as_posix()]=p.read_bytes()
    manifest={'version':'0.7.0','files':[{'path':name,'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest()} for name,blob in sorted(files.items())]}
    files['PACKAGE_MANIFEST.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
    out=ROOT.parent/'BUILD_MATE_EGG_v0.7.zip'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,blob in sorted(files.items()):z.writestr(name,blob)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for row in manifest['files']:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
    print(json.dumps({'path':str(out),'bytes':out.stat().st_size,'files':len(files),'verified':True}))

if __name__=='__main__':main()
