"""One SSH login launches bounded training and retains a read-only result tunnel."""
import base64,io,os,socket,subprocess,zipfile
from pathlib import Path
from prepare_pilot_server import package
ROOT=Path(__file__).resolve().parent

def deployment():
    blob,_=package();stream=io.BytesIO(blob)
    with zipfile.ZipFile(stream,'a',zipfile.ZIP_DEFLATED) as z:
        for name in ('run_training_pipeline.py','training_status_server.py'):z.writestr(name,(ROOT/name).read_bytes())
        allowed=z.namelist()
    script='''import io,os,shlex,subprocess,sys,time,zipfile
from pathlib import Path
root=Path.home()/'roblox-pd/director-v2-training-v2'
allowed=ALLOWED_FILES
with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as z:
 if set(z.namelist())!=set(allowed):raise RuntimeError('Unexpected files')
 for name in allowed:
  p=root/name
  if p.exists() and p.read_bytes()!=z.read(name):raise RuntimeError('Existing training experiment differs; preserved')
 for name in allowed:
  p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
env=Path.home()/'.conda/envs/buildmate-director-v2'
python=env/'bin/python'
if not python.is_file():raise RuntimeError('Prepared separate environment missing')
if (root/'teacher-v1/outputs/pipeline_status.json').exists():raise RuntimeError('Existing training results preserved; fetch before restart')
def launch(session,cmd):
 if subprocess.run(['tmux','has-session','-t',session],capture_output=True).returncode:subprocess.run(['tmux','new-session','-d','-s',session,cmd],check=True)
launch('director-v2-training-status-v2','python3 '+shlex.quote(str(root/'training_status_server.py')))
cmd='env CONDA_PREFIX='+shlex.quote(str(env))+' PATH='+shlex.quote(str(env/'bin')+':'+os.environ.get('PATH',''))+' '+shlex.quote(str(python))+' -u '+shlex.quote(str(root/'run_training_pipeline.py'))+' > '+shlex.quote(str(root/'pipeline.log'))+' 2>&1'
launch('director-v2-training-v2',cmd)
print('TRAINING_STARTED. Keep this window open for status access. Site is not changed.',flush=True)
while True:time.sleep(30)
'''.replace('ALLOWED_FILES',repr(allowed))
    compile(script,'training_deployment','exec')
    return stream.getvalue(),script

def main():
    with socket.socket() as s:s.bind(('127.0.0.1',8895))
    blob,script=deployment();encoded=base64.b64encode(script.encode()).decode()
    remote='python3 -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    host=os.environ.get('ROBLOX_SSH_TARGET','your-user@your-server.example')
    print('Starts two-step smoke, then ONE epoch only if the smoke gate passes. No site adoption.',flush=True)
    print('Enter Ubuntu password HERE. Do not send it to chat. Keep this window for results.',flush=True)
    with (ROOT/'teacher-v1/training_connection_v2.log').open('wb') as log:
        p=subprocess.Popen([str(ssh),'-T','-L','127.0.0.1:8895:127.0.0.1:8895','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30',host,remote],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            p.stdin.write(blob);p.stdin.close()
            for line in iter(p.stdout.readline,b''):
                log.write(line);log.flush();print(line.decode('utf-8',errors='replace').rstrip(),flush=True)
            code=p.wait()
        except KeyboardInterrupt:p.terminate();code=1
    if code:raise SystemExit('Connection ended. A started tmux job can continue; inspect before restarting.')

if __name__=='__main__':main()
