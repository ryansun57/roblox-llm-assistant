import json,threading,unittest,urllib.request
from unittest.mock import patch
from case_consult import prepare_consult,render_consult
from focused_cases import CASES,prepare_case,parse_case,brief
from egg_loss_case import focused_brief
from chat_server import LoopbackServer,Handler
P={'team':'solo','weeks':1,'style':'competitive','loss':'carried','monetization':'off'}
def initial():return prepare_consult({'question':'第一ケース','case_topic':'first_loss','design_profile':P})
class Tests(unittest.TestCase):
 def test_followup_changes_only_requested_asset_policy_and_inherits_state(self):
  a=initial();b=prepare_consult({'question':'기본 펫도 잃게 하고 싶어','case_state':a['case_state']})
  self.assertEqual(b['design_profile']['loss'],'established');self.assertEqual(b['design_profile']['monetization'],'off')
  self.assertTrue(b['case_followup']);self.assertTrue(b['case_changes']);self.assertEqual(focused_brief(b['design_profile'])['choice_id'],'practice')
  text=render_consult(focused_brief(b['design_profile']),b)
  self.assertIn('기존 설계에서 바뀌는 점',text);self.assertNotIn('### B · 첫 손실',text)
 def test_one_day_is_explicit_and_does_not_pretend_to_change_general_weeks(self):
  a=initial();b=prepare_consult({'question':'혼자 하루 만에 만들려면?','case_state':a['case_state']})
  self.assertEqual(b['case_state']['timebox'],'one_day');self.assertEqual(b['design_profile']['weeks'],1)
  self.assertNotEqual(a['decision_plan']['plan_id'],b['decision_plan']['plan_id'])
  self.assertIn('하루',b['messages'][1]['content']);self.assertIn('로컬',render_consult(focused_brief(P),b))
 def test_unknown_conflicting_or_unsupported_time_preserves_previous_state(self):
  a=initial()
  for q in ('그건 어떻게 해?','11일 안에 끝내려면?','3주로 바꿔줘'):
   x=prepare_consult({'question':q,'case_state':a['case_state']});self.assertIn('case_clarification',x);self.assertEqual(x['case_state'],a['case_state'])
  coop=prepare_consult({'question':'협동으로 바꾸자','case_state':a['case_state']})
  self.assertEqual(coop['design_profile']['loss'],'none')
  conflict=prepare_consult({'question':'기본 펫도 잃게 하고 싶어','case_state':coop['case_state']})
  self.assertIn('case_clarification',conflict);self.assertEqual(conflict['case_state'],coop['case_state'])
 def test_negation_does_not_turn_protection_into_asset_loss(self):
  a=initial();b=prepare_consult({'question':'기본 펫은 안 잃게 하고 싶어','case_state':a['case_state']})
  self.assertEqual(b['design_profile']['loss'],'carried')
  positive=prepare_consult({'question':'기본 펫도 잃게 하고 싶고 결제는 안 넣고','case_state':a['case_state']})
  self.assertEqual(positive['design_profile']['loss'],'established')
  negative=prepare_consult({'question':'기본 펫은 잃기 싫어','case_state':a['case_state']})
  self.assertEqual(negative['design_profile']['loss'],'carried')
 def test_topic_switches_and_payment_exclusion_persist(self):
  a=initial();b=prepare_consult({'question':'부화 대기 중 할 일이 없어','case_state':a['case_state']})
  self.assertEqual(b['analysis_task'],'hatch_wait');self.assertEqual(b['design_profile'],P)
  c=prepare_consult({'question':'고인물이 너무 빨라','case_state':b['case_state']})
  self.assertEqual(c['analysis_task'],'growth_gap');self.assertEqual(c['design_profile']['monetization'],'off')
 def test_new_cases_have_valid_distinct_briefs_and_coop_has_no_pvp_recommendation(self):
  for task in CASES:
   for profile in (P,{**P,'style':'cooperative','loss':'none'}):
    p=prepare_case(task,profile);obj=brief(task,profile);parse_case(json.dumps(obj,ensure_ascii=False),task,profile)
    self.assertLessEqual(p['max_tokens'],1536)
  self.assertEqual(brief('growth_gap',{**P,'style':'cooperative','loss':'none'})['choice_id'],'route_choice')
  with self.assertRaises(ValueError):parse_case(json.dumps({**brief('hatch_wait',P),'choice_id':'offline'},ensure_ascii=False),'hatch_wait',P)
 def test_false_progress_report_is_rejected_instead_of_becoming_a_diagnosis(self):
  obj=brief('hatch_wait',P);obj['diagnosis']='개발자가 혼자 진행하며 1주간 목표를 달성했지만 첫 알을 기다리게 된다. 운반과 펫 수입의 연결을 먼저 확인해야 한다. 실제 원작의 이탈 원인은 모른다.'
  with self.assertRaises(ValueError):parse_case(json.dumps(obj,ensure_ascii=False),'hatch_wait',P)
 def test_http_clarification_uses_no_model_and_new_case_counts_real_usage(self):
  server=LoopbackServer(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  def req(raw):return urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/chat/respond',data=json.dumps({'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':'consult',**raw}).encode(),headers={'Content-Type':'application/json'})
  try:
   with patch('chat_server.generate') as model:
    with urllib.request.urlopen(req({'question':'그거 어떻게 해?','case_state':initial()['case_state']})) as r:d=json.load(r)
    self.assertFalse(d['model_called']);model.assert_not_called();self.assertEqual(d['usage']['total_tokens'],0)
   def fake(p):return {'usage':{'total_tokens':55}},{'finish_reason':'stop','message':{'content':json.dumps(brief(p['analysis_task'],p['design_profile']),ensure_ascii=False)}},''
   with patch('chat_server.generate',side_effect=fake):
    with urllib.request.urlopen(req({'question':'부화 중 할 일이 없어','case_topic':'hatch_wait','design_profile':P})) as r:d=json.load(r)
    self.assertEqual(d['case_state']['topic'],'hatch_wait');self.assertEqual(d['usage']['total_tokens'],55);self.assertNotIn('"choice_id"',d['answer'])
  finally:server.shutdown();server.server_close();t.join(timeout=5)
if __name__=='__main__':unittest.main()
