"""Bounded smoke -> verified one-epoch pilot. Never deploy, kill jobs, or retry."""
import json,math,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'teacher-v1/outputs'

def update(**fields):
    p=OUT/'pipeline_status.json';current=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    current.update(fields,updated_utc=datetime.now(timezone.utc).isoformat(),adapter_applied=False,other_jobs_modified=False)
    p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix('.tmp');t.write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)

def smoke_gate(manifest,history,probe):
    if manifest.get('status')!='smoke_complete':raise ValueError('Smoke did not complete')
    losses=[float(r['loss']) for r in history if 'loss' in r]
    grads=[float(r['grad_norm']) for r in history if 'grad_norm' in r]
    if len(losses)!=2 or not all(math.isfinite(x) and x>0 for x in losses):raise ValueError('Smoke losses missing or nonfinite')
    if not grads or not all(math.isfinite(x) for x in grads) or not any(x>0 for x in grads):raise ValueError('Smoke gradients missing or invalid')
    if not 0<manifest.get('peak_reserved_mib',0)<=7168:raise ValueError('Smoke exceeded 7 GiB process memory budget')
    if not isinstance(probe.get('answer'),str) or not probe['answer'].strip():raise ValueError('Train-to-inference probe failed')
    return {'losses':losses,'grad_norms':grads,'peak_reserved_mib':manifest['peak_reserved_mib'],'probe_answer':probe['answer']}

def main():
    if (OUT/'pipeline_status.json').exists():raise RuntimeError('Existing pipeline status preserved; no automatic restart')
    os.environ['TORCHINDUCTOR_CACHE_DIR']=str(ROOT/'compile-cache')
    update(status='running',stage='smoke')
    try:
        def launch(smoke):
            cmd=[sys.executable,'-u',str(ROOT/'train_teacher.py'),'--train','--isolated-env']+(['--smoke'] if smoke else [])
            with (OUT/('smoke.log' if smoke else 'pilot.log')).open('wb') as log:
                code=subprocess.call(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=ROOT)
            if code:raise RuntimeError(('Smoke' if smoke else 'Pilot')+' subprocess failed; inspect its preserved log')
        launch(True)
        def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
        metrics=smoke_gate(read('smoke-v1/manifest.json'),read('smoke-v1/loss_history.json'),read('smoke-v1/generation_probe.json'))
        update(stage='pilot',smoke_gate='pass',smoke_metrics=metrics)
        # The pilot performs a fresh GPU ownership/free-memory check after smoke exits.
        launch(False)
        pilot=read('pilot-v1/manifest.json')
        if pilot.get('status')!='trained_pending_evaluation':raise RuntimeError('Pilot completion not confirmed')
        update(status='trained_pending_evaluation',stage='complete',pilot_manifest=pilot)
    except BaseException as e:
        update(status='failed',stage='stopped',error=type(e).__name__+': '+str(e)[:500]);raise

if __name__=='__main__':main()
