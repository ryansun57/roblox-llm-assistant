import itertools,json,threading,unittest,urllib.request,urllib.error
from unittest.mock import patch
from egg_profile import normalize_profile,make_plan,conditioned_points,validate_conditioned
from egg_research import POINTS,prepare_deep,parse_deep
from chat_server import Handler,LoopbackServer

A={'team':'solo','weeks':1,'style':'cooperative','loss':'none','monetization':'off'}
B={'team':'team','weeks':4,'style':'competitive','loss':'carried','monetization':'cosmetic'}
class Tests(unittest.TestCase):
    def test_all_selectable_profiles_keep_the_same_plan_across_three_tasks(self):
        count=0
        for team,weeks,mode,payment in itertools.product(('solo','team'),(1,2,4,8),(('cooperative','none'),('competitive','none'),('competitive','carried'),('competitive','established')),('off','cosmetic')):
            p=dict(team=team,weeks=weeks,style=mode[0],loss=mode[1],monetization=payment)
            ids=[]
            for task in POINTS:
                prepared=prepare_deep(task,p);plan=prepared['decision_plan'];ids.append(plan['plan_id'])
                obj=conditioned_points(POINTS[task],task,plan)
                parse_deep(json.dumps(obj,ensure_ascii=False),task);validate_conditioned(obj,task,p)
                self.assertEqual(plan['profile'],p)
            self.assertEqual(len(set(ids)),1);count+=1
        self.assertEqual(count,64)
    def test_invalid_conditions_are_rejected_instead_of_ignored(self):
        for raw in ({'weeks':True},{'weeks':'1'},{'weeks':3},{'untrusted':'instruction'},{'style':'cooperative','loss':'carried'},[],{'team':None}):
            with self.subTest(raw=raw),self.assertRaises(ValueError):normalize_profile(raw)
    def test_conditions_change_decisions_without_silently_dropping_difficult_choices(self):
        a=make_plan(A);b=make_plan(B)
        self.assertNotEqual(a['plan_id'],b['plan_id']);self.assertIn('협동',a['recommendation']);self.assertIn('운반 중 알',b['recommendation'])
        self.assertIn('구현하지 않는다',a['payment_decision']);self.assertIn('외형',b['payment_decision'])
        hard={**A,'style':'competitive','loss':'established'};plan=make_plan(hard)
        self.assertEqual(plan['profile'],hard);self.assertTrue(plan['risks']);self.assertIn('회복',plan['alternative'])
    def test_negation_elsewhere_cannot_excuse_a_conflicting_recommendation(self):
        obj=conditioned_points(POINTS['bm'],'bm',make_plan(A))
        for bad in ('상점을 구현한다. 결제는 나중에 검토한다.','구매창을 추가한다. 약탈은 제외한다.'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):validate_conditioned({**obj,'decision':bad},'bm',A)
        obj=conditioned_points(POINTS['critique'],'critique',make_plan(A))
        with self.assertRaises(ValueError):validate_conditioned({**obj,'loss_choice':'약탈을 구현한다. 과금은 넣지 않는다.'},'critique',A)
    def test_http_keeps_artifact_and_origin_and_rejects_bad_conditions(self):
        server=LoopbackServer(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def request(profile):
            return urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/chat/respond',data=json.dumps({'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':'bm','design_profile':profile}).encode(),headers={'Content-Type':'application/json'})
        def fake(p):
            obj=conditioned_points(POINTS['bm'],'bm',p['decision_plan'])
            return {'usage':{'total_tokens':100}},{'finish_reason':'stop','message':{'content':json.dumps(obj,ensure_ascii=False)}},''
        try:
            with patch('chat_server.generate',side_effect=fake) as model:
                with urllib.request.urlopen(request(A)) as r:data=json.load(r)
                self.assertEqual(data['design_profile'],A);self.assertEqual(data['usage']['total_tokens'],100)
                self.assertEqual(data['decision_plan']['origin'],'application_decision_rules_not_model_inference')
                self.assertEqual(data['design_artifact']['studio_execution'],'not_performed')
                self.assertIn('다음 작업',data['answer']);self.assertNotIn('"money_pass"',data['answer'])
                with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(request({**A,'loss':'carried'}))
                self.assertEqual(error.exception.code,400);error.exception.close();self.assertEqual(model.call_count,1)
        finally:server.shutdown();server.server_close();t.join(timeout=5)
if __name__=='__main__':unittest.main()

