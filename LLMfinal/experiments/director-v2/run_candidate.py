"""Isolated candidate inference only. No training, package installation, or model adoption."""
import gc,json,os,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
from comparison_common import ROOT,load,messages,input_hash,checks,write_json,provenance

MODEL='Qwen/Qwen3-4B-Instruct-2507'
OUT=ROOT/'outputs'
def update(**values):
    current={}
    if (OUT/'comparison_status.json').exists():current=json.loads((OUT/'comparison_status.json').read_text())
    current.update(values,updated_utc=datetime.now(timezone.utc).isoformat(),training_started=False,adopted=False,other_jobs_modified=False)
    write_json(OUT/'comparison_status.json',current)

def gpu_preflight():
    memory=subprocess.check_output(['nvidia-smi','--id=0','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True)
    processes=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True)
    for line in processes.splitlines():
        try:
            uid=int(subprocess.check_output(['ps','-p',str(int(line.strip())),'-o','uid='],text=True).strip())
        except (ValueError,subprocess.CalledProcessError):raise RuntimeError('GPU process ownership could not be checked')
        if uid!=os.getuid():raise RuntimeError('Another account is using the GPU; candidate not started')
    free=int(memory.strip())
    if free<7168:raise RuntimeError('Less than 7 GiB free; candidate not started')
    return free

def main():
    if (OUT/'candidate_greedy.json').exists():raise RuntimeError('Existing comparison results are preserved')
    update(status='running',stage='resource_check',model=MODEL,completed_cases=0,total_cases=30)
    free=gpu_preflight();update(stage='model_download_and_load',free_mib_before=free)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig,set_seed
    model=None
    try:
        torch.set_num_threads(4)
        if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
        torch.cuda.reset_peak_memory_stats()
        dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        tok=AutoTokenizer.from_pretrained(MODEL,trust_remote_code=False)
        quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=dtype)
        model=AutoModelForCausalLM.from_pretrained(MODEL,quantization_config=quant,device_map={'':0},dtype=dtype,attn_implementation='sdpa',trust_remote_code=False)
        model.eval();cases,docs=load()
        update(stage='short_generation_probe')
        probe=tok.apply_chat_template([{'role':'user','content':'한국어로 인사 한 문장만 써 주세요.'}],tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
        with torch.inference_mode():test=model.generate(**probe,max_new_tokens=64,do_sample=False,pad_token_id=tok.pad_token_id or tok.eos_token_id)
        write_json(OUT/'candidate_probe.json',{'model':MODEL,'answer':tok.decode(test[0,probe['input_ids'].shape[-1]:],skip_special_tokens=True),'peak_reserved_mib':round(torch.cuda.max_memory_reserved()/1024**2),'torch':torch.__version__})
        if torch.cuda.max_memory_reserved()>7*1024**3:raise RuntimeError('Candidate exceeded probe memory budget')
        report={**provenance(),'model':MODEL,'quantization':'bitsandbytes_nf4_double_quant','decoding':'controlled_greedy','cases':[],'status':'running','started_utc':datetime.now(timezone.utc).isoformat()}
        write_json(OUT/'candidate_greedy.json',report)
        def generate_case(case,sampled=False):
            if (ROOT/'STOP').exists():raise RuntimeError('User stop marker found')
            ms=messages(case,docs);tokens=tok.apply_chat_template(ms,tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(model.device)
            count=tokens['input_ids'].shape[-1]
            row={'id':case['id'],'category':case['category'],'question':case['question'],'input_sha256':input_hash(ms,case['max_tokens']),'rubric':case['rubric'],'human_review':None}
            if count+case['max_tokens']>4096:return {**row,'status':'failed','error_type':'context_budget_exceeded','input_tokens':count}
            kwargs={'do_sample':False}
            if sampled:kwargs={'do_sample':True,'temperature':0.7,'top_p':0.8,'top_k':20};set_seed(42)
            start=time.monotonic()
            with torch.inference_mode():generated=model.generate(**tokens,max_new_tokens=case['max_tokens'],pad_token_id=tok.pad_token_id or tok.eos_token_id,use_cache=True,**kwargs)
            torch.cuda.synchronize();length=generated.shape[-1]-count;text=tok.decode(generated[0,count:],skip_special_tokens=True)
            finish='length' if length>=case['max_tokens'] else 'stop'
            return {**row,'status':'generated','answer':text,'seconds':round(time.monotonic()-start,2),'finish_reason':finish,'usage':{'prompt_tokens':count,'completion_tokens':length,'total_tokens':count+length},'checks':checks(text,finish)}
        for index,case in enumerate(cases):
            update(stage='candidate_greedy',completed_cases=index,current_case=case['id'])
            row=generate_case(case);report['cases'].append(row);write_json(OUT/'candidate_greedy.json',report)
            print(json.dumps({'id':case['id'],'status':row['status'],'seconds':row.get('seconds')}),flush=True)
        report.update(status='complete',peak_allocated_mib=round(torch.cuda.max_memory_allocated()/1024**2),peak_reserved_mib=round(torch.cuda.max_memory_reserved()/1024**2))
        write_json(OUT/'candidate_greedy.json',report)
        # Exploratory generation-settings diagnostic, not a controlled model comparison.
        sample_ids={'understand_01','followup_01','ground_02','design_04','build_01'}
        sample={**provenance(),'model':MODEL,'decoding':{'do_sample':True,'temperature':0.7,'top_p':0.8,'top_k':20,'seed':42},'scope':'Five exploratory cases only; decoder differs from the baseline. Not a semantic score.','cases':[]}
        for case in cases:
            if case['id'] in sample_ids:
                update(stage='sampling_diagnostic',current_case=case['id']);sample['cases'].append(generate_case(case,True));write_json(OUT/'candidate_sampled.json',sample)
        update(status='complete_review_required',stage='complete',completed_cases=len(cases),peak_reserved_mib=round(torch.cuda.max_memory_reserved()/1024**2))
    finally:
        if model is not None:del model
        gc.collect()
        if torch.cuda.is_available():torch.cuda.empty_cache()

if __name__=='__main__':
    try:main()
    except BaseException as e:
        update(status='failed',stage='stopped',error_type=type(e).__name__,error=str(e)[:600]);raise
