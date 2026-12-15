"""Controlled Qwen3 QLoRA pilot. Default is audit only; never deploys an adapter."""
import argparse,hashlib,json,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
from audit_teacher import encode
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'teacher-v1'

def load_json(path):return json.loads(path.read_text(encoding='utf-8'))
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');temp.replace(path)

def checked_data():
    audit=load_json(BASE/'token_audit.json');review=load_json(BASE/'content_review.json')
    if audit['status']!='pass' or review['status']!='ready_for_controlled_pilot':raise RuntimeError('Audits are not ready')
    for split in ('train','val'):
        actual=hashlib.sha256((BASE/'data'/(split+'.jsonl')).read_bytes()).hexdigest()
        if actual!=audit['data_sha256'][split] or actual!=review['data_sha256'][split]:raise RuntimeError('Reviewed data changed')
    return {s:[json.loads(line) for line in (BASE/'data'/(s+'.jsonl')).read_text(encoding='utf-8').splitlines() if line] for s in ('train','val')}

def gpu_guard():
    if os.name!='posix':raise RuntimeError('Train only in the separate Ubuntu experiment environment')
    for pid in subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True).splitlines():
        uid=int(subprocess.check_output(['ps','-p',str(int(pid.strip())),'-o','uid='],text=True).strip())
        if uid!=os.getuid():raise RuntimeError('Another account is using GPU; no training started')
    free=int(subprocess.check_output(['nvidia-smi','--id=0','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True).strip())
    if free<8192:raise RuntimeError('Less than 8 GiB free. No jobs were stopped.')
    return free

def main():
    p=argparse.ArgumentParser();p.add_argument('--train',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--isolated-env',action='store_true');args=p.parse_args()
    raw=checked_data();plan=load_json(BASE/'training_plan.json')
    if not args.train:
        print(json.dumps({'status':'prepared_not_trained','counts':{k:len(v) for k,v in raw.items()},'plan':plan},ensure_ascii=True));return
    if not args.isolated_env:raise RuntimeError('Use a separate environment; shared package installation is forbidden')
    expected=Path.home()/'.conda/envs/buildmate-director-v2'
    if Path(os.environ.get('CONDA_PREFIX','')).resolve()!=expected.resolve() or Path(sys.prefix).resolve()!=expected.resolve():raise RuntimeError('Wrong training environment')
    run=BASE/'outputs'/('smoke-v1' if args.smoke else 'pilot-v1')
    if run.exists():raise RuntimeError('Existing run preserved; do not overwrite or automatically retry')
    free=gpu_guard();run.mkdir(parents=True)
    manifest={'status':'initializing','started_utc':datetime.now(timezone.utc).isoformat(),'training_plan':plan,
              'data_sha256':load_json(BASE/'token_audit.json')['data_sha256'],'free_mib_before':free,
              'smoke_only':args.smoke,'adapter_applied':False,'other_jobs_modified':False}
    save(run/'manifest.json',manifest)
    try:
        # Patch before importing torch or transformers. This path is intentionally GPU-only.
        from unsloth import FastLanguageModel,is_bfloat16_supported
        import torch
        from datasets import Dataset
        from transformers import AutoTokenizer,Trainer,TrainingArguments,DataCollatorForSeq2Seq,set_seed
        set_seed(42);torch.cuda.reset_peak_memory_stats()
        source=load_json(BASE/'tokenizer_source.json')
        model,loaded_tok=FastLanguageModel.from_pretrained(model_name=source['model'],revision=source['revision'],
            use_exact_model_name=True,max_seq_length=2048,dtype=None,load_in_4bit=True,device_map={'':0})
        # Unsloth may replace a chat template. Use the audited official template
        # for both training and saved inference, after verifying vocabulary IDs.
        tok=AutoTokenizer.from_pretrained(str(BASE/'tokenizer'),local_files_only=True,trust_remote_code=False)
        tok.padding_side='right'
        # Re-tokenize under the actual training tokenizer, checking exact audit lengths.
        lengths={r['id']:r for r in load_json(BASE/'token_audit.json')['examples']}
        encoded={}
        for split,rows in raw.items():
            encoded[split]=[]
            for r in rows:
                sample=encode(r['messages'],tok)
                if len(sample['input_ids'])!=lengths[r['id']]['total_tokens']:raise RuntimeError('Training tokenizer differs from audited tokenizer')
                rendered=tok.apply_chat_template(r['messages'],tokenize=False,add_generation_prompt=False)
                if loaded_tok.encode(rendered,add_special_tokens=False)!=sample['input_ids']:raise RuntimeError('Loaded model vocabulary differs from audited token IDs')
                if max(sample['input_ids'])>=model.get_input_embeddings().num_embeddings:raise RuntimeError('Audited token ID exceeds model embedding table')
                encoded[split].append(sample)
        manifest['tokenizer_contract']={'official_revision':source['revision'],'exact_model_requested':True,'all_training_token_ids_checked':True,'canonical_official_template':True}
        save(run/'manifest.json',manifest)
        model=FastLanguageModel.get_peft_model(model,r=8,lora_alpha=16,lora_dropout=0,bias='none',
            target_modules=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'],
            use_gradient_checkpointing='unsloth',random_state=42)
        bf16=is_bfloat16_supported()
        config=TrainingArguments(output_dir=str(run/'checkpoints'),num_train_epochs=1,
            max_steps=2 if args.smoke else -1,per_device_train_batch_size=1,per_device_eval_batch_size=1,
            gradient_accumulation_steps=8,learning_rate=1e-4,warmup_steps=1,optim='adamw_8bit',
            bf16=bf16,fp16=not bf16,gradient_checkpointing=True,logging_steps=1,
            eval_strategy='no' if args.smoke else 'epoch',save_strategy='no' if args.smoke else 'epoch',
            save_total_limit=1,prediction_loss_only=True,label_names=['labels'],seed=42,data_seed=42,
            report_to='none')
        trainer=Trainer(model=model,processing_class=tok,args=config,
            train_dataset=Dataset.from_list(encoded['train']),eval_dataset=Dataset.from_list(encoded['val']),
            data_collator=DataCollatorForSeq2Seq(tok,pad_to_multiple_of=8,label_pad_token_id=-100))
        manifest['status']='training';save(run/'manifest.json',manifest)
        trainer.train()
        if args.smoke:
            FastLanguageModel.for_inference(model)
            prompt=[{'role':'user','content':'한국어로 인사 한 문장만 써 주세요.'}]
            inputs=tok.apply_chat_template(prompt,tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
            with torch.inference_mode():result=model.generate(**inputs,max_new_tokens=48,do_sample=False,pad_token_id=tok.pad_token_id or tok.eos_token_id)
            save(run/'generation_probe.json',{'answer':tok.decode(result[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True),'scope':'Train-to-inference compatibility only, not a quality score'})
        if not args.smoke:model.save_pretrained(str(run/'lora_adapter'));tok.save_pretrained(str(run/'lora_adapter'))
        save(run/'loss_history.json',trainer.state.log_history)
        manifest.update(status='smoke_complete' if args.smoke else 'trained_pending_evaluation',
            peak_allocated_mib=round(torch.cuda.max_memory_allocated()/1024**2),
            peak_reserved_mib=round(torch.cuda.max_memory_reserved()/1024**2))
    except BaseException as e:
        manifest.update(status='failed',error=type(e).__name__+': '+str(e)[:500]);raise
    finally:
        manifest['updated_utc']=datetime.now(timezone.utc).isoformat();save(run/'manifest.json',manifest)

if __name__=='__main__':main()
