"""One SSH authentication for a read-only preflight. Never writes remote files."""
import base64,json,os,subprocess
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def main():
    source=base64.b64encode((ROOT/'remote_preflight.py').read_bytes()).decode()
    inner="import base64;exec(base64.b64decode('"+source+"'))"
    script="from pathlib import Path;import subprocess,sys; p=Path.home()/'.conda/envs/roblox-pd/bin/python';sys.exit(subprocess.call([str(p) if p.is_file() else 'python3','-c',"+repr(inner)+"]))"
    encoded=base64.b64encode(script.encode()).decode()
    remote='python3 -c "import base64;exec(base64.b64decode(\''+encoded+'\'))"'
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    host=os.environ.get('ROBLOX_SSH_TARGET','your-user@your-server.example')
    print('READ-ONLY GPU/environment check. No installation, training, or job termination.',flush=True)
    print('Enter the Ubuntu password in THIS window if prompted. Do not send it to chat.',flush=True)
    output=ROOT/'evidence';output.mkdir(exist_ok=True)
    result=subprocess.run([str(ssh),'-T',host,remote],stdout=subprocess.PIPE)
    if result.returncode:raise SystemExit('SSH check failed. Nothing was installed.')
    data=json.loads(result.stdout.decode('utf-8'))
    data['checked_utc']=datetime.now(timezone.utc).isoformat()
    (output/'server_preflight.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PREFLIGHT_DONE. Return to Codex.',flush=True)

if __name__=='__main__':main()
