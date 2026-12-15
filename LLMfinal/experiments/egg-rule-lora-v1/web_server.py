"""Loopback-only single-game app; raw model JSON is never included in a public answer."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import argparse,json,urllib.request,webbrowser
from interpreter import ROOT,interpret

class Server(ThreadingHTTPServer):allow_reuse_address=False
class Handler(BaseHTTPRequestHandler):
    def valid(self):
        hosts=(f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        return self.headers.get('Host') in hosts and self.headers.get('Origin') in (None,*('http://'+h for h in hosts))
    def reply(self,code,value):
        data=json.dumps(value,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.valid():self.reply(403,{'error':'허용되지 않은 요청 출처입니다.'});return
        if self.path=='/api/rules/status':
            value={'app':'egg-rule-web-v1','connected':False}
            try:
                with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2) as r:health=json.load(r)
                value.update(connected=health.get('app')=='buildmate-v01' and health.get('status')=='ok',rule_adapter_active=health.get('rule_adapter_active') is True)
            except (OSError,ValueError):pass
            try:
                with urllib.request.urlopen('http://127.0.0.1:8892/status',timeout=1) as r:value['training']=json.load(r)
            except (OSError,ValueError):pass
            self.reply(200,value);return
        if self.path in ('/','/index.html'):
            data=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
        self.reply(404,{'error':'없는 경로입니다.'})
    def do_POST(self):
        if not self.valid():self.reply(403,{'error':'허용되지 않은 요청 출처입니다.'});return
        if self.path!='/api/rules/respond':self.reply(404,{'error':'없는 경로입니다.'});return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=12000 or self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('질문 형식을 확인하세요.')
            body=json.loads(self.rfile.read(size));result=interpret(body.get('question'))
        except (ValueError,TypeError,AttributeError):self.reply(400,{'error':'질문은 1~1600자로 적어 주세요.'});return
        # Retain wire metadata only on the server-side result; the UI receives plain public text.
        self.reply(200,{'status':result['status'],'answer':result['answer'],'source':result['source'],'model_mode':result.get('model_mode')})

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8871);p.add_argument('--no-browser',action='store_true');args=p.parse_args();url=f'http://127.0.0.1:{args.port}/#chat'
    try:server=Server(('127.0.0.1',args.port),Handler)
    except OSError:
        with urllib.request.urlopen(f'http://127.0.0.1:{args.port}/api/rules/status',timeout=5) as r:existing=json.load(r)
        if existing.get('app')!='egg-rule-web-v1':raise RuntimeError('App port is in use by another service')
        if not args.no_browser:webbrowser.open(url)
        print('Already running: '+url);return
    print('Steal An Egg rule app: '+url,flush=True)
    if not args.no_browser:webbrowser.open(url)
    server.serve_forever()

if __name__=='__main__':main()
