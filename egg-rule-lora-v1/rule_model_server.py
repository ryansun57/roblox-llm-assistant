"""Serve only an adapter accepted by the recorded classification evaluation gate."""
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,threading
from pathlib import Path
from train_round import ROOT

def main():
    selected=json.loads((ROOT/'outputs/selected.json').read_text(encoding='utf-8'))
    if selected.get('accepted') is not True:raise RuntimeError('Adapter did not pass the adoption gate')
    adapter=Path(selected['adapter']).resolve()
    if not adapter.is_relative_to((ROOT/'outputs').resolve()):raise RuntimeError('Unexpected adapter location')
    from unsloth import FastLanguageModel
    import torch
    model,tok=FastLanguageModel.from_pretrained(model_name=str(adapter),max_seq_length=4096,dtype=None,load_in_4bit=True,device_map={'':0})
    FastLanguageModel.for_inference(model);model.eval();lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,code,value):
            data=json.dumps(value,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.path!='/health':self.reply(404,{'error':'unknown endpoint'});return
            self.reply(200,{'status':'ok','app':'buildmate-v01','base_model':'unsloth/Qwen2.5-Coder-3B-Instruct-bnb-4bit','modes':['base','finetuned'],'rule_adapter_active':True,'rule_db_version':'1.0','adapter_quality':'accepted_on_internal_classification_eval','scope':'Steal An Egg prototype rule classification'})
        def do_POST(self):
            if self.path!='/v1/chat/completions':self.reply(404,{'error':'unknown endpoint'});return
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=60000:raise ValueError('invalid request size')
                p=json.loads(self.rfile.read(size));ms=p['messages'];maximum=p.get('max_tokens',96);mode=p.get('model','base')
                if mode not in ('base','finetuned') or type(maximum) is not int or not 1<=maximum<=1536:raise ValueError('invalid local mode/output limit')
                if not isinstance(ms,list) or not 1<=len(ms)<=8 or any(m.get('role') not in ('system','user','assistant') or not isinstance(m.get('content'),str) for m in ms):raise ValueError('invalid messages')
                if sum(len(m['content']) for m in ms)>20000:raise ValueError('input too long')
            except (ValueError,TypeError,KeyError,AttributeError):self.reply(400,{'error':'invalid request'});return
            if not lock.acquire(blocking=False):self.reply(429,{'error':'model busy'});return
            try:
                inputs=tok.apply_chat_template(ms,tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device);count=inputs['input_ids'].shape[-1]
                if count+maximum>4096:raise ValueError('Prompt plus output exceeds 4096 tokens')
                with model.disable_adapter() if mode=='base' else nullcontext():
                    with torch.inference_mode():output=model.generate(**inputs,max_new_tokens=maximum,do_sample=False,use_cache=True,pad_token_id=tok.pad_token_id,eos_token_id=tok.eos_token_id)
                tokens=output[0,count:];answer=tok.decode(tokens,skip_special_tokens=True)
                self.reply(200,{'model':mode,'choices':[{'message':{'role':'assistant','content':answer},'finish_reason':'length' if len(tokens)>=maximum else 'stop'}],'usage':{'prompt_tokens':count,'completion_tokens':len(tokens),'total_tokens':count+len(tokens)}})
            except Exception as exc:self.reply(500,{'error':str(exc)[:500]})
            finally:lock.release()
    ThreadingHTTPServer(('127.0.0.1',8080),Handler).serve_forever()

if __name__=='__main__':main()
