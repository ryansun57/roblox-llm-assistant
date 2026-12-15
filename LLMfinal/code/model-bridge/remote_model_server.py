"""Optional Ubuntu GPU inference server. Bind loopback; connect through an SSH tunnel."""
import argparse
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import time

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project', type=Path, default=Path.home()/'roblox-pd/pilot-experiment-v1')
    p.add_argument('--port', type=int, default=8080)
    args = p.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from serve import validate_request
    adapter = args.project/'outputs/lora_adapter'
    manifest = json.loads((adapter/'training_manifest.json').read_text())
    if manifest.get('status') != 'complete':
        raise RuntimeError('Training manifest incomplete')
    from unsloth import FastLanguageModel
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    free, _ = torch.cuda.mem_get_info()
    if free < 6*1024**3:
        raise RuntimeError('Less than 6 GiB VRAM free; stop')
    model, tokenizer = FastLanguageModel.from_pretrained(model_name=str(adapter.resolve()),
        max_seq_length=4096, dtype=None, load_in_4bit=True,
        device_map={'': torch.cuda.current_device()})
    if not hasattr(model, 'disable_adapter'):
        raise RuntimeError('Expected a PEFT adapter model')
    FastLanguageModel.for_inference(model)
    model.eval()
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, value):
            data = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == '/health':
                self.reply(200, {'status':'ok','app':'buildmate-v01','base_model':manifest['base_model'],
                    'modes':['base','finetuned'],'adapter_quality':'hold'})
            else:
                self.reply(404, {'error':'Unknown endpoint'})

        def do_POST(self):
            if self.path != '/v1/chat/completions':
                self.reply(404, {'error':'Unknown endpoint'})
                return
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0 < size <= 60000:
                    raise ValueError('Request too large or empty')
                payload = validate_request(json.loads(self.rfile.read(size)))
            except (ValueError, TypeError) as exc:
                self.reply(400, {'error':str(exc)})
                return
            if not lock.acquire(blocking=False):
                self.reply(429, {'error':'Model is busy. Retry after the current answer.'})
                return
            try:
                start = time.monotonic()
                inputs = tokenizer.apply_chat_template(payload['messages'], tokenize=True,
                    add_generation_prompt=True, return_tensors='pt', return_dict=True).to(model.device)
                count = inputs['input_ids'].shape[-1]
                if count + payload['max_tokens'] > 4096:
                    raise ValueError('Prompt plus output exceeds 4096 tokens; shorten the question or references.')
                with model.disable_adapter() if payload['model']=='base' else nullcontext():
                    with torch.inference_mode():
                        output = model.generate(**inputs, max_new_tokens=payload['max_tokens'],
                            do_sample=False, use_cache=True, pad_token_id=tokenizer.pad_token_id,
                            eos_token_id=tokenizer.eos_token_id)
                tokens = output[0,count:]
                answer = tokenizer.decode(tokens, skip_special_tokens=True)
                self.reply(200, {'model':payload['model'], 'choices':[{'message':{'role':'assistant','content':answer},
                    'finish_reason':'length' if len(tokens)>=payload['max_tokens'] else 'stop'}],
                    'usage':{'prompt_tokens':count,'completion_tokens':len(tokens),'total_tokens':count+len(tokens)},
                    'seconds':round(time.monotonic()-start,2),'billing':'local_inference_no_external_api'})
            except Exception as exc:
                self.reply(500, {'error':str(exc)})
            finally:
                lock.release()

    print(f'READY http://127.0.0.1:{args.port} base/finetuned; no external API', flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()

if __name__ == '__main__':
    main()
