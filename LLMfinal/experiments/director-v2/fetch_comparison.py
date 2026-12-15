"""Read the finite comparison status/results tunnel; never runs remote commands."""
import json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    with urllib.request.urlopen('http://127.0.0.1:8893/status',timeout=5) as r:status=json.load(r)
    if status.get('app')!='buildmate-director-v2-compare':raise RuntimeError('Wrong status service')
    out=ROOT/'evidence/candidate-4b-v1';out.mkdir(parents=True,exist_ok=True)
    (out/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with urllib.request.urlopen('http://127.0.0.1:8893/results',timeout=10) as r:bundle=json.load(r)
    for name,value in bundle.get('results',{}).items():
        if name not in ('candidate_probe.json','candidate_greedy.json','candidate_sampled.json'):raise RuntimeError('Unexpected result file')
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':status.get('status'),'stage':status.get('stage'),'completed_cases':status.get('completed_cases'),'total_cases':status.get('total_cases'),'peak_reserved_mib':status.get('peak_reserved_mib'),'error':status.get('error'),'downloaded_files':list(bundle.get('results',{}))},ensure_ascii=True))
if __name__=='__main__':main()
