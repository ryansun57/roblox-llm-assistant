"""Summarize measured training artifacts without claiming conversation accuracy."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'teacher-v1/evidence/training-v2'

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def main():
    status=read('status.json')
    if status.get('status')!='trained_pending_evaluation':raise RuntimeError('Training not complete; keep monitoring')
    smoke=read('smoke-v1/manifest.json');pilot=read('pilot-v1/manifest.json')
    history=read('pilot-v1/loss_history.json')
    losses=[r['loss'] for r in history if 'loss' in r]
    evals=[r for r in history if 'eval_loss' in r]
    final=next((r for r in reversed(history) if 'train_loss' in r),{})
    summary={'status':'trained_pending_answer_evaluation','model_requested':'Qwen/Qwen3-4B-Instruct-2507',
        'tokenizer_contract':pilot.get('tokenizer_contract'),'data_sha256':pilot.get('data_sha256'),
        'counts':{'train':80,'validation':20},'epochs':1,'optimizer_step_logs':len(losses),
        'smoke_metrics':status.get('smoke_metrics'),'pilot_peak_reserved_mib':pilot.get('peak_reserved_mib'),
        'pilot_peak_allocated_mib':pilot.get('peak_allocated_mib'),'training_metrics':final,'validation_metrics':evals,
        'answer_accuracy':None,'studio_execution':'not_performed','adapter_applied':False,
        'first_attempt':'Stopped before optimizer updates because Unsloth auto-resolved the base repo and changed tokenizer formatting. Preserved as training-v1.',
        'limitations':['Single small authored dataset','Validation loss is not answer accuracy','Need same-model untrained/adapter answer comparison and held-out review','No claim that all earlier errors are fixed']}
    (OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    text=['Qwen3 상담 LoRA 파일럿 실제 실행 결과','',
        '상태: 1에포크 학습·어댑터 저장 완료, 답변 평가 대기. 사이트 적용 안 함.',
        '데이터: 학습 80개·검증 20개. 50개 상황의 첫 답변·후속 답변 총 100개.',
        '시험 학습: 2스텝 후 손실·기울기·짧은 생성·메모리 검사를 통과.',
        '파일럿 학습 스텝 로그: '+str(len(losses)),
        '파일럿 최대 PyTorch reserved 메모리: '+str(pilot.get('peak_reserved_mib'))+'MiB',
        '파일럿 최대 allocated 메모리: '+str(pilot.get('peak_allocated_mib'))+'MiB',
        'train_loss: '+str(final.get('train_loss')),
        'eval_loss: '+str(evals[-1].get('eval_loss') if evals else None),
        '학습 루프 train_runtime: '+str(final.get('train_runtime'))+'초 (다운로드·초기 로딩 등을 모두 합친 시간은 아님)',
        '', '주의: 검증 손실은 상담 정답률이 아니다. 실제 답변 비교·Studio 실행·사이트 도입은 아직 남았다.',
        '최초 GPU 시험은 토큰 계약 불일치로 실제 학습 전에 중단했다. 실패 자료와 제출 코드를 보존했다.',
        '두 번째 실험은 원본 저장소·리비전과 공식 템플릿을 사용하고 모든 학습 토큰 ID·임베딩 범위를 검사했다.',
        '다른 사용자의 작업을 종료하지 않았고 자동 모델 교체를 하지 않았다. 새 결과의 GitHub 업로드는 아직 하지 않았다.']
    (OUT/'RESULT.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    h=ROOT.parent/'remote-work/development-history.json';doc=json.loads(h.read_text(encoding='utf-8'))
    event={'id':'H18','phase':'Qwen3 상담 LoRA GPU 시험과 첫 파일럿','date':'2026-11-25',
        'attempt':'2스텝 시험을 통과한 경우에만 1에포크 파일럿으로 이어지는 제한된 파이프라인을 별도 환경에서 실행했다.',
        'result':f"첫 실험은 Unsloth 자동 배포본 선택·토큰 계약 불일치로 학습 전 중단했다. 두 번째는 공식 모델·템플릿의 토큰 ID를 확인하고 시험을 통과해 학습 80개·검증 20개로 {len(losses)}스텝을 수행했다. train_loss={final.get('train_loss')}, eval_loss={evals[-1].get('eval_loss') if evals else None}, 최대 reserved={pilot.get('peak_reserved_mib')}MiB. 어댑터를 별도 저장했다.",
        'decision_reason':'손실 감소와 실제 상담 능력을 구분한다. 같은 모델의 어댑터 비활성/활성 답변 평가 전에는 사이트에 적용하지 않는다. 실패 실험도 삭제하지 않고 보존했다.',
        'status':'파일럿 학습 완료, 답변 평가 대기, 사이트 미적용','evidence':'file_verified',
        'sources':['director-v2/teacher-v1/evidence/training-v1/failure_review.json','director-v2/teacher-v1/evidence/training-v2/summary.json','director-v2/teacher-v1/evidence/training-v2/pilot-v1/manifest.json']}
    doc['events']=[e for e in doc['events'] if e['id']!='H18']+[event]
    h.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=[doc['project']+' 개발 과정 기록','정리일: '+doc['compiled_date_kst'],doc['scope'],'']
    for e in doc['events']:
        lines += [e['id']+' '+e['phase'],'시기: '+e['date'],'시도: '+e['attempt'],'결과: '+e['result'],'판단·수정 이유: '+e['decision_reason'],'상태: '+e['status'],'근거 구분: '+e['evidence'],'근거: '+' / '.join(e['sources']),'']
    h.with_name('DEVELOPMENT_HISTORY.txt').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k in ('status','optimizer_step_logs','pilot_peak_reserved_mib','training_metrics','validation_metrics','adapter_applied')},ensure_ascii=True))

if __name__=='__main__':main()
