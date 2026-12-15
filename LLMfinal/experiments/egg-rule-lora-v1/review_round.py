"""Score a real evaluation round and queue failures; never self-label or auto-promote."""
import argparse,hashlib,json
from pathlib import Path
from interpreter import ROOT,validate

def score(predictions):
    cases=json.loads((ROOT/'data/frozen_eval.json').read_text(encoding='utf-8'))['cases']
    expected={c['id']:c for c in cases}
    by_id={p['id']:p for p in predictions}
    if len(by_id)!=len(predictions) or set(by_id)!=set(expected):raise ValueError('Every fixed evaluation case must be present exactly once')
    failures=[];correct=0;valid=0
    for cid,case in expected.items():
        prediction=by_id[cid]
        try:parsed=validate(prediction['raw_output']);valid+=1
        except (ValueError,TypeError,KeyError):parsed=None
        if parsed==case['expected']:correct+=1
        else:failures.append({'id':cid,'question':case['question'],'expected':case['expected'],'actual':parsed,'raw_output':prediction.get('raw_output'),'teacher_review_required':True,'do_not_add_frozen_question_to_training':True})
    return {'count':len(cases),'valid_schema':valid,'correct_intent':correct,'accuracy':correct/len(cases),'failures':failures,'adopt_adapter':False,'note':'Frozen developer cases are not an independent benchmark. Improvement needs base comparison and content review.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('predictions',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    report=score(json.loads(args.predictions.read_text(encoding='utf-8')))
    report['frozen_eval_sha256']=hashlib.sha256((ROOT/'data/frozen_eval.json').read_bytes()).hexdigest()
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='failures'},ensure_ascii=True))

if __name__=='__main__':main()
