"""Run the isolated trial only when explicitly invoked on the allocated GPU server."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent

def main():
    status_path=ROOT/'pipeline_status.json'
    if status_path.exists(): raise SystemExit('Existing pipeline status preserved. Inspect it before retrying individual stages.')
    log_path=ROOT/'experiment.log'
    if log_path.exists(): raise SystemExit('Existing log preserved. Use a fresh experiment directory.')
    stages=[('data_check',['src/train.py','--check-data']),('train',['src/train.py']),
            ('evaluate',['src/evaluate.py']),('scorecard',['make_quality_scorecard.py'])]
    state={'experiment':'pilot-experiment-v1','status':'running','stage':None,
           'cuda_visible_devices':os.environ.get('CUDA_VISIBLE_DEVICES'),'completed':[]}
    def save():
        state['updated_at_utc']=datetime.now(timezone.utc).isoformat()
        status_path.write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8')
    with log_path.open('x',encoding='utf-8') as log:
        for name,args in stages:
            state['stage']=name; save()
            print('Starting:',name,flush=True)
            log.write('\nSTAGE '+name+'\n'); log.flush()
            try:
                result=subprocess.run([sys.executable,'-u',*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            except BaseException as exc:
                state.update(status='interrupted_or_failed',error=str(exc)); save(); raise
            if result.returncode:
                state.update(status='failed',returncode=result.returncode); save()
                raise SystemExit(f'{name} failed; see {log_path}')
            state['completed'].append(name); save()
    state.update(status='complete',stage=None); save()
    print('Trial complete. Review outputs and blank quality scorecard before claiming improvement.')

if __name__=='__main__': main()
