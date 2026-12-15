"""Audit actual Qwen3 tokenizer lengths and last-assistant-only label boundaries."""
import argparse,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def encode(messages,tok,limit=2048):
    ids=tok.apply_chat_template(messages,tokenize=True,add_generation_prompt=False,return_dict=False)
    prefix=tok.apply_chat_template(messages[:-1],tokenize=True,add_generation_prompt=True,return_dict=False)
    if not isinstance(ids,list) or not isinstance(prefix,list):raise ValueError('Expected flat token ID lists')
    if ids[:len(prefix)]!=prefix:raise ValueError('Unsafe assistant label boundary')
    if len(ids)>limit:raise ValueError('No silent truncation: example exceeds sequence limit')
    if len(ids)<=len(prefix):raise ValueError('Empty target')
    return {'input_ids':ids,'attention_mask':[1]*len(ids),'labels':[-100]*len(prefix)+ids[len(prefix):]}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--download-tokenizer',action='store_true');args=parser.parse_args()
    base=ROOT/'teacher-v1';tokenizer_dir=base/'tokenizer';source_path=base/'tokenizer_source.json'
    if args.download_tokenizer:
        from huggingface_hub import HfApi,snapshot_download
        model='Qwen/Qwen3-4B-Instruct-2507';revision=HfApi(token=False).model_info(model).sha
        snapshot_download(model,revision=revision,local_dir=str(tokenizer_dir),token=False,
            allow_patterns=['tokenizer.json','tokenizer_config.json','config.json','vocab.json','merges.txt','special_tokens_map.json','chat_template.jinja','added_tokens.json'])
        source_path.write_text(json.dumps({'model':model,'revision':revision,'weights_downloaded':False},indent=2)+'\n',encoding='utf-8')
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(str(tokenizer_dir),local_files_only=True,trust_remote_code=False)
    records={s:[json.loads(line) for line in (base/'data'/(s+'.jsonl')).read_text(encoding='utf-8').splitlines() if line] for s in ('train','val')}
    errors=[];counts=[];sets={}
    for split,rows in records.items():
        sets[split]={r['scenario_group'] for r in rows}
        for r in rows:
            try:
                sample=encode(r['messages'],tok)
                answer=r['answer']
                if answer.count('```')%2:raise ValueError('Unclosed code fence')
                if re.search(r'\b(?:sk-|ghp_|github_pat_)[A-Za-z0-9_-]+',answer):raise ValueError('Credential-shaped value')
                counts.append({'id':r['id'],'split':split,'total_tokens':len(sample['input_ids']),'target_tokens':sum(v!=-100 for v in sample['labels'])})
            except ValueError as e:errors.append({'id':r['id'],'error':str(e)})
    if sets['train'] & sets['val']:errors.append({'error':'Scenario leakage'})
    prompts={s:{r['prompt_sha256'] for r in rows} for s,rows in records.items()}
    if prompts['train'] & prompts['val']:errors.append({'error':'Exact prompt leakage'})
    audit={'status':'pass' if not errors else 'failed','tokenizer':json.loads(source_path.read_text(encoding='utf-8')),
           'counts':{s:len(v) for s,v in records.items()},'max_total_tokens':max((r['total_tokens'] for r in counts),default=0),
           'max_target_tokens':max((r['target_tokens'] for r in counts),default=0),'assistant_loss':'last_response_only; previous turns are context',
           'silent_truncation':False,'errors':errors,'examples':counts,
           'data_sha256':{s:hashlib.sha256((base/'data'/(s+'.jsonl')).read_bytes()).hexdigest() for s in records},
           'meaning_accuracy':'Not established by token/structure audit','studio_execution':'not_performed'}
    (base/'token_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in audit.items() if k!='examples'},ensure_ascii=True))
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
