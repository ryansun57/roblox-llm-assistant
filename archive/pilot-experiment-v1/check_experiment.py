"""Verify frozen data; optionally check real tokenizer and assistant-only labels."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from train import load_splits, encode_record
from experiment_support import evaluation_messages

def check(tokenizer=None):
    splits=load_splits(ROOT/'data')
    report={'counts':{k:len(v) for k,v in splits.items()},'group_and_hash_checks':True,
      'tokenizer_checked':tokenizer is not None,'human_approved':False,'training_started':False,
      'errors':[],'tokens':{}}
    manifest=json.loads((ROOT/'data/split_manifest.json').read_text(encoding='utf-8'))
    report['manifest_version']=manifest['version']
    if tokenizer:
        lengths=[]
        for name in ('train','val'):
            for i,row in enumerate(splits[name]):
                try:
                    encoded=encode_record(row,tokenizer,2048)
                    ids,labels=encoded['input_ids'],encoded['labels']
                    if len(ids)!=len(labels) or not any(v==-100 for v in labels) or not any(v!=-100 for v in labels):
                        raise ValueError('Invalid assistant mask')
                    for token,label in zip(ids,labels):
                        if label!=-100 and token!=label: raise ValueError('Label mismatch')
                    lengths.append(len(ids))
                except Exception as exc: report['errors'].append(f'{name}:{i}: {exc}')
        prompts=[]
        for i,row in enumerate(splits['eval']):
            messages=evaluation_messages(row)
            assert messages[-1]['role']=='user'
            ids=tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,return_dict=False)
            prompts.append(len(ids))
            if len(ids)+1536>4096: report['errors'].append(f'eval:{i}: context budget exceeded')
        if lengths: report['tokens']['train_val']={'min':min(lengths),'max':max(lengths),'mean':sum(lengths)/len(lengths),'limit':2048}
        if prompts: report['tokens']['eval_prompts']={'min':min(prompts),'max':max(prompts),'max_new_tokens':1536,'context':4096}
    report['status']='passed' if not report['errors'] else 'failed'
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--tokenizer',help='Local tokenizer directory or HF ID; no model weights loaded')
    p.add_argument('--report',type=Path,default=ROOT/'preflight_report.json')
    args=p.parse_args()
    tokenizer=None
    if args.tokenizer:
        from transformers import AutoTokenizer
        tokenizer=AutoTokenizer.from_pretrained(args.tokenizer,local_files_only=Path(args.tokenizer).exists())
    report=check(tokenizer)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))
    raise SystemExit(2 if report['errors'] else 0)

if __name__=='__main__': main()
