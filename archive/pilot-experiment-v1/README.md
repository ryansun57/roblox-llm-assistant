# 두 번째 소규모 시험 준비

실제 학습은 아직 시작하지 않았다. 기존 학교 프로젝트의 src, data/processed, outputs 및 60개 시험 모델은 변경하지 않는다. 이 폴더 자체가 별도 실행 루트이며 outputs도 이 폴더 안에 생성된다.

## 데이터 선택

- 50개 AI 후보 중 43개를 제한된 시험 학습 후보로 선택했다. 모두 AI 내용 검토와 항목별 범위 제한 Studio 검사 근거가 있다. 사람 승인·전체 기능 검증 데이터라고 표시하지 않는다.
- 7개 제외: 구매 영수증, 로드 실패, 거래, 전리품 영속 지급, 저장 예산, 모바일 입력, 실제 스트리밍 재등장. 제외 사유는 data/excluded.json.
- 학습 39 / 검증 4. 관련 사례를 보수적 그룹으로 묶고 그룹을 통째로 한 분할에만 둔다. split seed=42.
- 평가 20개는 새로 작성한 고정 개발 질문이다. 문항별 rubric은 JSON 메타데이터에만 두며 생성 입력에는 질문만 넣는다. 전문가 독립 벤치마크가 아니고, 의미 기반 누수가 독립적으로 검증된 것도 아니다. 일반 API·설계 패턴은 공유될 수 있다.
- 기존 평가 20개는 보존한다. 새 평가셋의 점수와 예전 점수는 서로 다른 질문이므로 직접 비교하지 않는다. 이번 실행의 Base/Fine-tuned를 동일한 새 20개 질문에서 비교한다.

이 작은 실험의 목적은 데이터 개선 방식의 효과 확인이다. 1,200~1,500개 목표를 달성했다고 간주하지 않는다.

## 서버 준비 점검

이 폴더를 ~/roblox-pd/pilot-experiment-v1 에 복사했을 때:

```bash
conda activate "$HOME/.conda/envs/roblox-pd"
cd ~/roblox-pd/pilot-experiment-v1
python -m unittest -v
python src/train.py --check-data
python check_experiment.py --tokenizer ../outputs/lora_adapter --report server_preflight.json
```

토크나이저 경로는 기존 시험 어댑터의 파일만 읽는다. 해당 어댑터 가중치를 이어 학습하는 설정이 아니다. 새 학습은 원래 Qwen 기반 모델에서 시작한다. 설치된 GPU 패키지는 기존 전용 conda 환경을 사용한다.

## 다음 단계에서 실행할 명령

실행하기 전에 서버의 배정 GPU와 현재 사용 상태를 확인한다. 아래는 이 실험 전용 폴더에서 실행해야 한다.

```bash
CUDA_VISIBLE_DEVICES=0 python src/train.py
CUDA_VISIBLE_DEVICES=0 python src/evaluate.py
python make_quality_scorecard.py
```

위 세 단계를 순서대로 실행하고 실패 시 중단·로그를 남기는 선택적 실행기는 `python run_pipeline.py`다. 작업 상태는 pipeline_status.json, 상세 로그는 experiment.log에 남는다. 실행 후 재시도할 때 기존 모델·로그를 지우지 않고 실패 단계를 먼저 확인한다. 로그를 남기면서 SSH 연결과 무관하게 계속 돌리려면 서버 tmux 안에서 실행해야 한다.

대화에서 실험 준비 결과를 확인한 후 별도 학습 단계로 진행한다. 이번 준비 스크립트는 GPU 작업을 자동 시작하지 않는다.

훈련 설정은 기존 3B QLoRA, 3 epoch를 유지하고 39개 파일럿 기준 warmup_steps=1을 명시했다. 데이터가 커지면 워밍업 설정도 다시 검토해야 한다.

## 평가 해석

형식 준수율·코드 블록 포함률·잘림 비율은 코드 정확성이 아니다. 생성 후 quality_scorecard.json의 질문 적합성·근거·코드·보안 항목과 critical failure를 검토한다. 답변이 잘렸으면 실패·제한으로 기록한다. 검사하지 않은 코드를 실행 성공으로 채점하지 않는다.

src/train.py와 evaluate.py는 원래 ZIP에서 이 폴더로 복사한 별도 버전이다. 질문만 있는 평가 파일 지원, 그룹·파일 해시 검증, 삭제된 warmup_ratio의 대체만 추가했다. 원본 프로젝트 코드는 덮어쓰지 않는다. 변경·분할 버전과 SHA-256은 split_manifest.json 및 PACKAGE_MANIFEST.json에서 확인한다.
