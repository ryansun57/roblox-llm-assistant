# 실험 기록 읽는 순서

1. model_ledger.json과 PROJECT_HISTORY_COMPLETE.txt로 실험·준비·보류를 구분합니다.
2. director-v2/evidence/comparison-v1: 3B/4B의 동일 입력 개발 질문 비교.
3. director-v2/teacher-v1/data와 training_plan.json: 상담 교사 자료·분할·학습 설정.
4. director-v2/teacher-v1/evidence/training-v2/summary.json: 완료된 1 epoch, 공식 토크나이저 확인, loss·시간·메모리.
5. 같은 폴더의 evaluation-v1: 30쌍 학습 전후 출력과 내용 검토·배포 보류 이유.
6. egg-rule-lora-v1: 규칙 ID 분류 SFT/QLoRA 실험. 라운드 선택 검증 18개와 고정 평가 20개는 다릅니다.
7. pilot-experiment-v1 및 bootstrap-v1: 초기 데이터·학습·실험 흐름.

준비·설정 파일에 과거 상태가 남아 있어도 최종 결과로 대체하지 않았습니다. 실행 결과 summary·manifest·검토 문서를 함께 읽으세요. 일부 원격 모델 출력·가중치는 이 제출에 없으며 포함 범위는 MANIFEST.json으로 확인할 수 있습니다. 역사 자료의 미래 계획은 완료 기능이 아닙니다.
