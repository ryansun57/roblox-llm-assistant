"""Small real-Qwen smoke probe, NOT quality accuracy or Studio evidence."""
from datetime import datetime,timezone
import json
from pathlib import Path
import argparse
import urllib.request,urllib.error

CASES=[
 {'stage':1,'question':'Config, Server, Client 코드는 Studio의 어디에 붙여넣어?','error':'','checks':[]},
 {'stage':3,'question':'알을 들고 있는데 괴수가 따라오지 않아. 무엇부터 확인할까?','error':'Output에는 빨간 오류가 없어요.','checks':[]},
 {'stage':4,'question':'귀환 후 부화하는 동안 캐릭터가 죽으면 보상은 어떻게 돼?','error':'','checks':[]},
 {'stage':2,'question':'두 사람이 같은 알을 동시에 집으면 둘 다 가져갈 수 있어?','error':'','checks':[]},
 {'stage':5,'question':'코인이 부족한데 강화를 누르면 코인이 마이너스가 돼?','error':'','checks':[]},
 {'stage':6,'question':'나갔다 다시 접속해도 펫과 코인이 저장돼?','error':'','checks':[]},
]
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',default='live-model-probes.json');a=p.parse_args()
 out=Path(__file__).parent/'evidence/egg-rescue-20261212'/a.output
 rows=[]
 for payload in CASES:
  req=urllib.request.Request('http://127.0.0.1:8870/api/build/respond',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=190) as r:status=r.status;data=json.load(r)
  except urllib.error.HTTPError as e:
   with e:status=e.code;data=json.load(e)
  except OSError as e:status=0;data={'error':str(e)}
  rows.append({'request':payload,'status':status,'response':data})
  out.write_text(json.dumps({'scope':'6 real-model smoke cases; no Studio execution; manual review required','recorded_utc':datetime.now(timezone.utc).isoformat(),'cases':rows},ensure_ascii=False,indent=2),encoding='utf-8')
  print(json.dumps({'stage':payload['stage'],'status':status,'seconds':data.get('seconds'),'checks':data.get('checks')},ensure_ascii=True),flush=True)
if __name__=='__main__':main()
