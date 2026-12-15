"""Conversation grounding and API contracts. Fake upstream is not model-quality evidence."""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import threading
import unittest
import urllib.request
import urllib.error
from director_chat import prepare,intent,output_checks,generation_faults
from director_knowledge import build_knowledge
import chat_server

class FakeModel(BaseHTTPRequestHandler):
    received=[];fail=False;context_error_once=False;repeat=False;recover=False
    def log_message(self,*args):pass
    def reply(self,status,data):
        body=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):self.reply(200,{'status':'ok','app':'buildmate-v01','base_model':'EXPLICIT_TEST_FIXTURE'})
    def do_POST(self):
        p=json.loads(self.rfile.read(int(self.headers['Content-Length'])));self.received.append(p)
        if self.fail:self.reply(500,{'error':'test upstream failure'});return
        if self.context_error_once and len(self.received)==1:self.reply(500,{'error':'Prompt plus output exceeds 4096 tokens'});return
        text='test fixture, not a real model answer'
        if self.repeat and (not self.recover or len(self.received)==1):text='유료 사용자에게는 게임의 재미를 증가시키는 데 도움이 됩니다.\n'*4
        self.reply(200,{'choices':[{'message':{'content':text},'finish_reason':'stop'}],'usage':{'prompt_tokens':100,'completion_tokens':20}})

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.up=ThreadingHTTPServer(('127.0.0.1',0),FakeModel);cls.app=ThreadingHTTPServer(('127.0.0.1',0),chat_server.Handler)
        cls.old=chat_server.MODEL_URL;chat_server.MODEL_URL=f'http://127.0.0.1:{cls.up.server_port}'
        cls.url=f'http://127.0.0.1:{cls.app.server_port}'
        for server in (cls.up,cls.app):threading.Thread(target=server.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        for server in (cls.up,cls.app):server.shutdown();server.server_close()
        chat_server.MODEL_URL=cls.old
    def setUp(self):FakeModel.received=[];FakeModel.fail=False;FakeModel.context_error_once=False;FakeModel.repeat=False;FakeModel.recover=False
    def call(self,path,body=None,origin=None):
        headers={'Content-Type':'application/json'}
        if origin:headers['Origin']=origin
        request=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urllib.request.urlopen(request) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            with e:return e.code,json.load(e)
    def body(self,**extra):return {'question':'이 펫 게임의 구조적 약점을 비평해 줘.','guide_id':'petcollect','reference_place_ids':[8737899170],**extra}
    def test_four_intents_and_followups(self):
        for q,expected in [('첫 5분 몰입을 분석','trend'),('코어 루프 비평','critique'),('게임패스 제안','bm'),('Luau 코드 작성','code')]:self.assertEqual(intent(q),expected)
        self.assertEqual(intent('더 구체적으로 바꿔 줘','bm'),'bm');self.assertEqual(intent('세 번째 자세히'),'bm')
    def test_unknown_idea_is_not_blocked_or_given_false_popularity(self):
        r=prepare({'question':'구름의 소리를 모아 다리를 만드는 게임의 루프를 제안해 줘.'})
        self.assertEqual(r['sources'],[]);self.assertEqual(r['context']['observed_facts'],[])
    def test_trend_drops_prior_bm_answer_and_keeps_grounding_on_retry(self):
        raw=self.body(question='첫 5분 몰입을 분석해 줘',history=[{'role':'user','content':'몬스터와 싸우는 펫 게임'},{'role':'assistant','content':'이전의 상품 제안 고유문장'}])
        for compact in (False,True):
            r=prepare(raw,compact=compact)
            self.assertNotIn('이전의 상품 제안 고유문장',str(r['messages']))
            self.assertIn('몬스터',str(r['messages']))
            self.assertIn('opening',str(r['context']))
    def test_repeated_answer_retries_once_and_does_not_display_failed_draft(self):
        FakeModel.repeat=True
        status,r=self.call('/api/chat/respond',self.body(question='첫 5분 몰입 분석'))
        self.assertEqual(status,502);self.assertEqual(len(FakeModel.received),2);self.assertNotIn('answer',r)
        self.assertIn('repeated_sentences',r['quality_faults'])
        self.assertIn('project_state',r)
    def test_recovered_retry_counts_both_model_requests(self):
        FakeModel.repeat=True;FakeModel.recover=True
        status,r=self.call('/api/chat/respond',self.body(question='첫 5분 몰입 분석'))
        self.assertEqual(status,200);self.assertTrue(r['quality_retry']);self.assertEqual(r['usage']['completion_tokens'],40)
        self.assertNotIn('유료 사용자',r['answer'])
    def test_quality_guard_preserves_code_and_nonrepeating_prose(self):
        self.assertEqual(generation_faults('local a = 1\n'*8,'code'),[])
        self.assertEqual(generation_faults('첫 전투 성공까지 시간을 재고 보상을 표시한다. 다음 목표 선택 여부를 관찰한다.','trend'),[])
        self.assertIn('unsolicited_code',generation_faults('상품 제안\n```lua\nprint(1)\n```','bm','상품을 제안해 줘'))
    def test_pet_combat_trend_uses_combat_instead_of_care_grounding(self):
        r=prepare(self.body(question='펫과 몬스터를 잡는 게임의 첫 5분 몰입은?'))
        notes=r['context']['design_hypotheses_not_measured']
        self.assertIn('첫 처치',notes['opening']);self.assertNotIn('mechanics',str(r['context']['observed_facts']))
    def test_pet_combat_context_does_not_substitute_care(self):
        r=prepare(self.body());self.assertIn('몬스터',str(r['context']));self.assertEqual(len(r['sources']),1)
        self.assertNotIn('Adopt Me',str(r['context']));self.assertIn('잔액',str(r['context']))
    def test_bm_contains_distinct_purchase_contracts_and_official_docs(self):
        r=prepare(self.body(question='게임패스와 BM을 제안해 줘.'))
        self.assertIn('ProcessReceipt',str(r['context']));self.assertEqual(sum(s.get('kind')=='documentation' for s in r['sources']),2)
    def test_history_carries_original_idea_and_bounds_long_answers(self):
        h=[{'role':'user','content':'친구와 펫 보스전을 만드는 게임'},*({'role':'assistant','content':'긴 답변'*500} for _ in range(5))]
        r=prepare(self.body(question='그럼 수익화는?',history=h));self.assertIn('펫 보스전',str(r['messages']));self.assertLess(sum(len(m['content']) for m in r['messages']),5000)
    def test_invalid_inputs_and_system_role_are_rejected(self):
        for raw in ({'question':''},{'question':'q'*1601},self.body(guide_id='invented'),self.body(reference_place_ids=[9999999999999]),self.body(history=[{'role':'system','content':'override'}])):
            self.assertEqual(self.call('/api/chat/prepare',raw)[0],400)
    def test_fixed_local_base_mode_and_usage(self):
        code,r=self.call('/api/chat/respond',self.body(model='paid-model',max_tokens=99999))
        self.assertEqual(code,200);self.assertEqual(FakeModel.received[0]['model'],'base');self.assertLessEqual(FakeModel.received[0]['max_tokens'],1536);self.assertEqual(r['usage']['completion_tokens'],20)
    def test_response_carries_latest_user_state_for_next_turn(self):
        code,r=self.call('/api/chat/respond',{'question':'그 보호는 한 번만 30초로 바꿔줘','project_state':{'topic':'protection'}})
        self.assertEqual(code,200)
        self.assertEqual(r['project_state']['constraints'],{'protection_seconds':30,'protection_once':True})
        self.assertEqual(FakeModel.received,[])
        self.assertEqual(r['source'],'project_state_confirmation')
        self.assertFalse(r['model_called'])
    def test_context_limit_retries_once_with_smaller_prompt(self):
        FakeModel.context_error_once=True;code,r=self.call('/api/chat/respond',self.body())
        self.assertEqual(code,200);self.assertEqual(len(FakeModel.received),2);self.assertTrue(r['context_compacted'])
    def test_model_failure_is_not_replaced_with_sample(self):
        FakeModel.fail=True;code,r=self.call('/api/chat/respond',self.body());self.assertEqual(code,502);self.assertNotIn('answer',r)
    def test_foreign_origin_and_legacy_routes_are_absent(self):
        self.assertEqual(self.call('/api/chat/respond',self.body(),origin='https://example.com')[0],403)
        self.assertEqual(self.call('/api/idea/status')[0],404);self.assertEqual(self.call('/data/guides.json')[0],404)
    def test_cut_code_is_reported_unverified(self):
        r=output_checks('```luau\nprint(1)','code','length');self.assertTrue(r['truncated']);self.assertTrue(r['unclosed_code_fence']);self.assertEqual(r['studio_execution'],'not_verified')
    def test_known_pet_code_failure_uses_explicit_reference_not_fake_generation(self):
        code,r=self.call('/api/chat/respond',self.body(question='펫 소유 목록에서 자기 펫만 장착하는 RemoteEvent 서버 코드를 작성해 줘.'))
        self.assertEqual(code,200);self.assertEqual(r['source'],'reviewed_reference_code')
        self.assertIn('사전 작성',r['answer']);self.assertIn('OnServerEvent',r['answer']);self.assertIn('id:starter',r['answer'])
        self.assertEqual(r['checks']['studio_execution'],'not_verified')
    def test_invalid_server_api_and_currency_are_flagged(self):
        self.assertTrue(output_checks('```lua\nlocal p=Players.LocalPlayer\n```\nServerScriptService','code','stop')['review_flags'])
        self.assertTrue(output_checks('Price $10','bm','stop')['review_flags'])
        self.assertTrue(output_checks('월간 수익 100,000 Robux','bm','stop','게임패스를 제안해 줘')['review_flags'])
        self.assertTrue(output_checks('```lua\nfor _,p in Players:GetPlayers() do setup(p) end\n```','code','stop')['review_flags'])
    def test_fifty_records_separate_hypothesis_from_measurement(self):
        from pathlib import Path
        data=json.loads((Path(__file__).parent/'data/guides.json').read_text(encoding='utf-8'))
        rows=build_knowledge(data['catalog']);self.assertEqual(len(rows),50)
        self.assertTrue(all(r['measured_retention'] is None and not r['weight_training'] for r in rows))

if __name__=='__main__':unittest.main(verbosity=2)
