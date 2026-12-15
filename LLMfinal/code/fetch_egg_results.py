"""Read only this user's completed experiment JSON results over one interactive SSH session."""
import base64,io,json,os,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REMOTE="""import base64,io,zipfile
from pathlib import Path
root=Path.home()/'roblox-pd/egg-rule-lora-v1'
names=['pipeline_status.json','outputs/selected.json']
for n in (1,2,3):
 for name in ('manifest.json','selection_eval.json','selection_summary.json','final_eval.json','final_summary.json','hard_case_review.json','loss_history.json'):
  names.append(f'outputs/round-{n:02d}/'+name)
buffer=io.BytesIO()
with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
 for name in names:
  p=root/name
  if p.is_file():z.writestr(name,p.read_bytes())
print('EGG_RESULTS_ZIP='+base64.b64encode(buffer.getvalue()).decode(),flush=True)
"""
def main():
 ssh=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/OpenSSH/ssh.exe'
 command='python3 -c "import base64;exec(base64.b64decode(\''+base64.b64encode(REMOTE.encode()).decode()+'\'))"'
 print('Enter Ubuntu password in THIS window. It is not saved. This only downloads completed result JSON files.',flush=True)
 log=ROOT/'egg_result_connection.log'
 with log.open('wb') as output:result=subprocess.run([str(ssh),'-T','-o','StrictHostKeyChecking=yes','your-user@your-server.example',command],stdout=output)
 line=next((s for s in log.read_text(encoding='utf-8',errors='replace').splitlines() if s.startswith('EGG_RESULTS_ZIP=')),None)
 if result.returncode or not line:raise RuntimeError('Results download failed; no training was restarted.')
 dest=ROOT/'evidence/egg-lora-v1/server';dest.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(io.BytesIO(base64.b64decode(line.split('=',1)[1]))) as z:
  for name in z.namelist():
   p=Path(name)
   if p.is_absolute() or '..' in p.parts or p.suffix!='.json':raise ValueError('Unexpected result path')
   data=z.read(name);json.loads(data);target=dest/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 print('RESULTS_DOWNLOADED. Return to Codex.',flush=True)
if __name__=='__main__':main()
