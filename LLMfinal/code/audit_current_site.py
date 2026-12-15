"""Bounded real-model smoke checks. Never evidence of Studio execution or accuracy."""
from datetime import datetime,timezone
import json
from pathlib import Path
import urllib.request,urllib.error

OUT=Path(__file__).parent/'evidence/site-audit-20261125'
CASES=[
 ('trend_after_bm',{'question':'이 게임의 트렌드와 초기 몰입을 분석해 줘. 첫 5분에 무엇을 해야 할까?','guide_id':'petcollect','reference_place_ids':[8737899170],'history':[{'role':'user','content':'펫과 몬스터를 잡는 게임을 만들고 싶어.'},{'role':'assistant','content':'게임패스는 유료 사용자에게 게임의 재미를 증가시키는 데 도움이 됩니다. 유료 사용자에게는 다양한 펫 종류와 역할을 제공합니다.'}],'previous_intent':'bm'}),
 ('fishing_trend',{'question':'낚시 게임에서 처음 5분에 이탈하지 않게 하려면?','guide_id':'fishing'}),
 ('critique',{'question':'펫과 몬스터를 잡는 게임의 코어 루프와 재화 인플레이션 위험을 비평해 줘.','guide_id':'petcollect'}),
 ('monetization',{'question':'펫과 몬스터를 잡는 게임의 수익화 상품 두 개와 무료 이용자 영향을 제안해 줘.','guide_id':'petcollect'}),
 ('pet_code',{'question':'자기 소유 펫만 장착하게 하는 RemoteEvent 서버 코드를 작성해 줘.','guide_id':'petcollect'}),
 ('overview',{'question':'짧은 협동 생존 게임을 만들고 싶어. 첫 구현 단위를 제안해 줘.','guide_id':'survival'}),
 ('rule_duplicate',{'mode':'egg_rules','question':'같은 지급 요청이 두 번 들어오면 어떻게 막아?'}),
 ('rule_human',{'mode':'egg_rules','question':'Studio 로그인과 권한 설정도 대신 해 줘.'}),
 ('rule_unknown',{'mode':'egg_rules','question':'알을 합성해서 펫을 부화시키는 규칙이 있어?'}),
]
def main():
 OUT.mkdir(parents=True,exist_ok=True);rows=[]
 for name,payload in CASES:
  req=urllib.request.Request('http://127.0.0.1:8870/api/chat/respond',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=190) as r:status=r.status;result=json.load(r)
  except urllib.error.HTTPError as e:
   with e:status=e.code;result=json.load(e)
  except OSError as e:status=0;result={'error':str(e)}
  rows.append({'case':name,'request':payload,'http_status':status,'response':result,'actual_local_inference':True})
  (OUT/'live-probes.json').write_text(json.dumps({'tested_utc':datetime.now(timezone.utc).isoformat(),'scope':'Manual content review required. Bounded smoke checks, not representative accuracy or Studio execution.','cases':rows},ensure_ascii=False,indent=2),encoding='utf-8')
  print(json.dumps({'case':name,'http_status':status,'intent':result.get('intent'),'retry':result.get('quality_retry'),'checks':result.get('checks'),'seconds':result.get('seconds')},ensure_ascii=True),flush=True)
if __name__=='__main__':main()
