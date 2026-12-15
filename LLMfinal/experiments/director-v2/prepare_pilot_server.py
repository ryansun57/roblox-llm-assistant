"""Upload the reviewed pilot and prepare a separate environment. No GPU training."""
import base64,io,json,os,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent

BOOTSTRAP='''import io,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path
root=Path.home()/'roblox-pd/director-v2-teacher-v2'
allowed=ALLOWED_FILES
with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as z:
 if set(z.namelist())!=set(allowed):raise ValueError('Unexpected pilot files')
 # Validate every existing file before writing any changed content.
 for name in allowed:
  p=root/name
  if p.exists() and p.read_bytes()!=z.read(name):raise RuntimeError('Existing experiment differs; preserved')
 for name in allowed:
  p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
source=Path.home()/'.conda/envs/roblox-pd'
target=Path.home()/'.conda/envs/buildmate-director-v2'
conda=shutil.which('conda') or '/opt/miniforge3/bin/conda'
if not (source/'bin/python').is_file():raise RuntimeError('Source environment missing')
if not target.exists():
 print('Creating a separate clone; serving packages are not modified.',flush=True)
 subprocess.run([conda,'create','--prefix',str(target),'--clone',str(source),'--offline','--yes'],check=True,stdout=sys.stderr)
python=target/'bin/python'
if not python.is_file():raise RuntimeError('Separate environment incomplete; inspect before retrying')
diagnostic="import inspect,json,transformers;from transformers import AutoTokenizer;t=AutoTokenizer.from_pretrained('teacher-v1/tokenizer',local_files_only=True);m=[{'role':'user','content':'hello'},{'role':'assistant','content':'world'}];a=t.apply_chat_template(m,tokenize=True,return_dict=False);b=t.apply_chat_template(m[:-1],tokenize=True,add_generation_prompt=True,return_dict=False);print(json.dumps({'transformers':transformers.__version__,'default_type':type(t.apply_chat_template(m,tokenize=True)).__name__,'explicit_type':type(a).__name__,'prefix_match':a[:len(b)]==b}))"
subprocess.run([str(python),'-c',diagnostic],check=True,cwd=root)
subprocess.run([str(python),str(root/'audit_teacher.py')],check=True,cwd=root)
subprocess.run([str(python),str(root/'train_teacher.py')],check=True,cwd=root)
probe=subprocess.check_output([str(python),str(root/'remote_preflight.py')],cwd=root,text=True)
print('PILOT_PREFLIGHT_JSON_BEGIN',flush=True)
print(probe,flush=True)
print('PILOT_PREFLIGHT_JSON_END',flush=True)
print('PILOT_PREPARED. No GPU model loaded, training started, or site changed.',flush=True)
'''

def package():
    files=['audit_teacher.py','train_teacher.py','remote_preflight.py',
           *['teacher-v1/'+n for n in ('token_audit.json','content_review.json','training_plan.json','tokenizer_source.json','data/train.jsonl','data/val.jsonl','data/manifest.json')]]
    files += ['teacher-v1/tokenizer/'+p.name for p in (ROOT/'teacher-v1/tokenizer').iterdir() if p.is_file()]
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for name in files:z.writestr(name,(ROOT/name).read_bytes())
    script=BOOTSTRAP.replace('ALLOWED_FILES',repr(files))
    compile(script,'remote_pilot_preparation','exec')
    return stream.getvalue(),script

def main():
    blob,script=package();encoded=base64.b64encode(script.encode()).decode()
    command='python3 -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    host=os.environ.get('ROBLOX_SSH_TARGET','your-user@your-server.example')
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    print('Copies reviewed data, clones a separate conda environment, and runs CPU audits only.',flush=True)
    print('Enter Ubuntu password HERE if requested. No password is saved. No training.',flush=True)
    result=subprocess.run([str(ssh),'-T','-o','ServerAliveInterval=30',host,command],input=blob,stdout=subprocess.PIPE)
    out=ROOT/'teacher-v1';log=result.stdout.decode('utf-8',errors='replace')
    (out/'server_prepare_v2.log').write_text(log,encoding='utf-8')
    if result.returncode:raise SystemExit('Preparation failed; log preserved. No training was requested.')
    begin='PILOT_PREFLIGHT_JSON_BEGIN\n';end='PILOT_PREFLIGHT_JSON_END'
    data=json.loads(log.split(begin,1)[1].split(end,1)[0])
    (out/'server_preflight.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PILOT_PREPARED. Return to Codex. No training started.',flush=True)

if __name__=='__main__':main()
