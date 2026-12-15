"""Read-only loopback status and finite result files for this experiment only."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/status':
            p=ROOT/'outputs/comparison_status.json'
            value={'app':'buildmate-director-v2-compare','status':'not_started'}
            if p.is_file():value.update(json.loads(p.read_text(encoding='utf-8')))
        elif self.path=='/results':
            value={'app':'buildmate-director-v2-compare','results':{}}
            for name in ('candidate_probe.json','candidate_greedy.json','candidate_sampled.json'):
                p=ROOT/'outputs'/name
                if p.is_file():value['results'][name]=json.loads(p.read_text(encoding='utf-8'))
        else:self.send_error(404);return
        blob=json.dumps(value,ensure_ascii=False).encode();self.send_response(200)
        self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(blob)))
        self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(blob)
    def log_message(self,*args):pass
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8893),Handler).serve_forever()
