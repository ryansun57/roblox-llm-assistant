"""Read only the fixed training status/results tunnel; never executes commands."""
import json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    with urllib.request.urlopen('http://127.0.0.1:8895/status',timeout=5) as r:status=json.load(r)
    if status.get('app')!='buildmate-director-v2-training':raise RuntimeError('Wrong result service')
    with urllib.request.urlopen('http://127.0.0.1:8895/results',timeout=10) as r:bundle=json.load(r)
    out=ROOT/'teacher-v1/evidence/training-v2';out.mkdir(parents=True,exist_ok=True)
    (out/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    from training_status_server import NAMES
    for name,value in bundle.get('results',{}).items():
        if name not in NAMES:raise RuntimeError('Unexpected result path')
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for name,value in bundle.get('logs',{}).items():
        if name not in ('smoke.log','pilot.log'):raise RuntimeError('Unexpected log path')
        (out/name).write_text(value,encoding='utf-8')
    print(json.dumps({k:status.get(k) for k in ('status','stage','error','smoke_gate','smoke_metrics')},ensure_ascii=True))
if __name__=='__main__':main()
