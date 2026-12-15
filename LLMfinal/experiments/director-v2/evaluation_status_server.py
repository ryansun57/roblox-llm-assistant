"""Read-only loopback endpoint for this one bounded evaluation."""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'outputs'
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data={'app':'buildmate-director-v2-evaluation'}
        if self.path=='/status':
            p=ROOT/'evaluation_status.json';data.update(json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'status':'not_started'})
        elif self.path=='/results':
            p=ROOT/'paired_answers.json';data['report']=json.loads(p.read_text(encoding='utf-8')) if p.exists() else None
            log=ROOT/'evaluation.log';data['log_tail']=log.read_bytes()[-12000:].decode('utf-8',errors='replace') if log.exists() else ''
        else:self.send_error(404);return
        body=json.dumps(data,ensure_ascii=False).encode();self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
    def log_message(self,*args):pass
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8896),Handler).serve_forever()
