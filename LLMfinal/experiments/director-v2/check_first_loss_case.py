from pathlib import Path
import json,urllib.request,urllib.error,time
root=Path(__file__).resolve().parent/'evidence/first-loss-case-v1';root.mkdir(parents=True,exist_ok=True)
profiles={'solo_first_loss':{'team':'solo','weeks':1,'style':'competitive','loss':'carried','monetization':'off'},'team_high_loss':{'team':'team','weeks':4,'style':'competitive','loss':'established','monetization':'cosmetic'},'solo_cooperative':{'team':'solo','weeks':1,'style':'cooperative','loss':'none','monetization':'off'}}
for name,p in profiles.items():
 raw={'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':'first_loss','design_profile':p};req=urllib.request.Request('http://127.0.0.1:8870/api/chat/respond',data=json.dumps(raw).encode(),headers={'Content-Type':'application/json'})
 start=time.monotonic()
 try:
  with urllib.request.urlopen(req,timeout=190) as r:status=r.status;d=json.load(r)
 except urllib.error.HTTPError as e:status=e.code;d=json.load(e)
 (root/(name+'.json')).write_text(json.dumps({'request':raw,'status':status,'response':d},ensure_ascii=False,indent=2),encoding='utf-8')
 print(name,status,round(time.monotonic()-start,1),d.get('quality_faults') or d.get('error') or d['design_artifact']['analysis_sections'],flush=True)
