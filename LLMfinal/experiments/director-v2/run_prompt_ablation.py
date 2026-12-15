"""Eight known questions, three frozen prompts, adapter off/on; no training."""
import hashlib,json,math,time
from contextlib import nullcontext
from datetime import datetime,timezone
from pathlib import Path
from comparison_common import checks,write_json,input_hash
from train_teacher import gpu_guard
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
SPEC_PATH=ROOT/'prompt-v2/inputs.json'
SCOPE='Eight previously observed questions, post-hoc diagnostic, not final evaluation'
TRAIN=Path.home()/'roblox-pd/director-v2-training-v2/teacher-v1'

def update(**fields):
    p=OUT/'status.json';s=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    s.update(fields,updated_utc=datetime.now(timezone.utc).isoformat(),training_started=False,site_changed=False)
    write_json(p,s)

def main():
    if (OUT/'answers.json').exists():raise RuntimeError('Existing experiment preserved')
    spec=json.loads(SPEC_PATH.read_text(encoding='utf-8'))
    update(status='running',stage='resource_check',completed_cases=0,total_cases=len(spec['cases']))
    free=gpu_guard();update(stage='model_load',free_mib_before=free)
    from unsloth import FastLanguageModel
    import torch
    from transformers import AutoTokenizer
    from peft import PeftModel
    source=json.loads((ROOT/'teacher-v1/tokenizer_source.json').read_text(encoding='utf-8'))
    torch.cuda.reset_peak_memory_stats()
    base,loaded=FastLanguageModel.from_pretrained(model_name=source['model'],revision=source['revision'],use_exact_model_name=True,
        max_seq_length=2048,dtype=None,load_in_4bit=True,device_map={'':0})
    model=PeftModel.from_pretrained(base,str(TRAIN/'outputs/pilot-v1/lora_adapter'),is_trainable=False)
    FastLanguageModel.for_inference(model);model.eval()
    tok=AutoTokenizer.from_pretrained(str(TRAIN/'outputs/pilot-v1/lora_adapter'),local_files_only=True,trust_remote_code=False)
    probe=tok.apply_chat_template([{'role':'user','content':'한국어로 인사해 주세요.'}],tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
    with torch.inference_mode():
        with model.disable_adapter():a=model(**probe).logits[0,-1].float()
        b=model(**probe).logits[0,-1].float();delta=float((a-b).abs().max().item())
    if not math.isfinite(delta) or delta<=0:raise RuntimeError('Adapter switch not verified')
    report={'status':'running','scope':SCOPE,
        'inputs_sha256':hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest(),
        'model':source,'adapter_logit_delta':delta,'conditions':spec['input_conditions'],
        'decoding':'greedy; same 384-token budget in all conditions','cases':[],'actual_generations':0,
        'semantic_accuracy':None,'studio_execution':'not_performed'}
    cache={}
    for i,c in enumerate(spec['cases']):
        row={'id':c['id'],'question':c['question'],'variants':{}}
        names=list(c['variants']);offset=i%len(names);names=names[offset:]+names[:offset]
        for name in names:
            ms=c['variants'][name];sha=input_hash(ms,c['max_tokens'])
            tokens=tok.apply_chat_template(ms,tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
            ids=tokens['input_ids'][0].tolist();n=len(ids)
            if n+c['max_tokens']>2048:raise RuntimeError('Context budget exceeded')
            rendered=tok.apply_chat_template(ms,tokenize=False,add_generation_prompt=True)
            if loaded.encode(rendered,add_special_tokens=False)!=ids:raise RuntimeError('Token vocabulary mismatch')
            answers={}
            for mode in (('base','lora') if i%2==0 else ('lora','base')):
                update(stage='generation',completed_cases=i,current_case=c['id'],input_condition=name,model_condition=mode,actual_generations=report['actual_generations'])
                key=(mode,sha)
                if key in cache:
                    old,ref=cache[key];answers[mode]={**old,'reused_from':ref};continue
                start=time.monotonic()
                with (model.disable_adapter() if mode=='base' else nullcontext()):
                    with torch.inference_mode():out=model.generate(**tokens,max_new_tokens=c['max_tokens'],do_sample=False,pad_token_id=tok.pad_token_id or tok.eos_token_id,use_cache=True)
                torch.cuda.synchronize();new=out[0,n:];answer=tok.decode(new,skip_special_tokens=True)
                finish='length' if len(new)>=c['max_tokens'] else 'stop'
                value={'answer':answer,'input_tokens':n,'completion_tokens':len(new),'seconds':round(time.monotonic()-start,2),
                       'finish_reason':finish,'checks':checks(answer,finish)}
                cache[key]=(value,c['id']+'/'+name+'/'+mode);answers[mode]=value;report['actual_generations']+=1
            row['variants'][name]={'input_sha256':sha,'input_tokens':n,**answers}
        report['cases'].append(row);write_json(OUT/'answers.json',report)
    report.update(status='complete_review_required',peak_reserved_mib=round(torch.cuda.max_memory_reserved()/1024**2))
    write_json(OUT/'answers.json',report);update(status='complete_review_required',stage='complete',completed_cases=len(spec['cases']),actual_generations=report['actual_generations'],peak_reserved_mib=report['peak_reserved_mib'])

if __name__=='__main__':
    try:main()
    except BaseException as e:update(status='failed',stage='stopped',error=type(e).__name__+': '+str(e)[:600]);raise
