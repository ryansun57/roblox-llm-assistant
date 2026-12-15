"""Loopback-only idea analysis app; reuses the user's local Ubuntu model tunnel."""
import argparse
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
from urllib.parse import urlsplit
import urllib.request
import urllib.error
import webbrowser
from idea_analysis import prepare, result_metadata

ROOT = Path(__file__).resolve().parent
MODEL_URL = 'http://127.0.0.1:8080'
BUSY = threading.Lock()

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def reply(self,code,data):
        payload=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)));self.send_header('Cache-Control','no-store');self.end_headers()
        try:self.wfile.write(payload)
        except (BrokenPipeError,ConnectionResetError):pass
    def valid_origin(self):
        allowed=(f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        return self.headers.get('Host') in allowed and self.headers.get('Origin') in (None,*('http://'+x for x in allowed))
    def do_GET(self):
        if not self.valid_origin():self.reply(403,{'error':'이 로컬 화면에서만 사용할 수 있습니다.'});return
        path=urlsplit(self.path).path
        if path=='/api/idea/status':
            try:
                with urllib.request.urlopen(MODEL_URL+'/health',timeout=3) as r: health=json.load(r)
                self.reply(200,{'connected':health.get('status')=='ok' and health.get('app')=='buildmate-v01','model':health.get('base_model'),'mode':'base','billing':'local_inference_no_external_api'})
            except (OSError,ValueError):self.reply(200,{'connected':False})
        elif path in ('/','/index.html','/favicon.ico'):super().do_GET()
        else:self.reply(404,{'error':'없는 경로입니다.'})
    def do_HEAD(self):
        if not self.valid_origin() or urlsplit(self.path).path not in ('/','/index.html','/favicon.ico'):
            self.send_error(404);return
        super().do_HEAD()
    def do_POST(self):
        if not self.valid_origin():self.reply(403,{'error':'허용되지 않은 요청 출처입니다.'});return
        if self.path not in ('/api/idea/prepare','/api/idea/analyze'):self.reply(404,{'error':'없는 경로입니다.'});return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=20000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('JSON 요청 크기·형식을 확인하세요.')
            prepared=prepare(json.loads(self.rfile.read(size)))
        except (ValueError,TypeError) as e:self.reply(400,{'error':str(e)});return
        if self.path.endswith('/prepare'):self.reply(200,prepared);return
        if not BUSY.acquire(blocking=False):self.reply(429,{'error':'앞선 분석이 진행 중입니다. 끝난 뒤 다시 요청하세요.'});return
        start=time.monotonic()
        try:
            payload={'model':'base','messages':prepared['messages'],'max_tokens':1536,'temperature':0,'stream':False}
            req=urllib.request.Request(MODEL_URL+'/v1/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=180) as r:result=json.load(r)
            choice=result['choices'][0];answer=choice['message']['content'];finish=choice.get('finish_reason')
            if not isinstance(answer,str) or not answer.strip():raise ValueError('빈 응답')
            self.reply(200,{'answer':answer,'context':prepared['context'],'input':prepared['input'],'mode':'base',
                'source':'local_llm_generation','usage':result.get('usage'),'seconds':round(time.monotonic()-start,1),'finish_reason':finish,
                'checks':result_metadata(answer,finish),'generated_utc':datetime.now(timezone.utc).isoformat(),
                'billing':'local_inference_no_external_api'})
        except urllib.error.HTTPError as e:
            with e:
                try:detail=json.loads(e.read()).get('error','모델 요청 실패')
                except ValueError:detail='모델 요청 실패'
            self.reply(502,{'error':str(detail)[:500]})
        except (OSError,ValueError,KeyError,IndexError,TypeError):
            self.reply(503,{'error':'정상 분석을 받지 못했습니다. CONNECT_MODEL.cmd 연결과 Ubuntu 서버 상태를 확인하세요. 생성 결과로 대체 표시하지 않았습니다.'})
        finally:BUSY.release()

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8867);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    print(f'BUILD MATE IDEA: http://127.0.0.1:{a.port}/#idea',flush=True)
    if not a.no_browser:webbrowser.open(f'http://127.0.0.1:{a.port}/#idea')
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
