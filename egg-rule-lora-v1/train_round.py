"""Train one isolated classification adapter. Only assistant target tokens incur loss."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--round-dir',type=Path,required=True);p.add_argument('--train-file',type=Path,required=True);args=p.parse_args()
    # Patch before importing torch/transformers.
    from unsloth import FastLanguageModel,is_bfloat16_supported
    import torch
    from datasets import Dataset
    from transformers import Trainer,TrainingArguments,DataCollatorForSeq2Seq,set_seed
    plan=json.loads((ROOT/'training_plan.json').read_text(encoding='utf-8'))
    if args.round_dir.exists():raise RuntimeError('Existing round is preserved')
    if torch.cuda.mem_get_info()[0]/1024**2<plan['minimum_free_mib']:raise RuntimeError('GPU is no longer sufficiently free')
    set_seed(42)
    model,tok=FastLanguageModel.from_pretrained(model_name=plan['base_model'],max_seq_length=plan['max_seq_length'],dtype=None,load_in_4bit=True,device_map={'':0})
    model=FastLanguageModel.get_peft_model(model,r=plan['lora_rank'],target_modules=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'],lora_alpha=16,lora_dropout=0,bias='none',use_gradient_checkpointing='unsloth',random_state=42)
    rows={name:[json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()] for name,path in [('train',args.train_file),('val',ROOT/'data/val.jsonl')]}
    def encode(row):
        ms=row['messages'];ids=tok.apply_chat_template(ms,tokenize=True,add_generation_prompt=False,return_dict=False)
        prefix=tok.apply_chat_template(ms[:-1],tokenize=True,add_generation_prompt=True,return_dict=False)
        if ids[:len(prefix)]!=prefix or not len(prefix)<len(ids)<=plan['max_seq_length']:raise ValueError('Unsafe loss mask or token truncation')
        return {'input_ids':ids,'attention_mask':[1]*len(ids),'labels':[-100]*len(prefix)+ids[len(prefix):]}
    manifest={'status':'training','teacher':'gpt-6.1-terra','train_records_with_reweighting':len(rows['train']),'val_records':len(rows['val']),'max_seq_length':plan['max_seq_length'],'base_model':plan['base_model'],'adopted':False,'train_file_sha256':hashlib.sha256(args.train_file.read_bytes()).hexdigest()}
    save(args.round_dir/'manifest.json',manifest)
    bf16=is_bfloat16_supported()
    config=TrainingArguments(output_dir=str(args.round_dir/'checkpoints'),num_train_epochs=plan['epochs'],per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=plan['gradient_accumulation'],learning_rate=plan['learning_rate'],warmup_steps=1,optim='adamw_8bit',bf16=bf16,fp16=not bf16,gradient_checkpointing=True,logging_steps=1,eval_strategy='epoch',save_strategy='epoch',save_total_limit=2,load_best_model_at_end=True,metric_for_best_model='eval_loss',greater_is_better=False,prediction_loss_only=True,label_names=['labels'],report_to='none',seed=42,data_seed=42)
    trainer=Trainer(model=model,processing_class=tok,args=config,train_dataset=Dataset.from_list([encode(r) for r in rows['train']]),eval_dataset=Dataset.from_list([encode(r) for r in rows['val']]),data_collator=DataCollatorForSeq2Seq(tok,pad_to_multiple_of=8,label_pad_token_id=-100))
    try:
        trainer.train();model.save_pretrained(str(args.round_dir/'adapter'));tok.save_pretrained(str(args.round_dir/'adapter'))
        save(args.round_dir/'loss_history.json',trainer.state.log_history)
        manifest.update(status='complete',peak_allocated_mib=round(torch.cuda.max_memory_allocated()/1024**2),peak_reserved_mib=round(torch.cuda.max_memory_reserved()/1024**2))
    except BaseException as exc:manifest.update(status='failed',error=str(exc)[:500]);raise
    finally:save(args.round_dir/'manifest.json',manifest)

if __name__=='__main__':main()
