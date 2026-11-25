"""Loopback status only; no filesystem browsing or job-control endpoint."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from train_round import ROOT

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path!='/status':self.send_error(404);return
        p=ROOT/'pipeline_status.json'
        data=p.read_bytes() if p.exists() else b'{"status":"starting"}'
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)

def serve():ThreadingHTTPServer(('127.0.0.1',8892),Handler).serve_forever()
