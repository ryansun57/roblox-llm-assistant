# Roblox PD LLM 인수인계

## 목표와 언어 정책

Roblox 트렌드를 근거로 리텐션·재화 밸런스·수익화를 검토하고 Luau 구현 뼈대를 제안하는 수석 PD 모델.
질문·기획 답변·설명·코드 주석은 한국어 중심으로 작성한다.
Luau 문법, 영어 변수명, Roblox API와 고유명사는 원문을 유지한다. 영문 입력 자료도 허용한다.
필수 답변 섹션은 `src/prompts.py`의 REQUIRED_SECTIONS와 SYSTEM_PROMPT를 따른다.

## 이 노트북에서 확인한 상태 (2026-11-18, 한국 시간)

- `src/prompts.py`, `collect_seed.py`, `prepare_data.py`, `train.py`, `evaluate.py`, `export_gguf.py` 작성.
- Roblox 게임 30개를 공개 API에서 수집하여 `data/raw/roblox_games.json`에 저장.
- 데이터 파이프라인 검증 및 GPU/노트북 워크플로 CPU 로직 테스트 9개 통과.
- GPU 의존성 설치, 실제 모델 다운로드·학습·추론 평가·GGUF 변환은 아직 실행하지 않음.
- 한국어 초안 60개 생성: 관측 스냅샷 기반 상담 30개 + 가상 설계 상담 30개.
- `data/processed/`에 all_data.jsonl, train 36개, val 4개, eval 20개 생성.
- Qwen 3B/7B 공식 토크나이저 검증: 최대 1728토큰, 기본 2048 한도 통과.
- 공식 Luau 0.747 컴파일러에서 8개 고유 코드 블록 문법 검사 통과.
- 데이터는 AI 작성 bootstrap 초안이며 사람의 승인·Roblox Studio 엔진 검증은 아직 없음.
  네 종류 코드 뼈대를 공유하므로 독립적인 전문 성능 benchmark가 아님.
- 원시 게임 설명 30건은 학습용 한국어 질문·4섹션 답변 데이터셋이 아님.

## 서버에서 이어서 할 일

1. 실제 서버 접속 및 프로젝트 절대 경로 확인: `hostname`, `pwd`.
2. `nvidia-smi`, `df -h` 확인. 본인에게 배정된 GPU, 쓰기 권한·quota·보존기간이 있는 저장 경로 선택.
   요청 기준은 여유 30 GB 이상이며, 모델 캐시·체크포인트·GGUF 중간 파일을 고려해 더 넉넉하게 확보할 것.
3. `train.jsonl`, `val.jsonl`, `eval.jsonl` 존재 여부 확인.
   없으면 한국어 기획/코드 학습 예제를 준비하고 `src/prepare_data.py`로 생성.
4. 서버 내 프로젝트 전용 Python 3.11 가상환경 생성. 서버용 CUDA PyTorch 및
   `requirements-gpu.txt` 설치. 노트북 Windows 가상환경은 복사하지 않음.
5. `python src/train.py --check-data` 통과 확인.
6. 학교 GPU 사용 방식 확인. Slurm/PBS 등이 있으면 배정된 GPU 작업에서 실행.
   직접 GPU 실행이 허용되는 서버라면 서버 측 tmux에서 학습 실행 및 로그 저장.
7. 첫 학습 step과 loss 로그를 확인한 뒤 접속 해제. tmux는 서버 재부팅·작업 시간 제한을 해결하지는 않음.
8. 완료 후 `evaluate.py`, `export_gguf.py` 실행. 최종 GGUF와 system.txt, 평가 결과를 노트북으로 회수.

## 기기 간 연결 원칙

- 서버는 학교 내부망에서만 접속 가능. 교외 접속·모니터링·자동 동기화를 가정하지 않는다.
- 학교 안에서 학습을 시작하고 결과 GGUF·시스템 프롬프트·어댑터를 회수한다.
- 교외에서는 회수한 GGUF를 로컬 실행하고 지침·코드·데이터를 수정한다.
- 상세 실행 절차: `docs/CAMPUS_WORKFLOW.md`. 자동 연결을 시도하는 코드나 자격 증명은 없음.
- 학교 전달 ZIP: `outputs/roblox-pd-school.zip` 및 SHA-256 파일. 환경과 모델 캐시는 제외.
- 교외 로컬 실행 래퍼: `src/local_chat.py`, 편집할 지침: `config/local_system_prompt.txt`.
- 서버 준비/로그 실행 도구: `scripts/setup_server.sh`, `src/server_tools.py`.
- 동일 데이터로 중단 실행 재개는 `train.py --resume-from-checkpoint` 지원.
  수정 데이터를 넣어 완료된 LoRA를 추가 학습하는 방식은 아직 구현하지 않음. 새 출력 폴더에서 기반 모델 재학습 가능.
- 코드와 설정: Git 또는 명시적인 파일 복사로 같은 버전을 유지.
- 데이터셋: SCP/SFTP 등으로 전송하고 건수·해시로 버전 확인.
- 서버 가상환경·모델 캐시·학습 중 체크포인트: 서버에서 관리.
- 진행 상황: 이 문서와 서버 학습 로그, training_manifest.json에 기록.
- 대화가 다른 기기에서 보이더라도 로컬 파일과 서버 접근 권한까지 자동 전달된다고 가정하지 않음.
- 서버의 진행 상황을 이 문서에 갱신할 때 실제 프로젝트 경로, GPU, 환경 경로,
  tmux 세션 또는 스케줄러 job ID, 로그 경로, 데이터 건수, 마지막 완료 단계를 기록.

서버에서 새 대화에 전달할 문장:

> 이 프로젝트의 PROJECT_STATUS.md와 README.md를 먼저 읽어 줘.
> 현재 서버와 프로젝트 경로를 확인하고 GPU·저장공간·데이터셋을 점검한 뒤,
> 독립 Python 3.11 환경을 구성하고 학교 GPU 사용 방식에 맞춰 학습을 시작해 줘.
> 한국어 기획·설명과 영어 Luau 코드/API 방침을 유지해 줘.
