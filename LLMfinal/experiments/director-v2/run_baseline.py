"""Measure the existing 3B server without changing its model, adapter, or website."""
import argparse,json,time,urllib.request,urllib.error
from datetime import datetime,timezone
from comparison_common import ROOT,load,messages,input_hash,checks,write_json,provenance

def main():
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=30);p.add_argument('--run-name',default='baseline-3b-v1');args=p.parse_args()
    if not 1<=args.limit<=30 or not args.run_name.replace('-','').isalnum():raise SystemExit('Invalid run parameters')
    out=ROOT/'evidence'/args.run_name
    if out.exists():raise SystemExit('Existing results preserved. Use a new run name.')
    with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=5) as r:health=json.load(r)
    expected='unsloth/Qwen2.5-Coder-3B-Instruct-bnb-4bit'
    if health.get('status')!='ok' or health.get('base_model')!=expected:raise SystemExit('Expected baseline model not connected')
    cases,docs=load();rows=[]
    report={**provenance(),'model':expected,'model_mode':'base','decoding':'greedy_existing_server','started_utc':datetime.now(timezone.utc).isoformat(),'cases':rows,'status':'running'}
    write_json(out/'results.json',report)
    for case in cases[:args.limit]:
        ms=messages(case,docs);payload={'model':'base','messages':ms,'max_tokens':case['max_tokens'],'temperature':0,'stream':False}
        start=time.monotonic();row={'id':case['id'],'category':case['category'],'input_sha256':input_hash(ms,case['max_tokens']),'question':case['question'],'rubric':case['rubric'],'human_review':None}
        try:
            request=urllib.request.Request('http://127.0.0.1:8080/v1/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(request,timeout=150) as r:result=json.load(r)
            choice=result['choices'][0];text=choice['message']['content']
            row.update(status='generated',answer=text,usage=result.get('usage'),finish_reason=choice.get('finish_reason'),checks=checks(text,choice.get('finish_reason')))
        except (OSError,ValueError,KeyError,IndexError) as e:
            row.update(status='failed',error_type=type(e).__name__)
        row['seconds']=round(time.monotonic()-start,2);rows.append(row)
        write_json(out/'results.json',report)
        print(json.dumps({'id':row['id'],'status':row['status'],'seconds':row['seconds'],'checks':row.get('checks')},ensure_ascii=True),flush=True)
    report.update(status='complete',completed_utc=datetime.now(timezone.utc).isoformat())
    report['summary']={'count':len(rows),'generated':sum(r['status']=='generated' for r in rows),'automatic_flagged':sum(any(r.get('checks',{}).get(k,False) for k in ('truncated','repetition_detected','unclosed_code_fence')) for r in rows),'semantic_accuracy':None}
    write_json(out/'results.json',report);print(json.dumps(report['summary']),flush=True)
if __name__=='__main__':main()
