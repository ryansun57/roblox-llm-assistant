"""Prepare a blank manual comparison form; never fabricate improvement scores."""
import argparse
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--generations',type=Path,default=ROOT/'outputs/eval_generations.json')
    p.add_argument('--output',type=Path,default=ROOT/'outputs/quality_scorecard.json')
    args=p.parse_args()
    if args.output.exists(): p.error('Review file exists; choose another output')
    questions=[json.loads(l) for l in (ROOT/'data/eval.jsonl').read_text(encoding='utf-8').splitlines()]
    results=json.loads(args.generations.read_text(encoding='utf-8'))
    if len(results)!=len(questions): p.error('Incomplete generation set')
    rows=[]
    for question,result in zip(questions,results):
        if result['messages'][-1]['content']!=question['messages'][0]['content']:
            p.error('Questions do not match fixed evaluation set')
        rows.append({'id':question['id'],'question':question['messages'][0]['content'],
            'rubric':question['rubric'],'base_answer':result['base']['answer'],
            'finetuned_answer':result['finetuned']['answer'],
            'review':{mode:{'task_relevance_0_to_2':None,'grounded_claims_0_to_2':None,
                'code_correctness_0_to_2':None,'server_security_0_to_2':None,
                'critical_failures':[],'notes':'','reviewer':None} for mode in ('base','finetuned')}})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(args.output)

if __name__=='__main__': main()
