import json,urllib.request,urllib.error
from pathlib import Path
root=Path(__file__).resolve().parent/'evidence/consult-cases-v1';root.mkdir(parents=True,exist_ok=True)
p={'team':'solo','weeks':1,'style':'competitive','loss':'carried','monetization':'off'}
state=None
cases=[('initial_loss','초보자가 첫 알을 잃고 나가버려','first_loss'),('lose_pet','기본 펫도 잃게 하고 싶어',None),('one_day','혼자 하루 만에 만들려면?',None),('hatch','부화 기다리는 동안 할 일이 없어','hatch_wait'),('two_weeks','2주로 바꾸자',None),('gap','고인물이 너무 빨라서 못 이겨','growth_gap'),('unknown','그거 어떻게 해?',None)]
for name,q,topic in cases:
 raw={'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':'consult','question':q,'design_profile':p,'case_state':state}
 if topic:raw['case_topic']=topic
 req=urllib.request.Request('http://127.0.0.1:8870/api/chat/respond',data=json.dumps(raw).encode(),headers={'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=190) as r:status=r.status;d=json.load(r)
 except urllib.error.HTTPError as e:status=e.code;d=json.load(e)
 (root/(name+'.json')).write_text(json.dumps({'request':raw,'status':status,'response':d},ensure_ascii=False,indent=2),encoding='utf-8')
 print(name,status,d.get('quality_faults') or d.get('error') or {'model_called':d.get('model_called'),'state':d.get('case_state'),'changes':d.get('case_changes'),'sections':d.get('design_artifact',{}).get('analysis_sections')},flush=True)
 if status==200 and d.get('case_state'):state=d['case_state'];p=state['profile']
