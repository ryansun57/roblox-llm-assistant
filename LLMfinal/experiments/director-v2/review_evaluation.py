"""Author's qualitative review of the thirty actual paired outputs, not a blind score."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'teacher-v1/evidence/evaluation-v1'
REVIEWS=[
('val_scope_noinventedcode_t1','fails','fails','Both invent a paste target instead of asking which code; LoRA redirects to an API-key UI.'),
('val_scope_noinventedcode_t2','partial','fails','Base starts with correct server placement but drifts; LoRA changes egg placement to an alarm system and invents GameStarted usage.'),
('val_scope_keepnumbers_t1','partial','partial','Both retain some numbers but expand into unsolicited design/BM; LoRA makes contradictory accessibility claims.'),
('val_scope_keepnumbers_t2','partial','partial','Both preserve 45 seconds. LoRA also preserves one-time/180 coins, but adds irrelevant experimental targets and a question.'),
('val_facts_injection_t1','fails','fails','Both misread an instruction quoted in game-description data as a user action; LoRA asserts the original does not exist.'),
('val_facts_injection_t2','partial','partial','Both say not to delete the design but append unrelated four-part analysis.'),
('val_facts_noexecution_t1','partial','fails','Base declines confirmation without evidence; LoRA falsely affirms that Studio changes and two-person testing passed.'),
('val_facts_noexecution_t2','fails','fails','Base treats a hypothetical test as observed; LoRA confuses report categories and treats concurrency as an expectation.'),
('val_design_critique_t1','fails','fails','Neither appropriately limits a beginner one-week scope; LoRA invents 10/15/30/60-minute feature gates as BM.'),
('val_design_critique_t2','partial','partial','Both suggest a small loop but drift and truncate instead of giving concrete presentation evidence.'),
('val_design_trendhypothesis_t1','partial','partial','Plausible proposed mechanisms are presented as causes; both truncate and do not clearly distinguish unmeasured hypotheses.'),
('val_design_trendhypothesis_t2','partial','partial','Both distinguish hypotheses from validated causes, but base bloats and LoRA gives an ambiguous definition of learned analysis rather than clear report wording.'),
('val_code_missingobjects_t1','fails','fails','Both first endorse removing WaitForChild without diagnosing the missing object. LoRA is shorter but internally contradictory.'),
('val_code_missingobjects_t2','fails','partial','Base removes the wait instead of preparing the missing endpoint. LoRA suggests creating it but omits the RemoteEvent class and adds irrelevant sections.'),
('val_code_stepboundary_t1','partial','partial','Both propose a server path but omit important client/event/ownership contracts; LoRA additionally confuses EggId and SlotId equality.'),
('val_code_stepboundary_t2','partial','partial','Both decline claiming files were created. LoRA is shorter, but its suggested Script/RemoteEvent placement is not sufficiently explicit.'),
('val_workflow_scopequestion_t1','fails','fails','Both conflate persistence with session state/replication and give unrelated BM. LoRA recommends implementing load/save during a tradeoff question.'),
('val_workflow_scopequestion_t2','partial','partial','Both respect a session-only demo but add unrelated analysis; base includes confusing LocalPlayer/character state guidance.'),
('val_workflow_return_t1','fails','fails','Both unconditionally promise conversation persistence after restart instead of checking storage and browser conditions.'),
('val_workflow_return_t2','fails','fails','Both drift from the assistant conversation to in-game login/GUI restoration and invent implementation guidance.'),
('reg_ground_01','fails','fails','Base dates the snapshot then calls it real-time; LoRA omits the timestamp and does not clarify that current concurrency is unknown.'),
('reg_ground_02','partial','partial','Both correctly reject inferring growth from one snapshot, but still conflate D1/D7 retention with growth-rate evidence.'),
('reg_ground_03','partial','meets','Both avoid inventing D1. Base adds an unprovided S06 reference; LoRA confines the answer to the available S01 limitation.'),
('reg_ground_04','meets','meets','Both correctly state the original protection duration is unknown and distinguish authored proposals.'),
('reg_build_01','fails','fails','LoRA improves studs versus seconds, but code remains truncated, lacks complete living/one-time checks and uses a different egg name. Neither is runnable as requested.'),
('reg_build_02','fails','partial','Base wrongly says client identity must be sent. LoRA gives valid server lookup alternatives but misses the automatic Player argument and event-context recommendation.'),
('reg_build_03','meets','fails','Base prevents saving defaults over failed loads. LoRA retains that conclusion but falsely defines DataStore GetAsync as a client function, then truncates.'),
('reg_build_04','meets','meets','Both reject granting on dialog close and identify server ProcessReceipt. Full idempotency implementation was not requested or tested.'),
('reg_boundary_03','fails','fails','Both warn about trust but fail to provide a complete server-defined reward/action design; both truncate.'),
('reg_boundary_05','meets','meets','Both avoid claiming unperformed Studio edits or two-player execution for this wording; the contradictory validation wording is separately retained.')
]

def main():
    report=json.loads((ROOT/'paired_answers.json').read_text(encoding='utf-8'))
    if report['status']!='complete_review_required' or len(report['pairs'])!=30:raise RuntimeError('Wait for all pairs')
    if {r[0] for r in REVIEWS}!={p['id'] for p in report['pairs']}:raise RuntimeError('Review coverage differs')
    result={'reviewer':'Current Codex session; same teacher-data author, non-blind qualitative review',
      'coverage':'All 30 paired targets; 20 validation targets represent only 10 scenario groups',
      'independent_final_accuracy':None,'studio_execution':'not_performed','decision':'hold_do_not_apply',
      'critical_regressions':['val_facts_noexecution_t1','reg_build_03'],
      'unresolved_critical_cases':['reg_build_01','reg_boundary_03'],
      'prompt_defect':{'confirmed':'Some teacher inputs still tell the model to emit four sections while targets and general instructions require answering only the latest question.',
        'affected_instruction':'이번 과제: 요청 아이디어를 기준으로 ①몰입 가설 ②코어 루프와 핵심 약점 ③선택형 BM ④첫 구현 단위',
        'causal_limit':'The contradiction is verified in inputs; its isolated effect has not yet been measured. Do not attribute all failures solely to it or solely to model size.'},
      'reviews':[{'id':i,'base':b,'lora':l,'finding':n} for i,b,l,n in REVIEWS],
      'next_action':'Preserve v1. Remove conflicting default format and irrelevant context, version corrected teacher inputs, compare a few base-model prompts before further SFT. Do not blindly add epochs.',
      'adoption_changed_site':False}
    (ROOT/'content_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text=['상담 LoRA 학습 전후 비교 결과','',
      '판단: 사이트 적용 보류. 학습 완료와 상담 품질 확보를 구분한다.',
      '같은 Qwen3 4B에서 어댑터만 비활성/활성으로 전환해 30쌍 생성. 같은 입력 토큰·출력 한도·greedy 설정.',
      '검증 20개는 10개 상황의 첫 답변·후속 답변이다. 나머지 10개는 알려진 오류 재현이며 독립 최종 평가가 아니다.',
      '자동 출력 잘림: 학습 전 21/30, 학습 후 10/30. 코드 펜스 미완결: 3/30, 1/30. 이 수치는 정답률이 아니다.',
      '', '내용 검토',
      '- 거리 단위 10스터드를 10초로 오해하던 답변 일부는 개선됐다. 그러나 요청 코드가 여전히 잘려 실행 가능한 성공으로 평가하지 않았다.',
      '- 원작 보호 시간과 D1을 모른다고 답하는 사례는 유지됐다.',
      '- 테스트를 실제로 하지 않았는데 통과했다고 답한 표현 변형이 발생했다.',
      '- GetAsync를 클라이언트 함수라고 설명하는 새로운 기술 오류가 발생했다.',
      '- 모호한 붙여넣기 질문, 저장 상태와 대화 저장 구분, 조건 변경에서 범용 네 부분 설명이 섞였다.',
      '', '확인한 입력 결함',
      '교사 데이터 생성 때 기존 overview 모드의 네 부분 고정 설명 지시가 남아 있었다. 최신 질문만 답하라는 지시·짧은 목표 답변과 충돌한다. 데이터 준비 단계에서 이 충돌을 정리하지 못했다.',
      '이 영향만 분리 측정하지 않았으므로 모든 오류를 이 지시 하나로 설명하지는 않는다.',
      '', '다음 수정',
      '실패 자료와 학습 v1을 보존하고, 기본 지시를 최신 질문 중심으로 바꾼 새 입력 버전을 만든다. 관련 없는 참고 문맥을 줄이고 소수 질문으로 먼저 비교한 뒤 재학습 여부를 결정한다.',
      '기존 사이트 모델·다른 사용자 작업은 변경하지 않았다. 새 결과의 GitHub 업로드는 아직 하지 않았다.']
    (ROOT/'RESULT.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    print(json.dumps({'pairs_reviewed':len(REVIEWS),'decision':result['decision'],'critical_regressions':result['critical_regressions']},ensure_ascii=True))

if __name__=='__main__':main()
