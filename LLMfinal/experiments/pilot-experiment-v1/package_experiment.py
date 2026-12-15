"""Package frozen experiment sources/data, not weights, caches or future outputs."""
import hashlib
import json
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parent

def main():
    target=ROOT.parent/'roblox-pilot-experiment-v1.zip'
    if target.exists(): raise SystemExit('Existing archive preserved')
    files=[]
    for pattern in ['*.py','*.md','selection_report.json','preflight_report.json','src/*.py','data/*.json','data/*.jsonl','evidence/*.json']:
        files.extend(ROOT.glob(pattern))
    files=sorted(set(p for p in files if p.is_file()))
    manifest={'version':'pilot-experiment-v1','files':[{'path':p.relative_to(ROOT).as_posix(),
        'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for path in files: z.write(path,path.relative_to(ROOT).as_posix())
        z.writestr('PACKAGE_MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for row in manifest['files']:
            blob=z.read(row['path'])
            assert len(blob)==row['bytes'] and hashlib.sha256(blob).hexdigest()==row['sha256']
    checksum=hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix('.zip.sha256').write_text(checksum+'  '+target.name+'\n',encoding='ascii')
    print(f'ZIP verified: {len(files)} files, {target.stat().st_size} bytes, SHA256 {checksum}')
    print(target)

if __name__=='__main__': main()
