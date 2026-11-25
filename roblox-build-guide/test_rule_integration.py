import json,threading,unittest,urllib.request,urllib.error
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import chat_server

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),chat_server.Handler);cls.url=f'http://127.0.0.1:{cls.server.server_port}'
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close()
    def call(self,body):
        request=urllib.request.Request(self.url+'/api/chat/respond',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            with e:return e.code,json.load(e)
    def test_rules_route_returns_plain_db_answer_and_does_not_call_old_generator(self):
        fixture={'status':'ok','answer':'배치 조건 안내','interpretation':{'intent':'deposit','rule_ids':['R05']},'usage':{'completion_tokens':13},'model_mode':'base'}
        with patch.object(chat_server.EGG,'interpret',return_value=fixture),patch('chat_server.generate',side_effect=AssertionError('wrong routing')):
            code,result=self.call({'mode':'egg_rules','question':'배치 조건은?'})
        self.assertEqual(code,200);self.assertEqual(result['source'],'rule_interpreter_db');self.assertEqual(result['guide_id'],'base')
        self.assertNotIn('rule_ids',result);self.assertEqual(result['answer'],'배치 조건 안내')
    def test_rule_model_failure_is_an_explicit_error(self):
        with patch.object(chat_server.EGG,'interpret',return_value={'status':'needs_retry','answer':'해석 실패'}):
            code,result=self.call({'mode':'egg_rules','question':'질문'})
        self.assertEqual(code,503);self.assertNotIn('answer',result)
    def test_bad_question_and_unknown_mode_never_reach_model(self):
        with patch.object(chat_server.EGG,'interpret',side_effect=AssertionError('must not reach model')):
            for body in ({'mode':'egg_rules','question':''},{'mode':'egg_rules','question':'x'*1601},{'mode':'paid_api','question':'x'}):
                self.assertEqual(self.call(body)[0],400)

if __name__=='__main__':unittest.main()
