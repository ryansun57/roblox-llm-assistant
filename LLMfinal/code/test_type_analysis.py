import json,threading,unittest,urllib.request,urllib.error
from unittest.mock import patch
from type_analysis import BRIEFS,TASKS,FIELDS,prepare_analysis,parse_analysis,render_analysis,validate_analysis
from analysis_content import required_points
from director_knowledge import TYPE_ANALYSIS
from chat_server import Handler,LoopbackServer

class Tests(unittest.TestCase):
    def test_all_thirty_profiles_have_valid_briefs_and_distinct_tasks(self):
        for slug in BRIEFS:
            for task in TASKS:
                p=prepare_analysis({'analysis_type':slug,'analysis_task':task})
                points=required_points(slug,task,TYPE_ANALYSIS[slug],BRIEFS[slug])
                obj=parse_analysis(json.dumps(points,ensure_ascii=False),task)
                answer=render_analysis(obj,slug,task)
                self.assertNotIn('```',answer);self.assertNotIn('"motivation_1"',answer)
                self.assertIn('실제 흥행 원인',answer);self.assertEqual(len(p['sources']),7 if task=='bm' else 5)
                self.assertEqual(p['mode'],'type_analysis')
    def test_rejects_unknown_types_tasks_and_internal_payload(self):
        for raw in ({'analysis_type':'unknown','analysis_task':'bm'},{'analysis_type':'base','analysis_task':'code'}):
            with self.assertRaises(ValueError):prepare_analysis(raw)
        with self.assertRaises(ValueError):parse_analysis('{"answer":"겉으로만 맞는 다른 형식"}','trend')
    def test_rejects_paid_performance_advantage_even_with_free_clause(self):
        obj=required_points('base','bm',TYPE_ANALYSIS['base'],BRIEFS['base'])
        for bad in ('운반 속도를 높이고 수입을 증가시킨다.','무료 이용자도 동일하게 진행하지만 유료 운반 속도를 높여준다.'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):parse_analysis(json.dumps({**obj,'value_2':bad},ensure_ascii=False),'bm')
    def test_critical_fields_missing_or_invented_statistics_rejected(self):
        obj=required_points('base','trend',TYPE_ANALYSIS['base'],BRIEFS['base'])
        obj['metric_1']='유지율은 90%로 검증됐다고 설명합니다.'
        with self.assertRaises(ValueError):parse_analysis(json.dumps(obj,ensure_ascii=False),'trend')
    def test_generic_pet_motivation_cannot_pass_as_specific_analysis(self):
        obj=required_points('pets','trend',TYPE_ANALYSIS['pets'],BRIEFS['pets'])
        validate_analysis(obj,'pets','trend')
        obj['motivation_1']='반응을 통해 유저와의 애착을 강화합니다.'
        with self.assertRaises(ValueError):validate_analysis(obj,'pets','trend')
    def test_http_generates_renders_and_counts_usage_without_raw_json(self):
        server=LoopbackServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def fake(prepared):
            obj=required_points(prepared['analysis_type'],prepared['analysis_task'],TYPE_ANALYSIS[prepared['analysis_type']],BRIEFS[prepared['analysis_type']])
            return {'usage':{'prompt_tokens':123,'completion_tokens':45,'total_tokens':168}},{'finish_reason':'stop','message':{'content':json.dumps(obj,ensure_ascii=False)}},''
        try:
            with patch('chat_server.generate',side_effect=fake) as model:
                req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/chat/respond',data=json.dumps({'mode':'type_analysis','analysis_type':'base','analysis_task':'bm'}).encode(),headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(req) as r:value=json.load(r)
                self.assertEqual(value['source'],'type_analysis_llm');self.assertTrue(value['model_called'])
                self.assertEqual(value['usage']['total_tokens'],168);self.assertNotIn('"value_1"',value['answer']);self.assertEqual(model.call_count,1)
            with patch('chat_server.generate',return_value=({'usage':{}},{'finish_reason':'stop','message':{'content':'{}'}},'')) as model:
                with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(req)
                self.assertEqual(error.exception.code,502);self.assertEqual(model.call_count,2)
                error.exception.close()
        finally:server.shutdown();server.server_close();thread.join(timeout=5)

if __name__=='__main__':unittest.main()
