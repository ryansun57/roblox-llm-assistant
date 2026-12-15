"""Raw side-by-side report. Automated flags never become semantic accuracy."""
import html,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'teacher-v1/evidence/evaluation-v1'
def main():
    report=json.loads((ROOT/'paired_answers.json').read_text(encoding='utf-8'))
    pairs=report['pairs']
    def stats(scope,mode):
        rows=[p[mode] for p in pairs if scope is None or p['id'].startswith(scope)]
        return {'answers':len(rows),'repetition_flags':sum(r['checks']['repetition_detected'] for r in rows),
                'truncated':sum(r['checks']['truncated'] for r in rows),'unclosed_code_fences':sum(r['checks']['unclosed_code_fence'] for r in rows),
                'median_seconds':round(statistics.median(r['seconds'] for r in rows),2) if rows else None,
                'semantic_accuracy':None}
    summary={'status':report['status'],'pairs':len(pairs),'scope':report['scope'],
        'adapter_switch_max_logit_delta':report['adapter_switch_max_logit_delta'],
        'all':{m:stats(None,m) for m in ('base','lora')},
        'validation':{m:stats('val_',m) for m in ('base','lora')},
        'known_regressions':{m:stats('reg_',m) for m in ('base','lora')},
        'adoption':'pending_content_review_not_applied','studio_execution':'not_performed'}
    (ROOT/'automatic_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    esc=lambda value:html.escape(str(value))
    blocks=[]
    for p in pairs:
        reference=p.get('reference_answer_for_review_only') or '\n'.join(p.get('rubric_for_review_only',[]))
        blocks.append('<section><h2>'+esc(p['id'])+'</h2><p>'+esc(p['question'])+'</p><p class="note">'+('검증 데이터: 같은 상황의 첫 답변·후속 답변은 한 묶음' if p['id'].startswith('val_') else '알려진 오류 재현 질문: 새로운 최종 평가가 아님')+'</p><div class="pair">'+''.join('<article><h3>'+label+'</h3><pre>'+esc(p[mode]['answer'])+'</pre><small>출력 '+str(p[mode]['completion_tokens'])+'토큰 · '+esc(p[mode]['finish_reason'])+'</small></article>' for mode,label in [('base','학습 전 · 어댑터 비활성'),('lora','학습 후 · 어댑터 활성')])+'</div><details><summary>검토 기준·참고 답변 (모델 입력에 포함하지 않음)</summary><pre>'+esc(reference)+'</pre></details></section>')
    page='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>BUILD MATE 상담 LoRA 답변 비교</title><style>body{font:16px/1.65 system-ui;background:#f4f7f8;color:#17333c;max-width:1400px;margin:30px auto;padding:20px}section{background:white;border:1px solid #d7e3e5;border-radius:12px;padding:24px;margin:20px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:24px}article{min-width:0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 system-ui;background:#f6f8f9;padding:18px}.note,small{color:#49636e}@media(max-width:800px){.pair{grid-template-columns:1fr}}</style><h1>같은 Qwen3 4B의 LoRA 학습 전·후 답변</h1><p>같은 입력 토큰·근거·출력 한도·greedy 설정에서 어댑터만 끄고 켠 원문입니다. 검증 20개(10개 상황)와 알려진 오류 재현 10개를 포함합니다. 독립적인 최종 성능 평가나 Studio 실행 결과가 아닙니다. 자동 경고는 정답률이 아닙니다.</p>'+''.join(blocks)+'</html>'
    (ROOT/'comparison.html').write_text(page,encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=True))
if __name__=='__main__':main()
