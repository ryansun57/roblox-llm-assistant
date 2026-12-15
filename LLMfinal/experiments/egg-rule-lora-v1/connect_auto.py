"""Authenticate once, deploy the reviewed job, and hold a read-only status tunnel.
Training stays in tmux when this Windows connection closes. No Codex calls are needed.
"""
import base64,json,os,socket,subprocess,time,zipfile
from io import BytesIO
from pathlib import Path

ROOT=Path(__file__).resolve().parent
FILES=('interpreter.py','train_round.py','evaluate_round.py','auto_run.py','status_server.py',
       'review_round.py','rule_model_server.py','start_rule_model.sh','training_plan.json',
       'test_auto.py','test_interpreter.py','data/rules.json','data/teacher_cases.jsonl',
       'data/train.jsonl','data/val.jsonl','data/frozen_eval.json','data/token_audit.json','data/quality_review.json')

def main():
    check=socket.socket()
    try:check.bind(('127.0.0.1',8892))
    except OSError:raise RuntimeError('Status port 8892 is already in use. Reuse the existing automatic-job window.')
    finally:check.close()
    stream=BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for name in FILES:z.writestr(name,(ROOT/name).read_bytes())
    bootstrap='''import io,json,subprocess,sys,time,zipfile
from pathlib import Path
root=Path.home()/'roblox-pd/egg-rule-lora-v1'
data=sys.stdin.buffer.read()
with zipfile.ZipFile(io.BytesIO(data)) as z:
 for name in z.namelist():
  if name.startswith('/') or '..' in Path(name).parts:raise ValueError('Unsafe archive path')
  target=root/name;content=z.read(name)
  if target.exists() and target.read_bytes()!=content:raise ValueError('Existing version differs. Preserve the previous run and deploy a new version directory.')
  target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
python='/home/YOUR_USER/.conda/envs/roblox-pd/bin/python'
subprocess.run([python,'-m','unittest','discover','-s',str(root),'-p','test_*.py','-q'],check=True)
# Installation/login metadata only; never read token files or invoke a paid generation.
codex={}
for key,cmd in [('version','codex --version'),('login','codex login status')]:
 try:
  p=subprocess.run(['bash','-lic',cmd],capture_output=True,text=True,timeout=20)
  codex[key]={'returncode':p.returncode,'output':(p.stdout+' '+p.stderr)[:600]}
 except subprocess.TimeoutExpired:codex[key]={'error':'status query timeout'}
print('CODEX_CHECK_JSON='+json.dumps(codex),flush=True)
session='egg-rule-auto-v1'
if subprocess.run(['tmux','has-session','-t',session],capture_output=True).returncode:
 status=root/'pipeline_status.json'
 if status.exists():raise RuntimeError('Previous automatic run ended; inspect its status rather than overwriting it.')
 cmd='source /opt/miniforge3/etc/profile.d/conda.sh && conda activate /home/YOUR_USER/.conda/envs/roblox-pd && python -u /home/YOUR_USER/roblox-pd/egg-rule-lora-v1/auto_run.py > /home/YOUR_USER/roblox-pd/egg-rule-lora-v1/auto_launcher.log 2>&1'
 subprocess.run(['tmux','new-session','-d','-s',session,'bash','-lc',cmd],check=True)
print('EGG_AUTO_READY',flush=True)
while True:
 status=root/'pipeline_status.json'
 if status.exists():print('JOB_STATUS_JSON='+status.read_text().replace('\\n',' '),flush=True)
 time.sleep(30)
'''
    encoded=base64.b64encode(bootstrap.encode()).decode()
    command='python3 -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    print('Enter the Ubuntu SSH password in THIS window. It is not saved.',flush=True)
    print('Server waits up to 24 hours for the GPU, then runs at most 3 learning rounds. Other users jobs are not stopped.',flush=True)
    print('The model service pauses during GPU training and restores afterward. Keep this window for live status; closing it does not stop tmux.',flush=True)
    log=ROOT/'auto_connection.log'
    with log.open('wb') as output:
        process=subprocess.Popen([str(ssh),'-T','-L','127.0.0.1:8892:127.0.0.1:8892','-o','ExitOnForwardFailure=yes','-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=30','your-user@your-server.example',command],stdin=subprocess.PIPE,stdout=output)
        process.stdin.write(stream.getvalue());process.stdin.close();announced=False
        try:
            while process.poll() is None:
                text=log.read_text(encoding='utf-8',errors='replace')
                for line in text.splitlines():
                    if line.startswith('JOB_STATUS_JSON='):
                        try:(ROOT/'remote_status.json').write_text(json.dumps(json.loads(line.split('=',1)[1]),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                        except ValueError:pass
                    if line.startswith('CODEX_CHECK_JSON='):
                        (ROOT/'codex_server_check.json').write_text(json.dumps(json.loads(line.split('=',1)[1]),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                if not announced and 'EGG_AUTO_READY' in text:
                    announced=True
                    print('AUTO JOB STARTED. Return to Codex to verify the actual server status.',flush=True)
                    (ROOT/'auto_connection.json').write_text(json.dumps({'ssh_connected':True,'remote_session':'egg-rule-auto-v1','status_url':'http://127.0.0.1:8892/status','runtime_status_verified':False},indent=2)+'\n',encoding='utf-8')
                time.sleep(2)
            print('SSH connection closed. Check auto_connection.log. A launched tmux job can remain active.',flush=True)
        except KeyboardInterrupt:process.terminate();process.wait(timeout=10)

if __name__=='__main__':main()
