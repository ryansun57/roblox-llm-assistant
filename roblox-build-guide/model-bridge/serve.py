"""Serve the portable app and proxy ONLY the loopback model server. No paid APIs."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import webbrowser
import argparse

ROOT = Path(__file__).resolve().parent
MODEL_URL = 'http://127.0.0.1:8080'

def validate_request(data):
    if not isinstance(data, dict):
        raise ValueError('JSON 객체가 필요합니다.')
    model = data.get('model', 'base')
    if model not in ('base', 'finetuned'):
        raise ValueError('지원하지 않는 로컬 모델 모드입니다.')
    messages = data.get('messages')
    if not isinstance(messages, list) or not 1 <= len(messages) <= 8:
        raise ValueError('메시지 개수를 확인하세요.')
    total = 0
    for message in messages:
        if not isinstance(message, dict) or message.get('role') not in ('system', 'user', 'assistant') or not isinstance(message.get('content'), str):
            raise ValueError('메시지 형식이 올바르지 않습니다.')
        total += len(message['content'])
    if total > 20000:
        raise ValueError('참고 자료를 줄여 주세요. 입력은 20,000자 이하입니다.')
    max_tokens = data.get('max_tokens', 768)
    if type(max_tokens) is not int or not 1 <= max_tokens <= 1536:
        raise ValueError('출력 한도는 1~1536 토큰입니다.')
    return {'model': model, 'messages': messages, 'max_tokens': max_tokens,
            'temperature': 0, 'stream': False}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def json_response(self, status, data):
        payload = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(payload)

    def valid_origin(self):
        port = self.server.server_port
        if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            return False
        origin = self.headers.get('Origin')
        return origin is None or origin in (f'http://127.0.0.1:{port}', f'http://localhost:{port}')

    def do_GET(self):
        if not self.valid_origin():
            self.json_response(403, {'error': '이 로컬 화면에서만 요청할 수 있습니다.'})
            return
        path = urlsplit(self.path).path
        if path == '/api/model/status':
            try:
                with urllib.request.urlopen(MODEL_URL + '/health', timeout=2) as response:
                    health = json.load(response)
                self.json_response(200, {'connected': health.get('status') == 'ok', 'source': 'loopback_model_server'})
            except (OSError, ValueError):
                self.json_response(200, {'connected': False})
            return
        if path not in ('/', '/index.html', '/favicon.ico'):
            self.send_error(404)
            return
        super().do_GET()

    def do_POST(self):
        if not self.valid_origin():
            self.json_response(403, {'error': '허용되지 않은 요청 출처입니다.'})
            return
        if self.path != '/api/model/generate':
            self.json_response(404, {'error': '없는 경로입니다.'})
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 60000:
                raise ValueError('요청 크기를 확인하세요.')
            if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                raise ValueError('JSON 요청이 필요합니다.')
            payload = validate_request(json.loads(self.rfile.read(size)))
        except (ValueError, TypeError) as exc:
            self.json_response(400, {'error': str(exc)})
            return
        request = urllib.request.Request(MODEL_URL + '/v1/chat/completions',
            data=json.dumps(payload, ensure_ascii=False).encode(), headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=170) as response:
                result = json.load(response)
            self.json_response(200, result)
        except urllib.error.HTTPError as exc:
            try:
                error = json.loads(exc.read()).get('error', '모델 서버 오류')
            except ValueError:
                error = '모델 서버 오류'
            self.json_response(502, {'error': str(error)})
        except (OSError, ValueError):
            self.json_response(503, {'error': '모델 서버에 연결하지 못했습니다. SSH 터널과 서버 상태를 확인하세요.'})

    def do_HEAD(self):
        if not self.valid_origin() or urlsplit(self.path).path not in ('/', '/index.html', '/favicon.ico'):
            self.send_error(404)
            return
        super().do_HEAD()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    url = f'http://127.0.0.1:{server.server_port}'
    print('BUILD MATE:', url, flush=True)
    print('Model proxy: loopback 127.0.0.1:8080 only. Ctrl+C to stop.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
