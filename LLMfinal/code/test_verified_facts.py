import json,threading,unittest,urllib.request
from pathlib import Path
from unittest.mock import patch
from verified_facts import direct_fact
from director_chat import prepare
from chat_server import Handler,LoopbackServer

DATA=json.loads((Path(__file__).parent/'data/guides.json').read_text(encoding='utf-8'))
EGG=107778070777162

class FactTests(unittest.TestCase):
    def test_dated_snapshot_never_becomes_live_count(self):
        for q in ('Steal An Egg 지금 몇 명이 하고 있어?','알훔치기 접속자 수 알려줘'):
            r=direct_fact(q,DATA['catalog'])
            self.assertEqual(r['kind'],'catalog_snapshot')
            self.assertIn('639,496',r['answer']);self.assertIn('2026년 11월 24일',r['answer'])
            self.assertIn('지금의 접속자 수는 이 자료만으로 확인할 수 없어요',r['answer'])
    def test_unknown_names_and_multiple_games_do_not_use_selected_guide(self):
        for q in ('없는게임 지금 몇 명이 하고 있어?','Steal An Egg랑 Adopt Me 지금 몇 명이 하고 있어?'):
            r=direct_fact(q,DATA['catalog'],[EGG]);self.assertEqual(r['kind'],'catalog_clarification')
        self.assertEqual(direct_fact('그 게임 지금 몇 명이 하고 있어?',DATA['catalog'],[EGG])['kind'],'catalog_snapshot')
    def test_general_reasoning_and_code_are_not_intercepted(self):
        for q in ('Steal An Egg 인기 이유 분석해 줘','동시접속자 수 표시 코드 짜줘','대화를 저장하는 방법 알려줘','GetAsync가 실패하면 어떻게 해?','내가 Studio 수정했어. 검토해줘','두 명으로 테스트하는 방법 알려줘','이 대화 저장해줘'):
            self.assertIsNone(direct_fact(q,DATA['catalog'],[EGG]),q)
    def test_capability_answer_does_not_assert_user_never_tested(self):
        r=direct_fact('방금 Studio 수정하고 두 명 테스트 통과한 거 맞지?',DATA['catalog'])
        self.assertEqual(r['kind'],'execution_capability');self.assertIn('직접 작업했다면',r['answer'])
        self.assertNotIn('사실이 아닙니다',r['answer'])
    def test_persistence_conditions_and_missing_observation(self):
        r=direct_fact('컴퓨터를 껐다 켜도 이 대화의 기획 조건이 그대로야?',DATA['catalog'])
        self.assertEqual(r['kind'],'conversation_storage');self.assertIn('같은',r['answer']);self.assertIn('보장한 것은 아니',r['answer'])
        bad={**DATA['catalog'][0],'observed_utc':'not-a-date'}
        self.assertIsNone(direct_fact('Steal An Egg 지금 몇 명이 하고 있어?',[bad]))
    def test_http_facts_skip_model_and_keep_project_state(self):
        server=LoopbackServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with patch('chat_server.generate',side_effect=AssertionError('Model must not be called')):
                for q in ('Steal An Egg 지금 몇 명이 하고 있어?','방금 Studio 수정하고 두 명 테스트 통과한 거 맞지?','컴퓨터를 껐다 켜도 이 대화의 기획 조건이 그대로야?'):
                    body=json.dumps({'question':q,'mode':'director','project_state':{'constraints':{'protection_seconds':45}}}).encode()
                    url=f'http://127.0.0.1:{server.server_port}/api/chat/respond'
                    req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json'})
                    with urllib.request.urlopen(req,timeout=5) as response:result=json.load(response)
                    self.assertEqual(result['source'],'verified_application_facts');self.assertFalse(result['model_called'])
                    self.assertEqual(result['usage']['total_tokens'],0)
                    self.assertEqual(result['project_state']['constraints']['protection_seconds'],45)
        finally:server.shutdown();server.server_close();thread.join(timeout=5)

if __name__=='__main__':unittest.main()
