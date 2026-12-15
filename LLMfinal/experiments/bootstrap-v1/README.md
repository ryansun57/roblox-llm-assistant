# Roblox 기획·Luau LLM 데이터 준비

현재 인수인계·교내/교외 절차는 [CAMPUS_WORKFLOW.md](docs/CAMPUS_WORKFLOW.md)를 우선 확인하세요.
현재 초기 초안 데이터는 train 36 / val 4 / eval 20개입니다. 사람의 검수·Studio 실행 검증 전의 bootstrap이며
네 종류 코드 뼈대를 공유하므로 전문 모델의 품질을 보장하는 데이터가 아닙니다.

Python 3.10 이상, 표준 라이브러리만 사용합니다. 명령은 프로젝트 루트에서 실행합니다.

```powershell
python src/collect_seed.py --limit 30
python src/prepare_data.py
```

## 파일

- `src/prompts.py`: 수석 PD 페르소나, 필수 4개 섹션, 서버 권위 및 경제 밸런스 지침.
- `src/collect_seed.py`: 공개 Roblox 차트에서 universe ID를 찾고 상세 정보와 투표를 조회합니다.
- `data/raw/roblox_games.json`: 게임 객체 배열. 제목, 장르, 설명, CCU, 좋아요/싫어요, 좋아요 비율, 출처, UTC 수집 시각, API 원본을 포함합니다.
- `data/raw/roblox_games_collection_report.json`: 수집 상태, 조회 URL, 오류, 대체 처리 내역.
- `src/prepare_data.py`: 검증·중복 제거·재현 가능한 분할. 실행 디렉터리와 관계없이 기본 경로는 이 프로젝트 기준입니다.
- `data/processed/`: 사용자가 준비할 `all_data.jsonl`과 분할 결과의 위치.
- `outputs/`: 검증 결과 등 산출물.

## 수집 결과 해석

`live`는 공개 차트에서 선택한 게임을 실제 조회했다는 뜻입니다. 기기 필터는 computer, 국가 필터는 all입니다.
이는 차트 노출 및 특정 시점의 관측이며 자체적으로 성장률이나 리텐션을 입증하지 않습니다.
차트 조회 실패 시 고정 universe ID로 실제 지표 수집을 시도하고 `live_fixed_seeds`로 표시합니다.
고정 ID 결과는 현재 인기 순위가 아닙니다. 전체 조회 실패 시 `unavailable`, 종료 코드 2,
빈 배열을 기록하며 숫자나 설명을 만들어 넣지 않습니다. 기존 데이터가 있으면 보존하고 최신 실패는 보고서에 기록합니다.
일부 투표 정보가 없으면 `null`을 사용합니다. HTTP 429/5xx에만 제한적으로 재시도합니다.
API 참고: https://create.roblox.com/docs/cloud/reference/domains/games

## 학습 원본과 분할

원시 게임 설명은 학습용 기획 답변이 아닙니다. `all_data.jsonl`은 별도 작성해야 합니다.
지원 형식은 각 줄마다 `{"instruction":"질문","input":"선택 문맥","output":"답변"}`
또는 `{"messages":[{"role":"user","content":"질문"},{"role":"assistant","content":"답변"}]}`입니다.
검증을 통과하면 공통 SYSTEM_PROMPT를 적용한 messages 형식으로 출력합니다.

답변은 다음 제목을 각각 별도 줄에 한 번씩 순서대로 포함하고 각 아래에 내용을 작성해야 합니다.

```text
[트렌드 및 리텐션 분석]
분석 내용
[코어 게임 루프]
루프 내용
[수익화(BM) 구조]
수익화 내용
[서버-클라이언트 Luau 뼈대 코드]
코드와 설명
```

검증은 섹션 구조를 확인하며 기획의 품질이나 Luau 코드의 실행 정확성을 보장하지 않습니다.
JSON 파싱 실패, 잘못된 메시지 순서, 누락/중복/빈 섹션은 제외하고 줄 번호·사유를 보고서에 남깁니다.
시스템 메시지·부가 메타데이터를 제외한 user/assistant 대화의 유니코드와 공백을 정규화해
같은 대화를 중복 제거합니다. 유사한 기획이나 같은 질문의 다른 답변을 의미 기반으로 묶지는 않습니다.

고유하고 유효한 예제 22개 이상이 필요합니다. 기본 seed 42로 섞은 뒤 `eval.jsonl` 20개를 먼저 떼고,
나머지의 10%를 반올림해 `val.jsonl`에, 나머지를 `train.jsonl`에 넣습니다.
작은 데이터셋에서는 정수 개수 때문에 9:1 비율에 오차가 있고 train/val은 최소 1개씩 유지합니다.
검증 결과는 `prepare_report.json`에 기록합니다. 유효 데이터 부족 시 기존 분할을 덮어쓰지 않고 종료 코드 2를 반환합니다.
prepare_data.py는 입력 파일이 없으면 안내 후 종료합니다. 현재 초안 입력과 분할은 별도의 build_bootstrap.py로 생성했습니다.

```powershell
python src/prepare_data.py --input data/processed/all_data.jsonl --output-dir data/processed --seed 42
```

## Ubuntu GPU 서버에서 학습·평가·GGUF 변환

프로젝트 폴더 전체(특히 `src/`, `data/processed/`와 `requirements-gpu.txt`)를 업로드합니다.
Python 3.11/3.12 가상환경과 NVIDIA CUDA 지원 PyTorch가 필요합니다. 현재 노트북의 Python 3.14 환경을 복사하지 마세요.
학교 서버에 이미 제공되는 CUDA/PyTorch 환경이 있다면 그것을 우선 사용합니다.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
# 학교 서버 CUDA/드라이버에 맞는 GPU용 PyTorch를 먼저 설치합니다.
# 명령 선택: https://pytorch.org/get-started/locally/
python -m pip install -r requirements-gpu.txt
python -c "import torch; print(torch.__version__, torch.cuda.is_available())"
python -m pip check
python -m pip freeze > outputs/requirements-gpu-resolved.txt

