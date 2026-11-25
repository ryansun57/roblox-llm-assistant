import json,threading,unittest,urllib.request,urllib.error
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from web_server import Handler

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.url=f'http://127.0.0.1:{cls.server.server_port}'
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close()
    def call(self,path,body=None,origin=None):
        headers={'Content-Type':'application/json'}
        if origin:headers['Origin']=origin
        req=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urllib.request.urlopen(req) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            with e:return e.code,json.load(e)
    def test_public_reply_omits_model_interpretation_and_raw_json(self):
        fixture={'status':'ok','answer':'알 배치 조건을 확인하세요.','source':'explicit_test_fixture','interpretation':{'intent':'deposit','rule_ids':['R05']},'raw_output':'private fixture'}
        with patch('web_server.interpret',return_value=fixture):code,result=self.call('/api/rules/respond',{'question':'배치 조건은?'})
        self.assertEqual(code,200);self.assertEqual(result['answer'],fixture['answer'])
        self.assertNotIn('interpretation',result);self.assertNotIn('raw_output',result)
    def test_other_origins_and_filesystem_paths_are_rejected(self):
        self.assertEqual(self.call('/api/rules/respond',{'question':'test'},origin='https://example.com')[0],403)
        self.assertEqual(self.call('/data/rules.json')[0],404)
    def test_invalid_question_is_rejected_before_model_call(self):
        for question in ('','x'*1601,None):self.assertEqual(self.call('/api/rules/respond',{'question':question})[0],400)

if __name__=='__main__':unittest.main()
