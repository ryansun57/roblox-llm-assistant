# 재현 범위와 환경

## GPU 없이 가능한 부분

- 저장된 HTML 가이드 열람.
- Python 표준 라이브러리 기반 로컬 사이트 실행.
- `verify.py`의 Python·Node.js 계약 검사.
- 데이터·평가 원문·실험 코드·프롬프트 읽기.

대화 생성·토크나이저 준비·GPU 재학습은 위 CPU 검사와 별개다.

## 실제 실험 환경 기록

개발에 사용한 서버는 Ubuntu 22.04, Python 3.11.18, NVIDIA RTX 4070 약 12GB VRAM, RAM 약 32GB였다. 기록된 실행 로그의 주요 버전은 torch 2.14.1+cu130, Transformers 5.17.0, Unsloth 2026.11.6이다. 이는 당시 관측값이며 새 설치를 보장하는 의존성 잠금 파일이 아니다. 저장된 모든 패키지의 정확한 lockfile이나 모델 가중치를 제공하지 않는다.

학습 스크립트는 torch, Unsloth, Transformers, datasets, PEFT 및 관련 CUDA 의존성이 준비된 환경을 사용한다. 시스템 드라이버와 PyTorch CUDA 호환성을 먼저 검증해야 한다. 기존 공유 서버의 패키지를 이 문서만 보고 일괄 업그레이드하지 않는다.

## 규칙 분류 학습

`egg-rule-lora-v1/data/train.jsonl`, `val.jsonl`, `frozen_eval.json`이 별도 분할이다. `quality_review.json`의 검토 해시를 유지한다. 토크나이저를 제외했으므로 `prepare_data.py`는 로컬 tokenizer가 없으면 공식 Qwen 토크나이저를 내려받는다. 이 작업에는 네트워크·추가 Python 패키지가 필요하다. 이미 제공한 데이터를 점검하는 CPU 검사는 이를 수행하지 않는다.

GPU 환경에서 한 회차를 수동으로 훈련하는 기본 명령:

```bash
cd egg-rule-lora-v1
python train_round.py --round-dir outputs/manual-round-01 --train-file data/train.jsonl
python evaluate_round.py --round-dir outputs/manual-round-01
```

위 명령은 학습을 새로 시작하며 모델 다운로드·GPU·디스크 공간을 사용한다. 기존 실험 결과를 덮어쓰지 않는 새 경로를 사용한다. 고정 평가를 반복해서 보고 학습 데이터를 맞추면 평가 의미가 훼손된다.

`auto_run.py`는 당시 서버 배치(`~/roblox-pd`, conda, tmux와 자기 추론 세션)를 전제한다. 다른 환경에 무조건 실행하지 말고 읽고 경로를 조정한다. 같은 이름의 다른 작업이 자신의 작업인지 먼저 확인해야 한다.

## 기존 대화 서버의 의존성

현재 `roblox-build-guide/model-bridge/remote_model_server.py`는 과거 pilot 체크포인트를 읽고 기본 모델 모드에서 어댑터를 비활성화한다. 이 과거 가중치는 서버에 있으며 GitHub에는 없다. 따라서 이 저장소만 복제해 즉시 모든 GPU 기능을 켤 수 있다고 보장하지 않는다. 가중치를 별도 확보하거나 별도 모델 서버를 구성해야 한다. 새 규칙 LoRA를 학습했다고 기존 앱에 자동 적용되는 것도 아니다. 도입 기준과 health 계약을 검증해야 한다.

SSH 도구는 `ROBLOX_SSH_TARGET` 환경 변수 또는 명시적 `--host`를 사용하도록 내보냈다. 학교 서버 주소와 계정 홈 경로는 제거했다. `/opt/miniforge3`와 conda 환경명은 당시 배치 예시다. 비밀번호·키·인증 쿠키를 Git에 추가하지 않는다.

## 내보내기 처리

일부 증거 JSON과 과거 문서의 서버·로컬 경로만 비식별화했다. 평가 답변·점수는 바꾸지 않았다. 과거 PACKAGE_MANIFEST의 해시는 당시 원본용이며 비식별화한 사본 검증에 사용하지 않는다. 현재 업로드 파일은 루트의 SOURCE_MANIFEST로 확인한다.
