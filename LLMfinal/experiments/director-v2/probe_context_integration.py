"""Small live check against the existing deployed model; not a new-model benchmark."""
import json,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    cases=[{'id':'protection_followup','question':'그 보호는 한 번만 주고 시간은 30초로 바꿔줘. 변경된 조건만 두 문장으로 답해줘.',
        'project_state':{'topic':'protection','constraints':{'protection_seconds':60}},'history':[]},
        {'id':'defer_storage','question':'저장은 아까 나중에 하기로 했잖아. 지금 그거 빼줘. 이번 범위만 짧게 정리해줘.',
        'project_state':{'goal':'알 배치와 수입 UI부터 만들기','features':{'placement':'requested','income':'requested','storage':'deferred'},'topic':'storage'},'history':[]}]
    out=ROOT/'evidence/context-integration-v1';out.mkdir(parents=True,exist_ok=True)
    results=[]
    for case in cases:
        payload={k:v for k,v in case.items() if k!='id'}
        def post(path):
            req=urllib.request.Request('http://127.0.0.1:8870'+path,data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=185) as r:return r.status,json.load(r)
            except urllib.error.HTTPError as e:
                with e:return e.code,json.load(e)
        _,prepared=post('/api/chat/prepare')
        started=time.monotonic();status,response=post('/api/chat/respond')
        results.append({'id':case['id'],'request':payload,'prepared':prepared,'http_status':status,'response':response,'seconds':round(time.monotonic()-started,2)})
        (out/'live-probes.json').write_text(json.dumps({'scope':'Two selected probes on unchanged deployed 3B base model; not accuracy measurement or 4B adoption.','cases':results},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'id':case['id'],'status':status,'answer':response.get('answer'),'error':response.get('error'),'state':response.get('project_state')},ensure_ascii=True),flush=True)

if __name__=='__main__':main()