python src/train.py --check-data
CUDA_VISIBLE_DEVICES=0 python src/train.py
CUDA_VISIBLE_DEVICES=0 python src/evaluate.py
CUDA_VISIBLE_DEVICES=0 python src/export_gguf.py
```

의존성은 업로드 시점의 Unsloth 호환 조합으로 설치하고, 실제 설치 버전을 `pip freeze`와 학습 manifest로 기록합니다.
현재 로컬에서는 GPU 의존성을 설치하거나 모델을 다운로드하지 않았고, GPU 학습·생성·GGUF 변환은 실행하지 않았습니다.
따라서 서버의 CUDA 드라이버와 패키지 조합에 대한 실제 실행 검증은 서버에서 필요합니다.

- `train.py`: 선택한 단일 GPU의 총 VRAM을 확인합니다. 공칭 용량으로 반올림한 16 GiB 이상은 7B,
  8–15 GiB는 3B를 선택합니다(요청에서 비어 있던 13–15 GiB 구간도 3B). 8 GiB 미만은 중단합니다.
  다른 GPU의 VRAM을 합산하지 않습니다. 실제 여유 VRAM도 출력하지만 동시 사용 상황에 따른 OOM을 보장할 수는 없습니다.
  QLoRA 4bit, rank 16, 배치 1, 누적 8, 3 epoch를 사용합니다. 검증 loss가 가장 낮은 epoch의 어댑터를 저장합니다.
  SYSTEM_PROMPT를 적용하고 assistant 답변 토큰만 loss 대상으로 사용합니다.
  기본 문맥 2048 토큰을 넘는 예제는 조용히 잘라내지 않고 중단합니다. 필요한 경우 `--max-seq-length 4096`을
  사용하되 VRAM 사용량도 증가합니다. `train/val/eval` 모두 준비되어 있어야 하며 질문이 분할 사이에 겹치면 중단합니다.
  결과: `outputs/lora_adapter/`, `outputs/loss_curve.png`, `outputs/loss_history.json`, `outputs/training_manifest.json`.
  이미 어댑터가 있는 출력 폴더는 재학습으로 덮어쓰지 않습니다. 새 실행은 `--output-dir outputs/run2`를 사용합니다.
- `evaluate.py`: 학습 manifest와 데이터가 일치하는지 검사하고 eval 20개만 평가합니다.
  동일 모델에서 LoRA를 끄고 켜서 Base/Fine-tuned를 비교하므로 모델 2개를 동시에 적재하지 않습니다.
  동일한 한국어 프롬프트와 greedy 생성 조건을 사용하고 마지막 정답 답변은 입력에서 제외합니다.
  기본 평가 문맥은 4096, 최대 새 토큰은 1536이며 초과 시 안내 후 중단합니다.
  결과: `outputs/eval_report.md`(형식 지표 및 고정 선택 5쌍), `eval_generations.json`(전체 20쌍), `eval_metrics.json`.
  기존 결과를 덮어쓰므로 다른 실험은 별도 `--output-dir`을 지정합니다.
- `export_gguf.py`: 저장된 어댑터를 불러와 Unsloth의 공식 GGUF 내보내기로 16bit 병합 후 Q4_K_M 양자화합니다.
  변환용 llama.cpp 소스/도구를 내려받거나 빌드할 수 있어 인터넷과 C/C++ 빌드 도구가 필요합니다.
  서버에 `git`, `cmake`, `build-essential`, `curl`, `libcurl4-openssl-dev`, `pciutils`가 없다면 서버 관리자에게 설치를 요청합니다.
  병합용 RAM과 디스크도 필요합니다(7B 기준 RAM 32 GB, 여유 디스크 40 GB 이상을 준비 권장; 환경별 차이 있음).
  중간 파일은 `outputs/gguf_build_*`에 남깁니다. 최종 결과는 `outputs/roblox-pd-llm.gguf`이며 기존 파일은 덮어쓰지 않습니다.
  로컬 GGUF 실행기에서는 함께 생성된 `roblox-pd-llm.system.txt`를 시스템 프롬프트로 적용하고
  Qwen chat template를 사용해야 합니다. GGUF 파일만 불러온다고 한국어 PD 지침이 자동 적용되는 것은 아닙니다.

모델은 한국어 전용이 아닌 Qwen2.5-Coder입니다. 이 프로젝트에서는 한국어 설명/주석 지침을 명시합니다.
한국어 질문과 한국어 기획 답변으로 학습해야 의도한 응답 성향을 강화할 수 있으며,
실제 한국어 문장 품질과 Luau 코드 정확성은 평가 사례를 직접 읽고 Roblox Studio에서 확인해야 합니다.

참고: [Unsloth 설치](https://unsloth.ai/docs/get-started/install),
[공식 GGUF 변환](https://unsloth.ai/docs/basics/inference-and-deployment/saving-to-gguf),
[Qwen2.5-Coder 모델 카드](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct).

GPU 없이 로직 검증: `python -m unittest discover -s tests -v`.
VRAM 선택, 다중 대화의 assistant-only 마스킹, 형식 지표, 평가 질문 누수 차단을 확인합니다.
이는 실제 모델 로드·CUDA 커널·GGUF 변환 검증을 대체하지 않습니다.
