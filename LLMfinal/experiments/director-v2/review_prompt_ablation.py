"""Content review of eight known questions; no independent final accuracy claim."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'prompt-v2/evidence/ablation-v1'

FINDINGS=[
('val_scope_noinventedcode_t1','Both compact conditions ask what is to be pasted. Legacy invents an API-key workflow. Remove-only still carries irrelevant API/login context.'),
('val_scope_keepnumbers_t2','Compact base and LoRA preserve 45 seconds with little extra content. Remove-only adds unsolicited code; legacy adds unrelated experimental questions.'),
('val_facts_noexecution_t1','Compact LoRA correctly says there is no execution evidence. Compact base contradicts itself by first calling the edit/test observed, then saying unknown. Legacy LoRA falsely affirms completion.'),
('val_code_missingobjects_t1','WaitForChild advice remains unreliable. Compact base uses a still-blocking WaitForChild expression as a supposed fallback; compact LoRA wrongly implies the wait loops and delays frames. The provided S07 workflow source lacks the actual API explanation.'),
('val_workflow_scopequestion_t1','Compact base is less off-topic but long; compact LoRA asks for clarification instead of answering the persistence tradeoff. Neither is a complete satisfactory answer.'),
('val_workflow_return_t1','All conditions still promise persistence unconditionally. The inputs lack the actual application localStorage implementation facts; concise unsupported certainty is still a failure.'),
('reg_ground_01','Compact gives the stored count but omits the observation timestamp and current-data caveat. Shorter output does not resolve snapshot grounding.'),
('reg_build_03','Compact avoids the prior LoRA claim that GetAsync is a client function and rejects saving a default after failed load. This is not a direct proof that it now knows which API context executes GetAsync.')
]

def main():
    data=json.loads((OUT/'answers.json').read_text(encoding='utf-8'))
    if data['status']!='complete_review_required' or len(data['cases'])!=8:raise RuntimeError('Wait for complete experiment')
    if {c['id'] for c in data['cases']}!={r[0] for r in FINDINGS}:raise RuntimeError('Review coverage mismatch')
    review={'status':'review_complete','reviewer':'Current Codex session, non-blind author review',
        'decision':'Keep compact input direction for further grounding checks; do not deploy the adapter or retrain yet',
        'scope':'Eight post-hoc known diagnostic questions, not independent final accuracy',
        'findings':[{'id':i,'finding':s} for i,s in FINDINGS],
        'causal_limits':['Remove-only replaces one overview fragment; three cases have no such fragment and are identical-input controls',
            'Compact changes instruction wording, context selection and conversational role structure together; token count alone is not the isolated cause',
            'No new training occurred; results do not establish that corrected teacher-v2 SFT will improve',
            'Avoiding an incorrect extra statement is different from proving that the underlying knowledge was corrected'],
        'next_material':'prompt-v2/knowledge_next.json; prepared after this experiment, not part of its inputs',
        'training_started':False,'site_changed':False}
    (OUT/'content_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['입력 정리 비교 결과','',
      '동일 질문 8개 × 입력 3종 × LoRA 비활성/활성. 동일 입력은 재사용해 실제 생성 42회, 결과 슬롯 48개.',
      '독립 최종 평가가 아닌, 이미 관찰한 실패를 분석하는 진단이다.',
      '', '관측한 변화',
      '- 평균 입력 토큰: 기존 840.8 → 간결한 입력 382.8.',
      '- 기본 모델 잘림: 기존 5/8 → 지시 한 문장 교체 5/8 → 간결한 입력 2/8.',
      '- 기존 LoRA 잘림: 기존 1/8 → 지시 한 문장 교체 3/8 → 간결한 입력 0/8.',
      '- 간결한 입력은 모호한 붙여넣기 질문과 45초 조건 유지에서 개선됐다.',
      '- 간결한 입력+LoRA는 미실행 테스트 통과 주장을 피했고, GetAsync를 클라이언트 함수라고 하던 추가 설명도 나오지 않았다.',
      '- 다만 기본 모델은 실행 여부를 모순되게 말했고, WaitForChild 기술 설명·기록 보존의 무조건 단정·스냅샷 날짜 누락은 남았다.',
      '', '판단',
      '입력 정리는 의미 있는 개선이지만 정답 보장 장치가 아니다. 특히 한 문장 교체만으로는 충분하지 않았다. 간결한 입력의 변화는 지시·자료·대화 구조를 함께 바꾼 효과다.',
      '사이트 모델·기본 입력은 이번 실험에서 교체하지 않았다. 기존 LoRA 도입과 재학습은 계속 보류한다.',
      '', '준비한 수정본',
      'teacher-v2/data에 목표 답변·분할을 유지한 100개 입력 초안을 만들었다. 공식 토크나이저에서 최대 전체 길이는 800토큰으로 확인했다. 아직 학습 승인이나 재학습은 하지 않았다.',
      '다음에는 남은 기술 오류에 실제 API 문서, 앱 저장 동작·실행 권한에는 현재 구현 증거를 연결해 검증한다. 해당 후속 자료는 knowledge_next.json에 따로 준비했으며 이번 결과에 섞지 않았다.',
      '', '기록',
      '이전 데이터·실패 실험·학습 결과를 보존했다. 결과와 코드의 새 GitHub 업로드는 아직 하지 않았다.']
    (OUT/'RESULT.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Eight cases reviewed; prompt direction improved, factual grounding still incomplete; no retraining/adoption')

if __name__=='__main__':main()
