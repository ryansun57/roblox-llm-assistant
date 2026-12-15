"""Deploy a finite answer comparison; existing training and website stay intact."""
import base64,io,os,socket,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FILES=['evaluate_teacher.py','evaluation_status_server.py','train_teacher.py','audit_teacher.py','comparison_common.py',
       'teacher-v1/data/val.jsonl','teacher-v1/tokenizer_source.json',
       'data/development_cases.json','data/context_documents.json','data/comparison_protocol.json']

def deployment():
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for name in FILES:z.writestr(name,(ROOT/name).read_bytes())
    script='''import io,os,shlex,subprocess,sys,time,zipfile
from pathlib import Path
root=Path.home()/'roblox-pd/director-v2-evaluation-v1'
allowed=ALLOWED_FILES
with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as z:
 if set(z.namelist())!=set(allowed):raise RuntimeError('Unexpected evaluation files')
 for name in allowed:
  p=root/name
  if p.exists() and p.read_bytes()!=z.read(name):raise RuntimeError('Existing evaluation differs; preserved')
 for name in allowed:
  p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
env=Path.home()/'.conda/envs/buildmate-director-v2';python=env/'bin/python'
if not python.is_file():raise RuntimeError('Separate environment missing')
if (root/'outputs/evaluation_status.json').exists():raise RuntimeError('Existing evaluation status preserved; inspect before restarting')
(root/'outputs').mkdir(exist_ok=True)
def launch(session,cmd):
 if subprocess.run(['tmux','has-session','-t',session],capture_output=True).returncode:subprocess.run(['tmux','new-session','-d','-s',session,cmd],check=True)
launch('director-v2-evaluation-status-v1','python3 '+shlex.quote(str(root/'evaluation_status_server.py')))
cmd='env CONDA_PREFIX='+shlex.quote(str(env))+' PATH='+shlex.quote(str(env/'bin')+':'+os.environ.get('PATH',''))+' TORCHINDUCTOR_CACHE_DIR='+shlex.quote(str(root/'compile-cache'))+' '+shlex.quote(str(python))+' -u '+shlex.quote(str(root/'evaluate_teacher.py'))+' > '+shlex.quote(str(root/'outputs/evaluation.log'))+' 2>&1'
launch('director-v2-evaluation-v1',cmd)
print('EVALUATION_STARTED. Keep this window for results. No training or site change.',flush=True)
while True:time.sleep(30)
'''.replace('ALLOWED_FILES',repr(FILES))
    compile(script,'evaluation_deployment','exec');return stream.getvalue(),script

def main():
    with socket.socket() as s:s.bind(('127.0.0.1',8896))
    blob,script=deployment();encoded=base64.b64encode(script.encode()).decode()
    remote='python3 -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    host=os.environ.get('ROBLOX_SSH_TARGET','your-user@your-server.example')
    print('Generates 30 pairs with the same 4B base, prompts, token IDs, and greedy settings.',flush=True)
    print('Enter Ubuntu password HERE. No password is saved. Keep this window open.',flush=True)
    with (ROOT/'teacher-v1/evaluation_connection.log').open('wb') as log:
        p=subprocess.Popen([str(ssh),'-T','-L','127.0.0.1:8896:127.0.0.1:8896','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30',host,remote],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            p.stdin.write(blob);p.stdin.close()
            for line in iter(p.stdout.readline,b''):
                log.write(line);log.flush();print(line.decode('utf-8',errors='replace').rstrip(),flush=True)
            code=p.wait()
        except KeyboardInterrupt:p.terminate();code=1
    if code:raise SystemExit('Connection ended. Started evaluation may continue; do not launch duplicate jobs.')

if __name__=='__main__':main()
