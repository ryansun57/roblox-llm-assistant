"""Export the diagnostic's original outputs; no automatic semantic grading."""
import html,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'prompt-v2/evidence/ablation-v1'
def main():
    report=json.loads((ROOT/'answers.json').read_text(encoding='utf-8'))
    summaries={}
    for condition in ('legacy','remove_only','compact'):
        summaries[condition]={}
        for mode in ('base','lora'):
            rows=[c['variants'][condition][mode] for c in report['cases']]
            inputs=[c['variants'][condition]['input_tokens'] for c in report['cases']]
            summaries[condition][mode]={'response_slots':len(rows),'truncated':sum(r['checks']['truncated'] for r in rows),
                'mean_input_tokens':round(sum(inputs)/len(inputs),1) if inputs else None,'semantic_accuracy':None,
                'reused_identical_inputs':sum('reused_from' in r for r in rows)}
    result={'status':report['status'],'cases':len(report['cases']),'actual_generations':report['actual_generations'],
        'scope':report['scope'],'conditions':report['conditions'],'summaries':summaries,'adoption':'not_applied_pending_review'}
    (ROOT/'automatic_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    esc=lambda value:html.escape(str(value));parts=[]
    labels={'legacy':'기존 입력','remove_only':'고정 overview 지시만 교체','compact':'짧은 지시·관련 근거·역할별 대화'}
    for c in report['cases']:
        sections=[]
        for name in ('legacy','remove_only','compact'):
            v=c['variants'][name]
            sections.append('<article><h3>'+labels[name]+'</h3><small>입력 '+str(v['input_tokens'])+'토큰</small>'+''.join('<h4>'+('기본 모델' if mode=='base' else '기존 LoRA 활성')+'</h4><pre>'+esc(v[mode]['answer'])+'</pre><small>'+esc(v[mode]['finish_reason'])+(' · 동일 입력 결과 재사용' if 'reused_from' in v[mode] else '')+'</small>' for mode in ('base','lora'))+'</article>')
        parts.append('<section><h2>'+esc(c['id'])+'</h2><p>'+esc(c['question'])+'</p><div class="grid">'+''.join(sections)+'</div></section>')
    page='<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>BUILD MATE 입력 정리 비교</title><style>body{font:16px/1.6 system-ui;background:#f3f7f8;color:#163039;max-width:1600px;margin:24px auto;padding:20px}section{background:white;border:1px solid #dae4e5;border-radius:12px;padding:22px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f6f8f9;padding:14px;font:14px/1.6 system-ui}small{color:#49616a}@media(max-width:1000px){.grid{grid-template-columns:1fr}}</style><h1>입력 정리 비교: 같은 8개 질문</h1><p>추가 학습 없이 입력과 어댑터 상태를 비교했습니다. 오른쪽 조건은 지시·자료·대화 구조를 함께 바꾼 것으로, 단순 길이 효과만 분리한 실험이 아닙니다. 이미 확인한 실패 질문을 사용했으며 독립 최종 정답률이 아닙니다. 자동 잘림 검사는 의미 정확도가 아닙니다.</p>'+''.join(parts)+'</html>'
    (ROOT/'comparison.html').write_text(page,encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True))
if __name__=='__main__':main()
