"""Fetch fixed result files only; the tunnel cannot execute server commands."""
import json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    with urllib.request.urlopen('http://127.0.0.1:8897/status',timeout=5) as r:status=json.load(r)
    if status.get('app')!='buildmate-prompt-ablation-v1':raise RuntimeError('Wrong evaluation service')
    with urllib.request.urlopen('http://127.0.0.1:8897/results',timeout=10) as r:data=json.load(r)
    out=ROOT/'prompt-v2/evidence/ablation-v1';out.mkdir(parents=True,exist_ok=True)
    (out/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if data.get('report'):(out/'answers.json').write_text(json.dumps(data['report'],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'run.log').write_text(data.get('log_tail',''),encoding='utf-8')
    print(json.dumps({k:status.get(k) for k in ('status','stage','completed_cases','total_cases','actual_generations','error','peak_reserved_mib')},ensure_ascii=True))
if __name__=='__main__':main()
