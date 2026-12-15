"""Export raw paired answers and measured flags without fabricating semantic scores."""
import hashlib,html,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    baseline=json.loads((ROOT/'evidence/baseline-3b-v1/results.json').read_text(encoding='utf-8'))
    candidate=json.loads((ROOT/'evidence/candidate-4b-v1/candidate_greedy.json').read_text(encoding='utf-8'))
    if baseline['data_sha256']!=candidate['data_sha256'] or baseline['system_sha256']!=candidate['system_sha256']:raise RuntimeError('Mismatched comparison protocol')
    old={c['id']:c for c in baseline['cases']};new={c['id']:c for c in candidate['cases']}
    def summary(report):
        rows=report['cases'];lat=[c['seconds'] for c in rows if c.get('seconds') is not None]
        return {'model':report['model'],'count':len(rows),'generated':sum(c['status']=='generated' for c in rows),
            'repetition_flagged':sum(c.get('checks',{}).get('repetition_detected',False) for c in rows),
            'truncated':sum(c.get('checks',{}).get('truncated',False) for c in rows),
            'unclosed_code':sum(c.get('checks',{}).get('unclosed_code_fence',False) for c in rows),
            'median_seconds':round(statistics.median(lat),2) if lat else None,'semantic_accuracy':None}
    pairs=[]
    for key,a in old.items():
        if key not in new:continue
        b=new[key]
        if a['input_sha256']!=b['input_sha256']:raise RuntimeError('Case inputs differ: '+key)
        pairs.append({'id':key,'question':a['question'],'rubric':a['rubric'],'baseline':a,'candidate':b})
    report={'scope':'Development-only, author-supplied context, same prompt and greedy decoding. Existing deployed base mode versus standalone candidate; not a final blind benchmark.','baseline':summary(baseline),'candidate':summary(candidate),'matched_pairs':len(pairs),'pairs':pairs,'semantic_scores':'Require explicit content review. No automatic adoption or training.'}
    out=ROOT/'evidence/comparison-v1';out.mkdir(parents=True,exist_ok=True)
    (out/'paired_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    esc=lambda s:html.escape(str(s))
    cards=[]
    for p in pairs:
        cards.append('<section><h2>'+esc(p['id'])+'</h2><p>'+esc(p['question'])+'</p><details><summary>검토 기준</summary><ul>'+''.join('<li>'+esc(s)+'</li>' for s in p['rubric'])+'</ul></details><div class="pair">'+''.join('<article><h3>'+label+'</h3><pre>'+esc(p[k].get('answer',p[k].get('error_type','')))+'</pre></article>' for k,label in [('baseline','기존 서버 3B · base 모드'),('candidate','별도 Qwen3 4B · 추가 학습 전')])+'</div></section>')
    page='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>BUILD MATE 개발 모델 비교</title><style>body{font:16px/1.65 system-ui;background:#f5f7f8;color:#17333c;max-width:1400px;margin:30px auto;padding:20px}section{background:white;border:1px solid #d8e1e4;border-radius:12px;padding:22px;margin:20px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}article{min-width:0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 system-ui;background:#f6f8f9;padding:18px}h1,h2,h3{line-height:1.4}@media(max-width:800px){.pair{grid-template-columns:1fr}}</style><h1>같은 질문·근거를 제공한 개발 모델 비교</h1><p>추가 학습 전의 비교 원문입니다. 자료는 작성자가 선택해 제공했으며 실제 검색 성능을 측정한 것이 아닙니다. 자동 경고 수는 정답률이 아닙니다. 코드 실행·정식 모델 교체는 하지 않았습니다.</p>'+''.join(cards)+'</html>'
    (out/'comparison.html').write_text(page,encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='pairs'},ensure_ascii=True))
if __name__=='__main__':main()
