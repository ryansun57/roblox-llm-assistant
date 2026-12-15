import json,threading,unittest,urllib.request,urllib.error
from unittest.mock import patch
from egg_loss_case import prepare_loss,parse_loss,render_loss,implementation_prompt,OPTIONS
from type_analysis import prepare_analysis
from chat_server import LoopbackServer,Handler
P={'team':'solo','weeks':1,'style':'competitive','loss':'carried','monetization':'off'}
def answer():
 return {'choice_id':'anchor','diagnosis':'첫 알 손실이 부화와 첫 수입 이전에 일어나면 다음 시도의 목표와 재원을 이해하지 못할 수 있다. 실제 이탈 원인으로 단정하지 않고 조작과 대기를 따로 관찰한다.',
 'choice_reason':'혼자 짧게 만드는 조건에서는 기존 기본 펫을 보존하는 A안부터 권한다. 별도 경로와 첫 실패 판정의 구현 부담을 줄이는 대신 기지 전체를 지키는 긴장은 약해진다.',
 'abuse_response':'최초 지급 기록이 재접속 때 초기화되면 기본 펫을 반복 획득할 수 있다. 귀속 기본 펫과 계정별 최초 보상 ID를 함께 확인하고 양도와 복제 대상에서 제외한다.',
 'test_decision':'첫 손실을 관찰한 사람 전체를 분모로 같은 세션 재획득 시도를 기록한다. 나간 사람을 빼지 말고 다음 시도 준비가 남는지와 복구 뒤의 중복 지급도 함께 확인한다.',
 'revise_when':'기본 수입이 남는데도 재도전하지 않으면 안전 보상을 더 주기 전에 이동 경로와 실패 안내를 확인한다. 경로를 이해하지 못하는 관찰이 반복되면 작은 연습 회차인 C안을 비교한다.'}
class Tests(unittest.TestCase):
 def test_deep_question_routes_without_changing_the_three_generic_tasks(self):
  p=prepare_analysis({'analysis_type':'steal_egg_deep','analysis_task':'first_loss','design_profile':P});self.assertEqual(p['intent'],'first_loss')
  self.assertEqual(p['design_profile'],P);self.assertLessEqual(p['max_tokens'],1536)
  with self.assertRaises(ValueError):prepare_analysis({'analysis_type':'pets','analysis_task':'first_loss'})
 def test_choices_are_identifiable_and_prompt_contains_failure_contract(self):
  for key in OPTIONS:
   obj={**answer(),'choice_id':key};rendered=render_loss(obj,P)
   self.assertIn('직접 플레이 관찰은 확보하지 않았다',rendered);self.assertIn('D1',rendered)
   prompt=implementation_prompt(P,key)
   for term in ('AVAILABLE','CARRIED','DELIVERED','LOST','재접속','저장','서버'):self.assertIn(term,prompt)
   self.assertIn('퇴장한 사람도 분모',rendered)
 def test_unverified_claims_unknown_choices_and_repetition_are_rejected(self):
  for update in ({'choice_id':'guaranteed_retention'},{'diagnosis':'직접 플레이해서 확인했다. '+answer()['diagnosis']},{'test_decision':'유지율은 90% 개선된다. '+answer()['test_decision']},{'revise_when':answer()['diagnosis']}):
   with self.subTest(update=update),self.assertRaises(ValueError):parse_loss(json.dumps({**answer(),**update},ensure_ascii=False),P)
 def test_cooperative_and_high_loss_selections_are_explicit_in_context(self):
  coop={**P,'style':'cooperative','loss':'none'};high={**P,'loss':'established'}
  self.assertIn('환경 사망',render_loss(answer(),coop));self.assertIn('예외로 보존하는 수정 제안',render_loss(answer(),high))
 def test_http_new_case_keeps_usage_origin_and_exportable_sections(self):
  server=LoopbackServer(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/chat/respond',data=json.dumps({'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':'first_loss','design_profile':P}).encode(),headers={'Content-Type':'application/json'})
  try:
   with patch('chat_server.generate',return_value=({'usage':{'total_tokens':77}},{'finish_reason':'stop','message':{'content':json.dumps(answer(),ensure_ascii=False)}},'')):
    with urllib.request.urlopen(req) as r:result=json.load(r)
    self.assertEqual(result['generation_method'],'model_edits_retrieved_design_case');self.assertEqual(result['usage']['total_tokens'],77)
    self.assertEqual(result['design_artifact']['analysis_sections']['choice_id'],'anchor');self.assertNotIn('"choice_id"',result['answer'])
  finally:server.shutdown();server.server_close();t.join(timeout=5)
if __name__=='__main__':unittest.main()
