"""GPU wait -> bounded QLoRA rounds -> train-only hard-case mining -> final fixed evaluation.
No Codex/API calls. Never signals another user's process or changes the fixed evaluation set.
"""
from datetime import datetime,timezone
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from train_round import ROOT,save

def now():return datetime.now(timezone.utc).isoformat()

def gpu_snapshot():
    free=int(subprocess.check_output(['nvidia-smi','--id=0','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True).strip())
    rows=subprocess.check_output(['nvidia-smi','--id=0','--query-compute-apps=pid,used_memory','--format=csv,noheader,nounits'],text=True).strip()
    mine=0;other=[]
    for line in rows.splitlines():
        try:
            pid,memory=(int(s.strip()) for s in line.split(','))
            uid=int(subprocess.check_output(['ps','-p',str(pid),'-o','uid='],text=True).strip())
            args=subprocess.check_output(['ps','-p',str(pid),'-o','args='],text=True)
            if uid==os.getuid() and any(name in args for name in ('/buildmate-model-v01/remote_model_server.py','/egg-rule-lora-v1/rule_model_server.py')):mine+=memory
            else:other.append({'pid':pid,'memory_mib':memory})
        except (ValueError,subprocess.CalledProcessError):
            other.append({'pid':'unknown','memory_mib':0})
    return {'free_mib':free,'own_model_mib':mine,'other_gpu_processes':other}

def reweight(original,failed_ids):
    # Only known training examples may be duplicated, never validation or fixed-eval cases.
    known={r['id'] for r in original}
    if not set(failed_ids)<=known:raise ValueError('Attempt to mine held-out examples')
    return original+[r for r in original if r['id'] in failed_ids]*2

def select_best(scores):
    return max(scores,key=lambda x:(x['finetuned']['correct'],x['finetuned']['valid'],-x['round']))

def adoption_ok(final,best):
    f,b=final['finetuned'],final['base']
    return (f['correct']>b['correct'] and f['valid']==f['count'] and f['correct']/f['count']>=0.9
            and best['finetuned']['correct']>=best['base']['correct']
            and best['finetuned']['correct']/best['finetuned']['count']>=0.85)

def main():
    import threading
    from status_server import serve
    threading.Thread(target=serve,daemon=True).start()
    plan=json.loads((ROOT/'training_plan.json').read_text(encoding='utf-8'))
    review=json.loads((ROOT/'data/quality_review.json').read_text(encoding='utf-8'))
    if review.get('status')!='approved_for_pilot':raise RuntimeError('Pilot data not reviewed')
    for name,digest in review['sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Reviewed data changed: '+name)
    path=ROOT/'pipeline_status.json'
    if path.exists():raise RuntimeError('Existing background run preserved; inspect state before restarting')
    state={'status':'waiting_gpu','stage':'gpu_wait','started_utc':now(),'codex_calls':0,'rounds':[],'other_jobs_modified':False}
    def update(**fields):state.update(fields,updated_utc=now());save(path,state)
    update();deadline=time.time()+plan['wait_gpu_hours']*3600
    while time.time()<deadline:
        if (ROOT/'STOP').exists():update(status='stopped');return
        snapshot=gpu_snapshot();update(gpu=snapshot)
        if not snapshot['other_gpu_processes'] and snapshot['free_mib']+snapshot['own_model_mib']>=plan['minimum_free_mib']:break
        time.sleep(plan['poll_seconds'])
    else:update(status='gpu_wait_expired');return
    restore=False
    for session in ('buildmate-model-v01','egg-rule-model-v1'):
        if subprocess.run(['tmux','has-session','-t',session],capture_output=True).returncode==0:
            restore=True;subprocess.run(['tmux','kill-session','-t',session],check=True)
    update(status='running',stage='release_own_inference_model')
    for _ in range(30):
        if gpu_snapshot()['free_mib']>=plan['minimum_free_mib']:break
        time.sleep(1)
    try:
        original=[json.loads(s) for s in (ROOT/'data/train.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
        data=original;previous=None;scores=[]
        for number in range(1,plan['max_rounds']+1):
            if (ROOT/'STOP').exists():update(status='stopped');return
            snapshot=gpu_snapshot()
            if snapshot['other_gpu_processes'] or snapshot['free_mib']<plan['minimum_free_mib']:raise RuntimeError('GPU no longer allocated exclusively; stop without modifying other jobs')
            directory=ROOT/'outputs'/f'round-{number:02d}'
            train_file=ROOT/'data'/f'round-{number:02d}-train.jsonl'
            train_file.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in data),encoding='utf-8')
            for stage,command in [('train',['train_round.py','--round-dir',str(directory),'--train-file',str(train_file)]),('selection_evaluation',['evaluate_round.py','--round-dir',str(directory)])]:
                update(stage=stage,active_round=number)
                log=ROOT/'outputs'/f'round-{number:02d}-{stage}.log';log.parent.mkdir(parents=True,exist_ok=True)
                with log.open('x',encoding='utf-8') as handle:subprocess.run([sys.executable,'-u',*command],cwd=ROOT,stdout=handle,stderr=subprocess.STDOUT,check=True)
            summary=json.loads((directory/'selection_summary.json').read_text(encoding='utf-8'))
            score={'round':number,'directory':str(directory),**summary['val']};scores.append(score);state['rounds'].append(score);update()
            # Do not use frozen-eval failures to generate the next training data.
            rows=json.loads((directory/'selection_eval.json').read_text(encoding='utf-8'))
            failed={r['id'] for r in rows if r['group']=='train' and not r['finetuned']['correct']}
            save(directory/'hard_case_review.json',{'failed_training_ids':sorted(failed),'method':'upweight previously reviewed training cases only','new_codex_generated_examples':False,'frozen_eval_used_for_mining':False})
            current=score['finetuned']['correct']
            if not failed or previous is not None and current<=previous:break
            previous=current;data=reweight(original,failed)
        best=select_best(scores);directory=Path(best['directory']);update(stage='final_fixed_evaluation',selected_round=best['round'])
        with (ROOT/'outputs/final-evaluation.log').open('x',encoding='utf-8') as handle:subprocess.run([sys.executable,'-u','evaluate_round.py','--round-dir',str(directory),'--final'],cwd=ROOT,stdout=handle,stderr=subprocess.STDOUT,check=True)
        final=json.loads((directory/'final_summary.json').read_text(encoding='utf-8'))['frozen_eval']
        accepted=adoption_ok(final,best)
        save(ROOT/'outputs/selected.json',{'adapter':str(directory/'adapter'),'accepted':accepted,'validation':best,'frozen_eval':final,'scope':'internal 20-question classification evaluation; no original-game fidelity or Studio validation','method':'bounded supervised hard-case reweighting, not autonomous discovery of correct rules'})
        update(status='complete_accepted_candidate' if accepted else 'complete_hold',stage=None,accepted=accepted)
    except BaseException as exc:update(status='failed',error=type(exc).__name__+': '+str(exc)[:500]);raise
    finally:
        if restore:
            selected=ROOT/'outputs/selected.json'
            use_new=selected.exists() and json.loads(selected.read_text(encoding='utf-8')).get('accepted')
            script=ROOT/'start_rule_model.sh' if use_new else Path.home()/'roblox-pd/buildmate-model-v01/start_model.sh'
            result=subprocess.run(['bash',str(script)],capture_output=True,text=True)
            if use_new and result.returncode:
                subprocess.run(['tmux','kill-session','-t','egg-rule-model-v1'],capture_output=True)
                result=subprocess.run(['bash',str(Path.home()/'roblox-pd/buildmate-model-v01/start_model.sh')],capture_output=True,text=True)
                use_new=False
            update(serving_model='accepted_rule_adapter' if use_new else 'original_base',model_restore_ok=result.returncode==0)
    # Retain read-only loopback status after completion until the tmux session is stopped.
    while True:time.sleep(60)

if __name__=='__main__':main()
