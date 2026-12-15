"""Deploy immutable comparison files and start isolated inference after SSH login."""
import base64,io,json,os,socket,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FILES=['comparison_common.py','run_candidate.py','status_server.py','data/development_cases.json','data/context_documents.json','data/comparison_protocol.json']
def main():
    with socket.socket() as check:check.bind(('127.0.0.1',8893))
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for name in FILES:z.writestr(name,(ROOT/name).read_bytes())
    bootstrap='''import base64,io,json,subprocess,sys,time,urllib.request,zipfile
from pathlib import Path
root=Path.home()/'roblox-pd/director-v2-compare-v1'
allowed={'comparison_common.py','run_candidate.py','status_server.py','data/development_cases.json','data/context_documents.json','data/comparison_protocol.json'}
with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as z:
 if set(z.namelist())!=allowed:raise ValueError('Unexpected deployment file')
 for name in allowed:
  p=root/name;blob=z.read(name)
  if p.exists() and p.read_bytes()!=blob:raise ValueError('Existing experiment version differs; preserve it')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
python=Path.home()/'.conda/envs/roblox-pd/bin/python'
if not python.is_file():raise RuntimeError('Reviewed Python environment not found')
def launch(session,command):
 if subprocess.run(['tmux','has-session','-t',session],capture_output=True).returncode:
  subprocess.run(['tmux','new-session','-d','-s',session,command],check=True)
import shlex
launch('director-v2-status-v1','python3 '+shlex.quote(str(root/'status_server.py')))
state=root/'outputs/comparison_status.json'
if not state.exists():
 command=shlex.quote(str(python))+' -u '+shlex.quote(str(root/'run_candidate.py'))+' > '+shlex.quote(str(root/'comparison.log'))+' 2>&1'
 launch('director-v2-compare-v1',command)
print('COMPARISON_STARTED. No training or automatic adoption. Keep this window for status access.',flush=True)
while True:time.sleep(30)
'''
    encoded=base64.b64encode(bootstrap.encode()).decode()
    command='python3 -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    host=os.environ.get('ROBLOX_SSH_TARGET','your-user@your-server.example')
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    print('Runs the 4B comparison in a NEW directory. Existing 3B/site remain unchanged.',flush=True)
    print('Enter the Ubuntu password HERE if requested. No password is saved.',flush=True)
    out=ROOT/'evidence';out.mkdir(exist_ok=True)
    with (out/'comparison_connection.log').open('wb') as log:
        process=subprocess.Popen([str(ssh),'-T','-L','127.0.0.1:8893:127.0.0.1:8893','-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30',host,command],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            process.stdin.write(stream.getvalue());process.stdin.close()
            for line in iter(process.stdout.readline,b''):
                log.write(line);log.flush();print(line.decode('utf-8',errors='replace').rstrip(),flush=True)
            result=process.wait()
        except KeyboardInterrupt:process.terminate();result=1
    if result:raise SystemExit('Connection ended. A started tmux experiment may still continue; inspect status before restarting.')
if __name__=='__main__':main()
