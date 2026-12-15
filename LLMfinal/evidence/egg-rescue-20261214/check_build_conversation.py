"""Development smoke checks, not held-out model accuracy or Studio execution."""
import json
from pathlib import Path
import urllib.request
import urllib.error

def main():
    source=json.loads(Path(__file__).with_name('build-conversation-live-v097.json').read_text(encoding='utf-8'))
    cases=[item['request'] for item in source['results']]
    cases.append({'id':'new_error_context','stage':5,'question':'강화 오류를 어디서 확인해야 해?',
                  'error':'ServerScriptService.EggRescue.Server: attempt to index nil with prompt'})
    results=[]
    for case in cases:
        body={k:v for k,v in case.items() if k!='id'}
        req=urllib.request.Request('http://127.0.0.1:8870/api/build/respond',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=90) as response:status=response.status;data=json.load(response)
        except urllib.error.HTTPError as response:status=response.code;data=json.load(response)
        if case['id']=='ambiguous_death':assert data['source']=='case_clarification' and not data['model_called']
        elif case['id']!='new_error_context':assert data['source']=='reviewed_build_rules' and not data['model_called']
        else:assert data['model_called'] and status in (200,422,503)
        results.append({'request':case,'status':status,'response':data})
        print(case['id'],status,data.get('source','blocked'),flush=True)
    Path(__file__).with_name('build-conversation-live-v097-final.json').write_text(json.dumps({
        'scope':'four revised development cases routed to authored clarification/rules; one new live model error question; not a model accuracy score',
        'results':results},ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':main()
