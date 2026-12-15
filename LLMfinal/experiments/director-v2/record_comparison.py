"""Record measured development results; never turns automatic flags into accuracy."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    status=json.loads((ROOT/'evidence/candidate-4b-v1/status.json').read_text(encoding='utf-8'))
    if status.get('status')!='complete_review_required':
        raise RuntimeError('Wait for the complete comparison and sampling diagnostic')
    report=json.loads((ROOT/'evidence/comparison-v1/paired_results.json').read_text(encoding='utf-8'))
    if report['matched_pairs']!=30:raise RuntimeError('Expected 30 matched inputs')
    candidate=json.loads((ROOT/'evidence/candidate-4b-v1/candidate_greedy.json').read_text(encoding='utf-8'))
    sampled=json.loads((ROOT/'evidence/candidate-4b-v1/candidate_sampled.json').read_text(encoding='utf-8'))
    if len(sampled['cases'])!=5:raise RuntimeError('Incomplete sampling diagnostic')
    a,b=report['baseline'],report['candidate']
    result=(f"같은 입력의 개발 질문 30개에 두 모델 모두 응답했다. 기존 배포 3B base 모드/별도 4B 후보의 자동 반복 경고는 {a['repetition_flagged']}/{b['repetition_flagged']}개, 토큰 한도 잘림은 {a['truncated']}/{b['truncated']}개였다. "
        f"4B 프로세스의 PyTorch 최대 reserved 메모리는 {candidate['peak_reserved_mib']}MiB였다. 일부 근거 답변은 개선됐지만 거리·시간 혼동, 잘못된 RemoteEvent 설명, 잘못된 UI 배치가 남았다. 생성 설정이 다른 탐색 질문 5개도 별도로 보존했다.")
    decision="Qwen3 4B를 추가 개선 후보로 유지하되 현 답변을 사이트에 즉시 적용하지 않는다. 관련성 없는 근거 주입과 답변 길이·상태 처리·개발 코드 정확성을 먼저 개선하고, 검토된 상담 예제로 SFT를 준비한다. 이 비교는 작성자 선정 근거를 제공한 개발 실험이며 검색 성능·독립 최종 정확도·Studio 실행 검증이 아니다."
    history=ROOT.parent/'remote-work/development-history.json'
    doc=json.loads(history.read_text(encoding='utf-8'))
    event={'id':'H15','phase':'기존 운영 모델과 독립 4B 후보 비교','date':'2026-11-25','attempt':'기존 3B 서버는 유지하고 Qwen3-4B-Instruct-2507을 별도 프로세스에서 NF4로 로드했다. 근거 문서 7개·개발 질문 30개·동일 프롬프트와 greedy 생성으로 비교했다.','result':result,'decision_reason':decision,'status':'비교 완료·적용 보류. 새로운 LoRA 학습·실제 검색 구현은 미실행','evidence':'file_verified','sources':['director-v2/evidence/comparison-v1/paired_results.json','director-v2/evidence/candidate-4b-v1/content_review.json','director-v2/evidence/candidate-4b-v1/candidate_sampled.json']}
    doc['events']=[e for e in doc['events'] if e['id']!='H15']+[event]
    history.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=[doc['project']+' 개발 과정 기록','정리일: '+doc['compiled_date_kst'],doc['scope'],'']
    for e in doc['events']:
        lines += [e['id']+' '+e['phase'],'시기: '+e['date'],'시도: '+e['attempt'],'결과: '+e['result'],'판단·수정 이유: '+e['decision_reason'],'상태: '+e['status'],'근거 구분: '+e['evidence'],'근거: '+' / '.join(e['sources']),'']
    (history.parent/'DEVELOPMENT_HISTORY.txt').write_text('\n'.join(lines),encoding='utf-8')
    note=['BUILD MATE 첫 모델 비교 결과','',result,'',decision,'',
      '측정 조건과 한계',
      '- 기존 모델은 과거 PEFT 체크포인트를 읽고 어댑터를 비활성화한 현재 서버 base 모드다. 독립 재로드한 3B와 비교하지 않았으므로 모든 차이를 모델 크기 탓으로 돌릴 수 없다.',
      '- 모델 입력 메시지와 출력 한도 해시가 30쌍 모두 일치했다. 토크나이저와 서버 최적화 조건은 다르다.',
      '- PyTorch reserved 값은 후보 프로세스의 할당 관리자 측정이다. GPU 전체 점유량이나 LoRA 학습 메모리 요구량이 아니다.',
      '- 4B greedy 중앙 응답 시간 '+str(b['median_seconds'])+'초, 기존 서버 '+str(a['median_seconds'])+'초. 다른 런타임 조건을 포함하므로 순수 모델 속도 벤치마크가 아니다.',
      '- 일부 수동 내용 검토이며 독립 정답률을 산출하지 않았다. 코드 실행은 하지 않았다.',
      '- 원문·검토·측정값은 로컬에 보존했다. 이번 새 자료는 아직 GitHub에 업로드하지 않았다.',
      '', '다음 작업: 관련 근거 선택 → 대화 상태 처리 → 짧고 정확한 모범 상담 답변 → 파일럿 SFT → 분리 평가 → 단계별 만들기 통합.']
    (ROOT/'evidence/comparison-v1/RESULT.txt').write_text('\n'.join(note)+'\n',encoding='utf-8')
    print('Recorded H15 and RESULT.txt; no model adoption or training')

if __name__=='__main__':main()
