"""Validate teacher labels and create token-audited classification examples."""
import hashlib,json
from pathlib import Path
from interpreter import ROOT,SYSTEM,messages,validate

def main():
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(str(ROOT/'tokenizer'),local_files_only=True) if (ROOT/'tokenizer').is_dir() else AutoTokenizer.from_pretrained('Qwen/Qwen2.5-Coder-3B-Instruct')
    cases=[json.loads(s) for s in (ROOT/'data/teacher_cases.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
    evaluation=json.loads((ROOT/'data/frozen_eval.json').read_text(encoding='utf-8'))['cases']
    if len({c['question'] for c in cases})!=len(cases):raise ValueError('Duplicate teacher questions')
    if {c['question'] for c in cases}&{c['question'] for c in evaluation}:raise ValueError('Evaluation questions must never enter training')
    records=[]
    for case in cases:
        expected=validate(json.dumps(case['expected']))
        target=json.dumps(expected,ensure_ascii=False,separators=(',',':'))
        ms=messages(case['question'])+[{'role':'assistant','content':target}]
        total=len(tokenizer.apply_chat_template(ms,tokenize=True,add_generation_prompt=False))
        answer=len(tokenizer.encode(target,add_special_tokens=False))
        if total>2048 or answer>96:raise ValueError('Classification example exceeds token budget')
        records.append({**case,'messages':ms,'prompt_sha256':hashlib.sha256(case['question'].encode()).hexdigest(),'total_tokens':total,'answer_tokens':answer})
    # One distinct wording per intent for validation; frozen evaluation remains separate.
    seen=set();train=[];val=[]
    for row in reversed(records):
        if row['expected']['intent'] not in seen:val.append(row);seen.add(row['expected']['intent'])
        else:train.append(row)
    for name,rows in [('train',train),('val',val)]:
        (ROOT/'data'/f'{name}.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
    for case in evaluation:validate(json.dumps(case['expected']))
    audit={'teacher':'gpt-6.1-terra','teacher_count':len(cases),'adversarial_or_ambiguous':sum(c['case_kind']!='normal' for c in cases),'splits':{'train':len(train),'val':len(val),'frozen_eval':len(evaluation)},'max_total_tokens':max(r['total_tokens'] for r in records),'answer_tokens_range':[min(r['answer_tokens'] for r in records),max(r['answer_tokens'] for r in records)],'review':'schema/token review only; live model accuracy not measured','no_truncation':True}
    (ROOT/'data/token_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(audit,ensure_ascii=True))

if __name__=='__main__':main()
