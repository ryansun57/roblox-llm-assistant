"""Run real local inference probes; retain raw replies, never label these as game execution tests."""
from datetime import datetime,timezone
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parent
CASES=[
 ('critique','펫과 함께 몬스터를 잡는 게임을 만들고 싶어. 코어 루프를 제안하고 초반 지루함과 재화 인플레이션을 비평해 줘.','petcollect',[8737899170]),
 ('trend','이 게임의 첫 5분 몰입 장치를 구체적으로 제안하고 실제로 확인할 방법을 알려줘.','petcollect',[8737899170]),
 ('bm','이 게임에 맞는 게임패스 2개를 제안해 줘. 무료 이용자의 진행에 주는 영향과 제안할 시점도 설명해 줘.','petcollect',[8737899170]),
 ('code','펫 소유 목록을 서버 테이블로 만들고 자기 소유 petId만 장착할 수 있는 RemoteEvent 처리 코드를 작성해 줘. ServerScriptService의 Script 하나로 테스트 가능하게 해 줘.','petcollect',[8737899170]),
 ('critique_farming','농장 게임에서 작물 성장 시간이 길어서 처음 온 이용자가 지루해해. 코어 루프의 약점과 수정 실험을 제안해 줘.','farming',[]),
]

def main():
    out=ROOT/'evidence/v06';out.mkdir(parents=True,exist_ok=True);results=[];history=[]
    for name,question,gid,refs in CASES:
        if name=='critique_farming':history=[]
        payload={'question':question,'guide_id':gid,'reference_place_ids':refs,'history':history[:1]+history[-2:] if len(history)>2 else history}
        request=urllib.request.Request('http://127.0.0.1:8870/api/chat/respond',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request,timeout=190) as r:result=json.load(r)
        results.append({'case':name,'request':payload,'response':result,'real_local_model':True})
        (out/'live-conversation.json').write_text(json.dumps({'tested_utc':datetime.now(timezone.utc).isoformat(),'scope':'Actual local inference and response content review; no Studio execution or measured retention.','cases':results},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        history.extend([{'role':'user','content':question},{'role':'assistant','content':result['answer'][:1200]}])
        print(json.dumps({'case':name,'intent':result['intent'],'finish_reason':result['finish_reason'],'seconds':result['seconds'],'usage':result['usage'],'checks':result['checks']},ensure_ascii=True),flush=True)

if __name__=='__main__':main()
