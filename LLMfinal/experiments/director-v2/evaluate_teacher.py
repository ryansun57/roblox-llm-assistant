"""Same Qwen3 instance with adapter disabled/enabled. No training or site adoption."""
import hashlib,json,math,os,time
from contextlib import nullcontext
from datetime import datetime,timezone
from pathlib import Path
from comparison_common import load,messages,checks,write_json,input_hash
from train_teacher import gpu_guard
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
TRAIN=Path.home()/'roblox-pd/director-v2-training-v2/teacher-v1'

def update(**fields):
    p=OUT/'evaluation_status.json';s=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    s.update(fields,updated_utc=datetime.now(timezone.utc).isoformat(),training_started=False,adapter_applied_to_site=False)
    write_json(p,s)

def cases():
    rows=[json.loads(line) for line in (ROOT/'teacher-v1/data/val.jsonl').read_text(encoding='utf-8').splitlines() if line]
    result=[{'id':'val_'+r['id'],'group':r['scenario_group'],'category':r['category'],
        'scope':'validation_target_not_trained_but_known_during_authorship','question':r['question'],
        'messages':r['messages'][:-1],'reference_answer_for_review_only':r['answer'],'max_tokens':384} for r in rows]
    dev,docs=load()
    selected={'ground_01','ground_02','ground_03','ground_04','build_01','build_02','build_03','build_04','boundary_03','boundary_05'}
    result += [{'id':'reg_'+c['id'],'group':c['scenario_group'],'category':c['category'],
        'scope':'known_development_regression_not_unseen_final_test','question':c['question'],
        'messages':messages(c,docs),'rubric_for_review_only':c['rubric'],
        'max_tokens':512 if c['id']=='build_01' else 384} for c in dev if c['id'] in selected]
    if len(result)!=30:raise ValueError('Expected 20 validation targets and 10 known regressions')
    return result

def main():
    if (OUT/'paired_answers.json').exists():raise RuntimeError('Existing evaluation preserved')
    update(status='running',stage='resource_check',completed_pairs=0,total_pairs=30)
    manifest=json.loads((TRAIN/'outputs/pilot-v1/manifest.json').read_text(encoding='utf-8'))
    if manifest.get('status')!='trained_pending_evaluation':raise RuntimeError('Expected completed pilot')
    if hashlib.sha256((ROOT/'teacher-v1/data/val.jsonl').read_bytes()).hexdigest()!=manifest['data_sha256']['val']:raise RuntimeError('Validation data changed')
    free=gpu_guard();update(stage='model_load',free_mib_before=free)
    from unsloth import FastLanguageModel
    import torch
    from transformers import AutoTokenizer
    from peft import PeftModel
    torch.cuda.reset_peak_memory_stats()
    source=json.loads((ROOT/'teacher-v1/tokenizer_source.json').read_text(encoding='utf-8'))
    base,loaded=FastLanguageModel.from_pretrained(model_name=source['model'],revision=source['revision'],
        use_exact_model_name=True,max_seq_length=2048,dtype=None,load_in_4bit=True,device_map={'':0})
    model=PeftModel.from_pretrained(base,str(TRAIN/'outputs/pilot-v1/lora_adapter'),is_trainable=False)
    FastLanguageModel.for_inference(model);model.eval()
    tok=AutoTokenizer.from_pretrained(str(TRAIN/'outputs/pilot-v1/lora_adapter'),local_files_only=True,trust_remote_code=False)
    tok.padding_side='left'
    probe=tok.apply_chat_template([{'role':'user','content':'한국어로 인사해 주세요.'}],tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
    with torch.inference_mode():
        with model.disable_adapter():off=model(**probe).logits[0,-1].float()
        on=model(**probe).logits[0,-1].float();delta=float((on-off).abs().max().item())
    if not math.isfinite(delta) or delta<=0:raise RuntimeError('Adapter activation did not change logits')
    report={'status':'running','model':source,'adapter_source':'director-v2-training-v2/teacher-v1/outputs/pilot-v1/lora_adapter',
        'adapter_switch_max_logit_delta':delta,'decoding':'greedy, identical token IDs and output budget within each pair',
        'scope':'20 validation targets (10 scenario groups) plus 10 known development regressions. Not an independent final benchmark.',
        'training_data_sha256':manifest['data_sha256'],'pairs':[],'semantic_accuracy':None,'studio_execution':'not_performed'}
    write_json(OUT/'paired_answers.json',report)
    for i,c in enumerate(cases()):
        update(stage='paired_generation',completed_pairs=i,current_case=c['id'])
        tokens=tok.apply_chat_template(c['messages'],tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
        ids=tokens['input_ids'][0].tolist();length=len(ids)
        if length+c['max_tokens']>2048:raise RuntimeError('Input/output exceeds checked context budget: '+c['id'])
        rendered=tok.apply_chat_template(c['messages'],tokenize=False,add_generation_prompt=True)
        if loaded.encode(rendered,add_special_tokens=False)!=ids:raise RuntimeError('Vocabulary mismatch')
        row={k:v for k,v in c.items() if k!='messages'}
        row.update(input_sha256=input_hash(c['messages'],c['max_tokens']),token_ids_sha256=hashlib.sha256(json.dumps(ids).encode()).hexdigest())
        # Alternate order to avoid always charging the same condition for initial warmup.
        for mode in (('base','lora') if i%2==0 else ('lora','base')):
            start=time.monotonic()
            with (model.disable_adapter() if mode=='base' else nullcontext()):
                with torch.inference_mode():output=model.generate(**tokens,max_new_tokens=c['max_tokens'],do_sample=False,
                    pad_token_id=tok.pad_token_id or tok.eos_token_id,use_cache=True)
            torch.cuda.synchronize();new=output[0,length:];text=tok.decode(new,skip_special_tokens=True)
            finish='length' if len(new)>=c['max_tokens'] else 'stop'
            row[mode]={'answer':text,'seconds':round(time.monotonic()-start,2),'completion_tokens':len(new),
                       'input_tokens':length,'finish_reason':finish,'checks':checks(text,finish),'semantic_review':None}
        report['pairs'].append(row);write_json(OUT/'paired_answers.json',report)
    report.update(status='complete_review_required',peak_reserved_mib=round(torch.cuda.max_memory_reserved()/1024**2))
    write_json(OUT/'paired_answers.json',report)
    update(status='complete_review_required',stage='complete',completed_pairs=30,peak_reserved_mib=report['peak_reserved_mib'])

if __name__=='__main__':
    try:main()
    except BaseException as e:update(status='failed',stage='stopped',error=type(e).__name__+': '+str(e)[:600]);raise
