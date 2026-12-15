"""Finite 30-combination live check. No training; preserves each original response."""
import argparse,json,re,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run-name',default='live-30');parser.add_argument('--task',choices=('trend','critique','bm'));args=parser.parse_args()
    if not re.fullmatch(r'live-30(?:-v[0-9]+)?',args.run_name):raise ValueError('Invalid run name')
    out=ROOT/'evidence/type-analysis-v1'/args.run_name
    out.mkdir(parents=True,exist_ok=True)
    data=json.loads((ROOT.parent/'roblox-build-guide/data/guides.json').read_text(encoding='utf-8'))
    results=[]
    for game in data['games']:
        for task in ((args.task,) if args.task else ('trend','critique','bm')):
            key=game['slug']+'-'+task;dest=out/(key+'.json')
            if dest.exists():r=json.loads(dest.read_text(encoding='utf-8'))
            else:
                start=time.monotonic()
                req=urllib.request.Request('http://127.0.0.1:8870/api/chat/respond',data=json.dumps({'mode':'type_analysis','analysis_type':game['slug'],'analysis_task':task}).encode(),headers={'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(req,timeout=190) as response:r={'http_status':response.status,**json.load(response)}
                except urllib.error.HTTPError as error:r={'http_status':error.code,**json.load(error)}
                except OSError as error:r={'http_status':None,'error':type(error).__name__+': '+str(error)}
                r.update(case_id=key,elapsed_seconds=round(time.monotonic()-start,2))
                dest.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            results.append(r)
            total=10 if args.task else 30
            summary={'status':'complete' if len(results)==total else 'running','completed':len(results),'total':total,'http_success':sum(r['http_status']==200 for r in results),'semantic_accuracy':None,'scope':'Configured combinations; structural checks are not semantic correctness','model':'existing deployed Qwen2.5-Coder-3B base mode; no new training'}
            (out/'status.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(key,r['http_status'],r.get('quality_retry'),r.get('error',''),flush=True)
if __name__=='__main__':main()
