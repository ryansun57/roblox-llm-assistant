"""Portable current service source, without binaries or school SSH destination.

Older release ZIPs are preserved. No upload or Git push is performed.
"""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parent
TEXT={'.py','.js','.cjs','.css','.html','.cmd','.txt','.md','.json','.jsonl','.sh','.luau','.rbxlx','.log'}
SAFE_LOGS={'regression.log','studio-runtime.log','portable-validation.log'}
def clean(p):
    blob=p.read_bytes()
    if p.suffix.lower() not in TEXT:return blob
    text=blob.decode('utf-8-sig')
    text=text.replace('your-user@your-server.example','your-user@your-server.example')
    text=text.replace('/home/YOUR_USER','/home/YOUR_USER')
    text=text.replace('your-server.example','your-server.example').replace('your-server.example','your-server.example')
    text=text.replace(str(ROOT.parent),'[LOCAL_WORKSPACE]').replace(str(ROOT.parent).replace('\\','/'),'[LOCAL_WORKSPACE]')
    if p.name=='connect_model.py':
        text=text.replace("default='your-user@your-server.example'","default=os.environ.get('ROBLOX_SSH_TARGET')")
        text=text.replace('args=p.parse_args()',"args=p.parse_args()\n    if not args.host:raise RuntimeError('Set ROBLOX_SSH_TARGET or pass --host user@your-server')")
    return text.encode('utf-8')
def main():
    selected=set()
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix in TEXT and not p.name.endswith('.log'):selected.add(p)
    for directory in ('assets','data','rule_support','model-bridge','game-kit','prompts','full-guides','evidence/egg-rescue-20261214'):
        for p in (ROOT/directory).rglob('*'):
            if not p.is_file() or '__pycache__' in p.parts:continue
            if p.name in {'09-luau-code.jpg','01-home.jpg','07-rule-chat.jpg','08-llm-chat.jpg'}:continue
            if p.suffix=='.log' and p.name not in SAFE_LOGS:continue
            if p.suffix in TEXT|{'.png','.jpg'} and p.name not in {'app.pid'}:selected.add(p)
    entries={'BUILD_MATE/'+p.relative_to(ROOT).as_posix():clean(p) for p in sorted(selected)}
    entries['START_HERE.txt']=('BUILD MATE v0.9.7\n\n'
      'Windows Python 3: BUILD_MATE/START_APP.cmd\n'
      'Open http://127.0.0.1:8870/#build\n'
      'Game only: open BUILD_MATE/game-kit/egg-rescue/studio/EggRescue_Stage6.rbxlx in Roblox Studio. No Python needed for the game.\n'
      'AI chat needs the existing Qwen server. Configure ROBLOX_SSH_TARGET=user@server before running CONNECT_MODEL.cmd.\n'
      'No model weights, API keys, SSH credentials, school destination or executables are included.\n'
      'Studio two-client ownership/reward/income isolation and iPhone XR simulated touch checks recorded. Native menu reset, carrying/hatching death, leave cleanup and same simulated user in a fresh server were verified. Actual phone, same-user same-server reconnect and published-server network-disconnect tests remain pending.\n').encode('utf-8')
    manifest={'version':'0.9.7','created_utc':datetime.now(timezone.utc).isoformat(),'files':[
        {'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(entries.items())]}
    entries['PACKAGE_MANIFEST.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8')
    out=ROOT.parent/'output/game-build/BUILD_MATE_Service_v0.9.7.zip';out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in entries.items():z.writestr(name,data)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(r['path'])).hexdigest()==r['sha256'] for r in manifest['files'])
        assert all(b'your-user@your-server.example' not in data for data in entries.values())
        assert 'BUILD_MATE/build_consult.py' in z.namelist() and 'BUILD_MATE/build_project.py' in z.namelist()
    out.with_suffix('.zip.sha256').write_text(hashlib.sha256(out.read_bytes()).hexdigest()+'  '+out.name+'\n')
    print(json.dumps({'file':str(out),'bytes':out.stat().st_size,'entries':len(entries),'verified':True}))
if __name__=='__main__':main()
