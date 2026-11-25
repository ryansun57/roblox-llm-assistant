"""Evaluate parsing/intent accuracy; validation selects rounds, frozen cases only score the final choice."""
import argparse,json
from contextlib import nullcontext
from pathlib import Path
from interpreter import ROOT,messages,validate
from train_round import save

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--round-dir',type=Path,required=True);parser.add_argument('--final',action='store_true');args=parser.parse_args()
    from unsloth import FastLanguageModel
    import torch
    model,tok=FastLanguageModel.from_pretrained(model_name=str(args.round_dir/'adapter'),max_seq_length=2048,dtype=None,load_in_4bit=True,device_map={'':0})
    FastLanguageModel.for_inference(model);model.eval()
    if args.final:
        groups={'frozen_eval':json.loads((ROOT/'data/frozen_eval.json').read_text(encoding='utf-8'))['cases']}
    else:
        groups={name:[json.loads(s) for s in (ROOT/'data'/f'{name}.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()] for name in ('train','val')}
    rows=[]
    for group,cases in groups.items():
        for case in cases:
            inputs=tok.apply_chat_template(messages(case['question']),tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
            count=inputs['input_ids'].shape[-1];row={'id':case['id'],'group':group,'expected':case['expected']}
            for mode in (('base','finetuned') if group!='train' else ('finetuned',)):
                with model.disable_adapter() if mode=='base' else nullcontext():
                    with torch.inference_mode():output=model.generate(**inputs,max_new_tokens=96,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id,eos_token_id=tok.eos_token_id)
                text=tok.decode(output[0,count:],skip_special_tokens=True)
                try:parsed=validate(text)
                except (ValueError,TypeError):parsed=None
                row[mode]={'raw_output':text,'valid':parsed is not None,'correct':parsed==case['expected'],'completion_tokens':len(output[0,count:])}
            rows.append(row)
            save(args.round_dir/('final_eval.json' if args.final else 'selection_eval.json'),rows)
            print(f'{group}: {case["id"]}',flush=True)
    summary={group:{mode:{'correct':sum(r[mode]['correct'] for r in rows if r['group']==group),'valid':sum(r[mode]['valid'] for r in rows if r['group']==group),'count':len(groups[group])} for mode in (('base','finetuned') if group!='train' else ('finetuned',))} for group in groups}
    save(args.round_dir/('final_summary.json' if args.final else 'selection_summary.json'),summary)

if __name__=='__main__':main()
