"""One interactive SSH authentication deploys the local-model helper and holds its tunnel."""
import argparse
import base64
from io import BytesIO
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parent
FILES=('remote_model_server.py','serve.py','start_model.sh')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host',default=os.environ.get('ROBLOX_SSH_TARGET'))
    args=p.parse_args()
    if not args.host:raise RuntimeError('Set ROBLOX_SSH_TARGET or pass --host user@your-server')
    ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
    if not ssh.is_file():raise RuntimeError('Windows OpenSSH client not found')
    s=socket.socket()
    try:s.bind(('127.0.0.1',8080))
    except OSError:raise RuntimeError('Local port 8080 is in use. Close the existing model tunnel before reconnecting.')
    finally:s.close()
    buf=BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for name in FILES:z.writestr(name,(ROOT/name).read_bytes())
    bootstrap='''import io,sys,zipfile,subprocess,time
from pathlib import Path
dest=Path.home()/'roblox-pd/buildmate-model-v01'
data=sys.stdin.buffer.read()
with zipfile.ZipFile(io.BytesIO(data)) as z:
    allowed={'remote_model_server.py','serve.py','start_model.sh'}
    if set(z.namelist())!=allowed:raise ValueError('Unexpected package entries')
    dest.mkdir(parents=True,exist_ok=True)
    for name in allowed:
        target=dest/name
        content=z.read(name)
        if target.exists() and target.read_bytes()!=content:raise ValueError('Existing helper version differs; preserve it and use a new version directory.')
        target.write_bytes(content)
subprocess.run(['bash',str(dest/'start_model.sh')],check=True,stdin=subprocess.DEVNULL)
print('MODEL_AND_TUNNEL_READY',flush=True)
while True:time.sleep(30)
'''
    encoded=base64.b64encode(bootstrap.encode()).decode()
    remote=f'python3 -c "import base64;exec(base64.b64decode(\'{encoded}\'))"'
    status=ROOT/'model_connection_status.json'
    def save(state,**extra):status.write_text(json.dumps({'status':state,**extra},indent=2)+'\n')
    save('connecting')
    print('Enter the Ubuntu SSH password in THIS window. It is not saved.',flush=True)
    print('Keep this window open while using the model. Ctrl+C disconnects the tunnel.',flush=True)
    command=[str(ssh),'-T','-L','127.0.0.1:8080:127.0.0.1:8080','-o','ExitOnForwardFailure=yes',
        '-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=30',args.host,remote]
    with (ROOT/'model_connection.log').open('ab') as log:
        log_start=log.tell()
        process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=log)
        try:
            process.stdin.write(buf.getvalue());process.stdin.close()
            connected=False
            while process.poll() is None:
                with (ROOT/'model_connection.log').open('rb') as reader:
                    reader.seek(log_start)
                    remote_ready=b'MODEL_AND_TUNNEL_READY' in reader.read()
                if not connected and remote_ready:
                    try:
                        with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2) as r:health=json.load(r)
                        if health.get('app')=='buildmate-v01':
                            connected=True;save('connected',model=health.get('base_model'))
                            print('CONNECTED. Use Development Questions in the app.',flush=True)
                    except (OSError,ValueError):pass
                time.sleep(2)
            save('disconnected',exit_code=process.returncode)
            if process.returncode:print('Connection failed. See model_connection.log.',flush=True)
        except KeyboardInterrupt:
            process.terminate();process.wait(timeout=10);save('disconnected')

if __name__=='__main__':main()
