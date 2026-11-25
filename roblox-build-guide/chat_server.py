"""Serve the conversation app; only proxies the existing loopback Ubuntu model tunnel."""
import argparse
from datetime import datetime,timezone
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
import re
from pathlib import Path
import threading
import time
from urllib.parse import urlsplit
import urllib.request
import urllib.error
import webbrowser
import importlib.util
from director_chat import prepare,output_checks,generation_faults
from response_text import answer_text
from code_examples import pet_equip_answer,pet_equip_test_instructions

ROOT=Path(__file__).resolve().parent
MODEL_URL='http://127.0.0.1:8080'
BUSY=threading.Lock()
_spec=importlib.util.spec_from_file_location('buildmate_egg_rules',ROOT/'rule_support/interpreter.py')
EGG=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EGG)

class ModelError(Exception):pass
class LoopbackServer(ThreadingHTTPServer):
    allow_reuse_address=False
def generate(prepared):
    payload={'model':'base','messages':prepared['messages'],'max_tokens':prepared['max_tokens'],'temperature':0,'stream':False}
    request=urllib.request.Request(MODEL_URL+'/v1/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(request,timeout=180 if prepared['intent']=='code' else 85) as response:result=json.load(response)
    except urllib.error.HTTPError as e:
        with e:
            try:message=json.load(e).get('error','모델 요청 실패')
            except ValueError:message='모델 요청 실패'
        raise ModelError(str(message)[:500]) from None
    choice=result['choices'][0];text=choice['message']['content']
    if not isinstance(text,str) or not text.strip():raise ValueError('빈 모델 응답')
    return result,choice,answer_text(text,prepared['question'])

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
    def reply(self,status,data):
        payload=json.dumps(data,ensure_ascii=False).encode();self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(payload)))
        self.send_header('Cache-Control','no-store');self.end_headers()
        try:self.wfile.write(payload)
        except (BrokenPipeError,ConnectionResetError):pass
    def valid_origin(self):
        hosts=(f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        return self.headers.get('Host') in hosts and self.headers.get('Origin') in (None,*('http://'+h for h in hosts))
    def do_GET(self):
        if not self.valid_origin():self.reply(403,{'error':'이 로컬 화면에서만 사용할 수 있습니다.'});return
        path=urlsplit(self.path).path
        if path=='/api/chat/status':
            try:
                with urllib.request.urlopen(MODEL_URL+'/health',timeout=3) as r:health=json.load(r)
                state={'app':'buildmate-chat-v06','connected':health.get('status')=='ok' and health.get('app')=='buildmate-v01','model':health.get('base_model'),'mode':'base','egg_rules_available':True,'rule_adapter_active':health.get('rule_adapter_active') is True}
                try:
                    with urllib.request.urlopen('http://127.0.0.1:8892/status',timeout=1) as r:state['training_status']=json.load(r).get('status')
                except (OSError,ValueError):pass
                self.reply(200,state)
            except (OSError,ValueError):self.reply(200,{'app':'buildmate-chat-v06','connected':False})
        elif path in ('/','/index.html'):super().do_GET()
        elif path=='/favicon.ico':self.send_response(204);self.end_headers()
        else:self.reply(404,{'error':'없는 경로입니다.'})
    def do_HEAD(self):
        if not self.valid_origin() or urlsplit(self.path).path not in ('/','/index.html'):self.send_error(404);return
        super().do_HEAD()
    def do_POST(self):
        if not self.valid_origin():self.reply(403,{'error':'허용되지 않은 요청 출처입니다.'});return
        if self.path not in ('/api/chat/prepare','/api/chat/respond'):self.reply(404,{'error':'없는 경로입니다.'});return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=40000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('JSON 요청 크기·형식을 확인하세요.')
            raw=json.loads(self.rfile.read(size))
            if not isinstance(raw,dict) or raw.get('mode','director') not in ('director','egg_rules'):raise ValueError('대화 방식을 확인하세요.')
            rule_mode=raw.get('mode')=='egg_rules'
            if rule_mode:EGG.messages(raw.get('question'));prepared={'mode':'egg_rules','supported_game':'Steal An Egg'}
            else:prepared=prepare(raw)
        except (ValueError,TypeError) as e:self.reply(400,{'error':str(e)});return
        if self.path.endswith('/prepare'):self.reply(200,prepared);return
        if not BUSY.acquire(blocking=False):self.reply(429,{'error':'앞선 답변을 생성 중입니다. 완료 후 다시 보내 주세요.'});return
        start=time.monotonic();compacted=False
        try:
            if rule_mode:
                value=EGG.interpret(raw['question'])
                if value['status']!='ok':self.reply(503,{'error':value['answer']});return
                parsed=value['interpretation'];rule=EGG.RULES[parsed['intent']]
                self.reply(200,{'answer':value['answer'],'source':'rule_interpreter_db','intent':parsed['intent'],'rule_title':rule['title'],'guide_id':'base','sources':[{'title':'Steal An Egg · 참고 게임','url':'https://www.roblox.com/games/107778070777162'}],
                    'checks':{'truncated':False,'review_flags':[],'studio_execution':'not_verified','semantic_correctness':'requires_evaluation'},'usage':value.get('usage'),'seconds':round(time.monotonic()-start,1),'mode':value.get('model_mode','base')})
                return
            try:result,choice,text=generate(prepared)
            except ModelError as e:
                if '4096' not in str(e):raise
                prepared=prepare(raw,compact=True);compacted=True;result,choice,text=generate(prepared)
            faults=generation_faults(text,prepared['intent'],prepared['question'])
            if prepared['intent']!='code' and choice.get('finish_reason')=='length':faults.append('truncated_prose')
            retried=False
            total_usage=dict(result.get('usage') or {})
            if faults:
                retried=True
                prepared=prepare(raw,compact=True)
                prepared['messages'][0]['content']+='\n직전 초안은 반복 또는 요청하지 않은 상품 설명으로 폐기했다. 이번 질문에만 짧게 답하고 각 항목을 한 번만 설명하라.'
                result,choice,text=generate(prepared)
                for key in ('prompt_tokens','completion_tokens','total_tokens'):
                    if isinstance(result.get('usage',{}).get(key),int):total_usage[key]=total_usage.get(key,0)+result['usage'][key]
                remaining=generation_faults(text,prepared['intent'],prepared['question'])
                if prepared['intent']!='code' and choice.get('finish_reason')=='length':remaining.append('truncated_prose')
                if remaining:
                    self.reply(502,{'error':'모델 응답에서 반복·주제 이탈·불필요한 코드 또는 출력 잘림이 감지되어 답변을 표시하지 않았습니다. 한 번 자동 재시도했지만 해결되지 않았습니다. 새 대화에서 게임과 질문을 짧게 적어 주세요.','quality_faults':remaining,'quality_retry':True,'usage':total_usage})
                    return
            checks=output_checks(text,prepared['intent'],choice.get('finish_reason'),prepared['question'])
            source='local_llm_generation';discarded_flags=[]
            if prepared['intent']=='code' and prepared['context'].get('design_hypotheses_not_measured',{}).get('minimal_reference'):
                if 'EquipPetRequest' not in text or 'EquippedPetId' not in text:checks['review_flags'].append('모델 코드가 예제의 RemoteEvent·Attribute 계약을 제공하지 않았습니다.')
                if checks['review_flags'] or checks['code_request_without_code'] or checks['truncated']:
                    discarded_flags=checks['review_flags'];text=pet_equip_answer();source='reviewed_reference_code'
                else:
                    block=re.search(r'```[^\n]*\n[\s\S]*?```',text).group()
                    text='## 펫 소유권·장착 코드 초안\nServerScriptService에 Script 하나로 배치하세요. 아래 코드는 LLM 초안이며, 이어지는 적용·테스트 방법은 사전 작성한 참고 안내입니다. 저장·외형·전투는 포함하지 않습니다.\n\n'+block+'\n\n'+pet_equip_test_instructions()
                checks=output_checks(text,'code','stop',prepared['question'])
            self.reply(200,{'answer':text,'source':source,'discarded_draft_flags':discarded_flags,'intent':prepared['intent'],'guide_id':prepared['guide_id'],
                'reference_place_ids':prepared['reference_place_ids'],'sources':prepared['sources'],'checks':checks,
                'usage':total_usage,'quality_retry':retried,'initial_quality_faults':faults,'seconds':round(time.monotonic()-start,1),'finish_reason':choice.get('finish_reason'),
                'context_compacted':compacted,'mode':'base','generated_utc':datetime.now(timezone.utc).isoformat()})
        except ModelError as e:self.reply(502,{'error':str(e)})
        except (OSError,ValueError,KeyError,IndexError,TypeError):self.reply(503,{'error':'모델의 정상 응답을 받지 못했습니다. CONNECT_MODEL.cmd 연결을 확인해 주세요. 예제 답변으로 대체하지 않았습니다.'})
        finally:BUSY.release()

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8870);p.add_argument('--no-browser',action='store_true');args=p.parse_args()
    url=f'http://127.0.0.1:{args.port}/#chat'
    try:server=LoopbackServer(('127.0.0.1',args.port),Handler)
    except OSError:
        with urllib.request.urlopen(f'http://127.0.0.1:{args.port}/api/chat/status',timeout=5) as r:existing=json.load(r)
        if existing.get('app')!='buildmate-chat-v06':raise RuntimeError('대화 앱 포트가 다른 프로그램에서 사용 중입니다.')
        print('BUILD MATE is already running: '+url,flush=True)
        if not args.no_browser:webbrowser.open(url)
        return
    print('BUILD MATE CHAT: '+url,flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
