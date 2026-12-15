"""Freeze old/remove-only/compact inputs before measuring any new generations."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'roblox-build-guide'))
from prompt_cleaning import remove_fixed_overview,decode_teacher_input,compact_messages
from evaluate_teacher import cases
from comparison_common import load,write_json

SELECTED={'val_scope_noinventedcode_t1','val_scope_keepnumbers_t2','val_facts_noexecution_t1',
 'val_code_missingobjects_t1','val_workflow_scopequestion_t1','val_workflow_return_t1','reg_build_03','reg_ground_01'}

def main():
    out=ROOT/'prompt-v2';out.mkdir(exist_ok=True)
    if (out/'inputs.json').exists():raise RuntimeError('Frozen inputs already exist; preserve experiment version')
    development,docs=load();byid={c['id']:c for c in development}
    rows=[]
    for c in cases():
        if c['id'] not in SELECTED:continue
        original=c['messages']
        if c['id'].startswith('val_'):
            q,history,context=decode_teacher_input(original)
        else:
            d=byid[c['id'][4:]];q=c['question'];history=d.get('history',[])
            context={'project_state':d.get('project_state',{}),'selected_evidence':[docs[s] for s in d['source_ids']]}
        variants={'legacy':original,'remove_only':remove_fixed_overview(original),'compact':compact_messages(q,history,context)}
        rows.append({'id':c['id'],'question':q,'max_tokens':384,'variants':variants,
            'scope':'Known development diagnostic; selected after previous failures, not held-out final evaluation'})
    if len(rows)!=8:raise ValueError('Expected eight diagnostic cases')
    write_json(out/'inputs.json',{'status':'frozen_before_generation','cases':rows,'model_conditions':['base','lora'],
        'input_conditions':{'legacy':'Exact previous input','remove_only':'Only replace the conflicting four-part overview sentence; all other bytes unchanged',
            'compact':'Bundled redesign: shorter system, role-ordered history, state and relevant source passages; not a pure length-only ablation'},
        'reuse':'Identical input hashes within a model condition reuse one deterministic generation; not independent repeated samples',
        'no_training':True,'no_site_change':True})
    # Corrected training inputs are a separate draft, never overwrite teacher-v1.
    data=ROOT/'teacher-v2/data';data.mkdir(parents=True,exist_ok=True)
    for split in ('train','val'):
        corrected=[]
        for line in (ROOT/'teacher-v1/data'/(split+'.jsonl')).read_text(encoding='utf-8').splitlines():
            r=json.loads(line);q,h,ctx=decode_teacher_input(r['messages'][:-1]);ms=compact_messages(q,h,ctx)
            corrected.append({**r,'messages':ms+[r['messages'][-1]],'parent_prompt_sha256':r['prompt_sha256'],
                'prompt_sha256':hashlib.sha256(json.dumps(ms,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
                'input_version':'compact-v2','review_status':'input_corrected_pending_ablation_not_approved_for_training'})
        (data/(split+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in corrected),encoding='utf-8')
    print('Frozen 8-case, 3-input, 2-model diagnostic; teacher-v2 inputs drafted without modifying teacher-v1')

if __name__=='__main__':main()
