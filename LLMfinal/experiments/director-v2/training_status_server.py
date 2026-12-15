"""Loopback, read-only status plus finite JSON results and bounded run-log tails."""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'teacher-v1/outputs'
NAMES=['pipeline_status.json',*[f'{r}/{n}' for r in ('smoke-v1','pilot-v1') for n in ('manifest.json','loss_history.json','generation_probe.json')]]
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data={'app':'buildmate-director-v2-training'}
        if self.path=='/status':
            p=ROOT/'pipeline_status.json'
            data.update(json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'status':'not_started'})
        elif self.path=='/results':
            data['results']={n:json.loads((ROOT/n).read_text(encoding='utf-8')) for n in NAMES if (ROOT/n).is_file()}
            data['logs']={n:(ROOT/n).read_bytes()[-16000:].decode('utf-8',errors='replace') for n in ('smoke.log','pilot.log') if (ROOT/n).is_file()}
        else:self.send_error(404);return
        body=json.dumps(data,ensure_ascii=False).encode();self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
    def log_message(self,*args):pass
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8895),Handler).serve_forever()
