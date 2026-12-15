import json,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'evidence/conditional-analysis-v1'
profiles={'solo_coop':{'team':'solo','weeks':1,'style':'cooperative','loss':'none','monetization':'off'},'team_comp':{'team':'team','weeks':4,'style':'competitive','loss':'carried','monetization':'cosmetic'}}
rows=[]
for name,profile in profiles.items():
 for task in ('trend','critique','bm'):
  payload={'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':task,'design_profile':profile}
  request=urllib.request.Request('http://127.0.0.1:8870/api/chat/respond',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
  start=time.monotonic()
  try:
   with urllib.request.urlopen(request,timeout=190) as r:status=r.status;result=json.load(r)
  except urllib.error.HTTPError as e:
   status=e.code;result=json.load(e)
  record={'request':payload,'http_status':status,'elapsed':round(time.monotonic()-start,2),'response':result}
  (ROOT/(name+'-'+task+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
  rows.append({'case':name+'-'+task,'status':status,'retry':result.get('quality_retry'),'tokens':result.get('usage'),'faults':result.get('quality_faults')})
  print(json.dumps(rows[-1],ensure_ascii=False),flush=True)
(ROOT/'summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
