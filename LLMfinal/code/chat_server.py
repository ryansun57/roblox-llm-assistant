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
from conversation_context import scope_conflicts
from response_text import answer_text
from code_examples import pet_equip_answer,pet_equip_test_instructions
from type_analysis import prepare_analysis,parse_analysis,render_analysis,validate_analysis
from egg_research import SLUG as DEEP_SLUG,parse_deep
from egg_profile import validate_conditioned
from egg_loss_case import TASK as LOSS_TASK,parse_loss,render_loss
from focused_cases import CASES,parse_case,render_case
from case_consult import render_consult
from research_qa import render_research,parse_research
from build_consult import prepare_build,build_answer_faults,build_clarification,reviewed_build_answer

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
    # Structured analysis is parsed and rendered server-side before it can reach the UI.
    return result,choice,text if prepared.get('mode')=='type_analysis' else answer_text(text,prepared['question'])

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
                state={'app':'buildmate-chat-v06','context_engine':'lexical-state-v1','connected':health.get('status')=='ok' and health.get('app')=='buildmate-v01','model':health.get('base_model'),'mode':'base','egg_rules_available':True,'rule_adapter_active':health.get('rule_adapter_active') is True}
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
        if self.path in ('/api/build/prepare','/api/build/respond'):
            self.build_request();return
        if self.path not in ('/api/chat/prepare','/api/chat/respond'):self.reply(404,{'error':'없는 경로입니다.'});return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=40000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('JSON 요청 크기·형식을 확인하세요.')
            raw=json.loads(self.rfile.read(size))
            if not isinstance(raw,dict) or raw.get('mode','director') not in ('director','egg_rules','type_analysis'):raise ValueError('대화 방식을 확인하세요.')
            rule_mode=raw.get('mode')=='egg_rules'
            type_mode=raw.get('mode')=='type_analysis'
            if rule_mode:EGG.messages(raw.get('question'));prepared={'mode':'egg_rules','supported_game':'Steal An Egg'}
            elif type_mode:prepared=prepare_analysis(raw)
            else:prepared=prepare(raw)
        except (ValueError,TypeError) as e:self.reply(400,{'error':str(e)});return
        if self.path.endswith('/prepare'):self.reply(200,prepared);return
        if prepared.get('case_clarification'):
            self.reply(200,{'answer':prepared['case_clarification'],'source':'case_clarification','intent':'case_clarification','case_state':prepared['case_state'],'model_called':False,'seconds':0,'usage':{'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}});return
        if not rule_mode and prepared.get('verified_fact'):
            fact=prepared['verified_fact']
            self.reply(200,{'answer':fact['answer'],'source':'verified_application_facts',
                'intent':'overview','fact_kind':fact['kind'],'guide_id':prepared['guide_id'],
                'reference_place_ids':prepared['reference_place_ids'],'project_state':prepared['project_state'],
                'sources':fact['sources'],'model_called':False,'seconds':0,
                'usage':{'prompt_tokens':0,'completion_tokens':0,'total_tokens':0},
                'checks':{'studio_execution':'not_performed'},'generated_utc':datetime.now(timezone.utc).isoformat()})
            return
        if not rule_mode and prepared.get('decision_confirmation'):
            self.reply(200,{'answer':prepared['decision_confirmation']['answer'],'source':'project_state_confirmation',
                'intent':prepared['intent'],'guide_id':prepared['guide_id'],'reference_place_ids':prepared['reference_place_ids'],
                'project_state':prepared['project_state'],'sources':[],'model_called':False,'seconds':0,
                'usage':{'prompt_tokens':0,'completion_tokens':0,'total_tokens':0},
                'checks':{'studio_execution':'not_performed','state_confirmation':True},'generated_utc':datetime.now(timezone.utc).isoformat()})
            return
        if not BUSY.acquire(blocking=False):self.reply(429,{'error':'앞선 답변을 생성 중입니다. 완료 후 다시 보내 주세요.'});return
        start=time.monotonic();compacted=False
        try:
            if type_mode:
                usage={};errors=[]
                for attempt in range(2):
                    result,choice,_=generate(prepared)
                    for k,v in (result.get('usage') or {}).items():
                        if type(v) is int:usage[k]=usage.get(k,0)+v
                    try:
                        if choice.get('finish_reason')=='length':raise ValueError('출력이 끝까지 생성되지 않았습니다.')
                        if prepared.get('research_qa'):obj=parse_research(choice['message']['content'],prepared['analysis_task'])
                        elif prepared['analysis_type']==DEEP_SLUG:
                            if prepared['analysis_task'] in CASES:obj=parse_case(choice['message']['content'],prepared['analysis_task'],prepared.get('design_profile'))
                            elif prepared['analysis_task']==LOSS_TASK:obj=parse_loss(choice['message']['content'],prepared.get('design_profile'))
                            else:
                                obj=parse_deep(choice['message']['content'],prepared['analysis_task'])
                                validate_conditioned(obj,prepared['analysis_task'],prepared.get('design_profile'))
                        else:
                            obj=parse_analysis(choice['message']['content'],prepared['analysis_task'])
                            validate_analysis(obj,prepared['analysis_type'],prepared['analysis_task'])
                        break
                    except (ValueError,TypeError) as e:
                        errors.append(str(e))
                        if attempt==1:
                            self.reply(502,{'error':'분석 초안이 형식·중복·수익화 조건 검사를 통과하지 못했습니다. 잘못된 초안을 표시하지 않았습니다.','quality_faults':errors,'usage':usage,'mode':'type_analysis'});return
                        prepared['messages'][0]['content']+='\n이전 초안 검사 실패: '+str(e)+(' 지정한 JSON 키를 빠짐없이 유지하고 공식 사실·추론·우리 제안을 구분한다.' if prepared['analysis_type']==DEEP_SLUG else ' 지정한 필드를 빠짐없이 짧게 작성하고 외형 상품의 성능 이점을 제안하지 않는다.')
                self.reply(200,{'answer':(render_research(obj,prepared['analysis_task']) if prepared.get('research_qa') else render_consult(obj,prepared) if prepared.get('case_state') else render_case(obj,prepared['analysis_task'],prepared.get('design_profile')) if prepared['analysis_task'] in CASES else render_loss(obj,prepared['design_profile']) if prepared['analysis_type']==DEEP_SLUG and prepared['analysis_task']==LOSS_TASK else render_analysis(obj,prepared['analysis_type'],prepared['analysis_task'],prepared.get('decision_plan'))),
                    'source':'type_analysis_llm','mode':'type_analysis','intent':prepared['intent'],
                    'generation_method':('model_edits_retrieved_design_case' if prepared['analysis_task'] in {LOSS_TASK,*CASES} else 'model_edits_author_reviewed_type_brief'),'new_lora_training':False,
                    'design_profile':prepared.get('design_profile'),'decision_plan':prepared.get('decision_plan'),
                    **({'case_state':prepared['case_state'],'case_changes':prepared['case_changes']} if prepared.get('case_state') else {}),
                    'design_artifact':({'plan':prepared['decision_plan'],'task':prepared['analysis_task'],'analysis_sections':obj,
                        'analysis_origin':'qwen_generated_from_conditioned_research_notes','studio_execution':'not_performed'} if prepared.get('decision_plan') else None),
                    'guide_id':prepared['guide_id'],'reference_place_ids':prepared['reference_place_ids'],
                    'sources':prepared['sources'],'usage':usage,'model_called':True,'quality_retry':bool(errors),
                    'seconds':round(time.monotonic()-start,1),'finish_reason':'stop',
                    'checks':{'studio_execution':'not_performed','analysis_validity':'authored_hypotheses_not_measured','semantic_correctness':'requires_review','review_flags':[]},
                    'generated_utc':datetime.now(timezone.utc).isoformat()})
                return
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
            faults+=scope_conflicts(text,prepared['project_state'])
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
                remaining+=scope_conflicts(text,prepared['project_state'])
                if prepared['intent']!='code' and choice.get('finish_reason')=='length':remaining.append('truncated_prose')
                if remaining:
                    self.reply(502,{'error':'모델 응답에서 반복·주제 이탈·불필요한 코드 또는 출력 잘림이 감지되어 답변을 표시하지 않았습니다. 한 번 자동 재시도했지만 해결되지 않았습니다.','quality_faults':remaining,'quality_retry':True,'usage':total_usage,
                        'project_state':prepared['project_state'],'guide_id':prepared['guide_id'],'reference_place_ids':prepared['reference_place_ids']})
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
                'project_state':prepared['project_state'],'retrieval':prepared['retrieval'],
                'usage':total_usage,'quality_retry':retried,'initial_quality_faults':faults,'seconds':round(time.monotonic()-start,1),'finish_reason':choice.get('finish_reason'),
                'context_compacted':compacted,'mode':'base','generated_utc':datetime.now(timezone.utc).isoformat()})
        except ModelError as e:self.reply(502,{'error':str(e),'project_state':prepared.get('project_state'),'guide_id':prepared.get('guide_id'),'reference_place_ids':prepared.get('reference_place_ids')})
        except (OSError,ValueError,KeyError,IndexError,TypeError):self.reply(503,{'error':'모델의 정상 응답을 받지 못했습니다. CONNECT_MODEL.cmd 연결을 확인해 주세요. 예제 답변으로 대체하지 않았습니다.','project_state':prepared.get('project_state'),'guide_id':prepared.get('guide_id'),'reference_place_ids':prepared.get('reference_place_ids')})
        finally:BUSY.release()

    def build_request(self):
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=24000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('JSON 형식과 크기를 확인하세요.')
            raw=json.loads(self.rfile.read(size))
            prepared=prepare_build(raw)
        except (ValueError,TypeError) as e:self.reply(400,{'error':str(e)});return
        if self.path.endswith('/prepare'):self.reply(200,prepared);return
        clarification=build_clarification(raw)
        if clarification:
            self.reply(200,{'answer':clarification,'source':'case_clarification','intent':'build','stage':prepared['stage'],
                            'model_called':False,'seconds':0,'usage':{'prompt_tokens':0,'completion_tokens':0},
                            'checks':{'studio_execution':'not_verified','truncated':False,'review_flags':[]},'sources':[]})
            return
        reference=reviewed_build_answer(raw,prepared)
        if reference:
            self.reply(200,{'answer':reference,'source':'reviewed_build_rules','intent':'build','stage':prepared['stage'],
                            'model_called':False,'seconds':0,'usage':{'prompt_tokens':0,'completion_tokens':0},
                            'checks':{'studio_execution':'not_verified','truncated':False,'review_flags':[]},'sources':[]})
            return
        if not BUSY.acquire(blocking=False):self.reply(429,{'error':'다른 답변 생성이 끝난 후 다시 시도해 주세요.'});return
        start=time.monotonic()
        model_attempted=False
        try:
            model_attempted=True
            result,choice,answer=generate(prepared)
            faults=build_answer_faults(answer,prepared['context_question'])+generation_faults(answer,'overview',prepared['question'])
            if choice.get('finish_reason')=='length':faults.append('truncated_build_answer')
            initial_faults=list(faults)
            total_usage=dict(result.get('usage') or {})
            if faults:
                prepared['messages'][0]['content']+='\n직전 초안은 코드 규칙 충돌 또는 잘림으로 폐기했다. authoritative_code_rules와 실제 코드만 근거로 세 문장 이내로 다시 답하라. 사망은 퇴장이 아니다. collect는 적립이 아니라 회수다.'
                prepared['max_tokens']=350
                result,choice,answer=generate(prepared)
                for key,value in (result.get('usage') or {}).items():
                    if type(value) is int:total_usage[key]=total_usage.get(key,0)+value
                faults=build_answer_faults(answer,prepared['context_question'])+generation_faults(answer,'overview',prepared['question'])
                if choice.get('finish_reason')=='length':faults.append('truncated_build_answer')
            if faults:
                self.reply(422,{'error':'모델 답변에 반복 또는 코드 규칙과 다른 설명이 있어 표시하지 않았습니다. 기준 코드의 규칙을 확인해 주세요.',
                                'quality_faults':faults,'initial_quality_faults':initial_faults,'quality_retry':True,'usage':total_usage,'model_called':True,'stage':prepared['stage'],
                                'reviewed_guidance':prepared['reviewed_guidance']});return
            checks=output_checks(answer,'code' if re.search(r'코드|luau|스크립트',prepared['question'],re.I) else 'overview',choice.get('finish_reason'),prepared['question'])
            self.reply(200,{'answer':answer,'source':'local_llm_generation','intent':'build','stage':prepared['stage'],
                            'model_called':True,'quality_retry':bool(initial_faults),'initial_quality_faults':initial_faults,'seconds':round(time.monotonic()-start,2),'usage':total_usage,
                            'checks':checks,'sources':prepared['sources'],'code_grounding':prepared['code_grounding']})
        except (ModelError,OSError,ValueError,KeyError,IndexError,TypeError):
            self.reply(503,{'error':'모델 연결 또는 생성 실패입니다. 단계 가이드·Luau 참고 코드는 연결 없이 사용할 수 있습니다.','model_called':model_attempted,
                            'reviewed_guidance':prepared['reviewed_guidance']})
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
