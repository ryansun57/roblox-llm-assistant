# 학교 안에서 학습하고, 학교 밖에서 사용하는 순서

서버는 학교 내부망에서만 접속 가능하다. 교외에서 서버를 모니터링하거나 파일을 받을 수 있다고 가정하지 않는다.
학습이 서버에서 시작되면 노트북 접속 종료와 관계없이 계속 실행할 수 있지만, 학교의 GPU 배정·세션 정책·시간 제한은 적용된다.

## 1. 노트북 준비 상태

AI가 작성한 초안 60개를 생성했다. 관측 스냅샷 기반 상담 30개와 가상 설계 상담 30개다.
학습 36, 검증 4, 평가 20개로 분리했으며 섹션 형식·대화 중복·분할 간 질문 중복을 확인했다.
Qwen 3B/7B 토크나이저에서 전체 예제는 최대 1728토큰이다. 기본 2048 문맥에 들어간다.
Luau 8개 고유 코드 블록(서버/클라이언트 4쌍)은 공식 Luau 컴파일러로 문법 검증했다.

이는 실행 경로를 확인하기 위한 작은 bootstrap 데이터다. 네 가지 공통 코드 뼈대를 공유하여 다양성이 제한된다.
eval 20개는 학습에서 제외되지만 같은 작성자·코드 템플릿을 사용한다. 독립적인 전문가 benchmark가 아니다.
실제 수석 PD 수준, 코드 정확성, 한국어 품질 향상을 입증하지 않는다.
사람의 검수와 Roblox Studio 동작 검증은 아직 남아 있다. 초안으로 첫 실험을 할 수 있지만 최종 학습 데이터로 간주하지 않는다.

검토할 파일:

- `outputs/dataset_review.md`: 질문·근거·답변 전체를 읽는 검수본.
- `data/curated/scenarios.json`: 사례별 질문·분석·경제·BM을 편집하는 원본.
- `examples/luau/`: 코드 뼈대 원본 및 테스트 범위.
- `data/processed/all_data.jsonl`: 출처·초안 상태를 포함한 생성본.
- `data/processed/train.jsonl`, `val.jsonl`, `eval.jsonl`: 실제 학습 파이프라인 입력.

수정 후 재생성(기존 분할이 바뀌므로 학습을 시작한 버전은 별도 보존):

```powershell
python src/build_bootstrap.py --force
python src/train.py --check-data
python -m unittest discover -s tests -v
python src/check_dataset.py --tokenizer-dir .tools/qwen-3b-tokenizer --luau-compile .tools/luau/luau-compile.exe --max-seq-length 2048 --report outputs/dataset_audit_3b.json
python src/check_dataset.py --tokenizer-dir .tools/qwen-7b-tokenizer --max-seq-length 2048 --report outputs/dataset_audit_7b.json
```

현재 노트북처럼 Transformers가 설치되어 있다면 `python scripts/validate_laptop.py --full`로
위 검증을 한 번에 실행할 수 있다. 공식 AutoTokenizer로 길이와 assistant-only 마스킹도 재확인한다.

처음부터 검증 도구를 다시 받으려면 `python -m pip install --target .tools/python -r requirements-local-check.txt`,
`python scripts/fetch_validation_tools.py`를 실행한다. 인터넷이 필요하며 `.tools/`는 학교 업로드에서 제외한다.
현재 코드 검증 의존성은 프로젝트 내부에만 설치했고 전역 Python 패키지를 변경하지 않았다.

## 2. 학교로 가져갈 ZIP

```powershell
python src/package_project.py --output outputs/roblox-pd-school.zip
python src/package_project.py --verify outputs/roblox-pd-school.zip
```

ZIP은 코드·데이터·출처·설정·가이드·검증 결과와 파일별 SHA-256 manifest를 담는다.
Windows 가상환경, 다운로드 도구, 모델 가중치, 자격 증명, `.env`는 포장하지 않는다.
기존 ZIP이 있으면 다른 파일명을 지정한다. USB 또는 학교에서 허용한 파일 전송 수단으로 이동한다.
학교에 도착한 다음 SFTP/SCP로 서버의 본인 프로젝트 경로에 복사한다.
프로젝트의 신뢰할 수 있는 코드로 ZIP manifest를 검사한 후 프로젝트 디렉터리에 압축 해제한다.
학교 데스크톱에서 새 대화를 열면 `PROJECT_STATUS.md`를 읽어 달라고 요청한다.

## 3. 학교 내부망에서 서버 준비

프로젝트 루트에서 실행:

```bash
python3 src/server_tools.py preflight
# 다른 저장 경로 후보도 검사 가능
python3 src/server_tools.py preflight --storage /실제로_사용_가능한_경로
```

`nvidia-smi`와 `df -h`를 실제 서버에서 실행하고 선택 경로가 쓰기 가능하고 30 GiB 이상 남았는지 확인한다.
free GPU가 본인에게 배정된 GPU라는 뜻은 아니다. quota·보존기간·학교 GPU 사용 지침을 확인한다.
캐시·체크포인트·GGUF 중간 파일을 고려하면 30 GiB를 넘는 여유가 유리하다.
다른 경로를 조회했다고 프로젝트나 모델 캐시가 그곳으로 자동 이동하지는 않는다.
필요하면 학습 전에 프로젝트를 선택 경로에 배치하고 `HF_HOME`도 여유 공간이 있는 본인 캐시 디렉터리로 지정한다.

```bash
bash scripts/setup_server.sh
source .venv-gpu/bin/activate
python src/train.py --check-data
```

학교가 제공하는 Python 3.11 module을 먼저 활성화할 수 있다. Python 3.11/venv가 없으면 관리자에게 설치 경로를 문의한다.
스크립트는 프로젝트 `.venv-gpu`만 만들고 sudo 또는 전역 pip를 사용하지 않는다.
CUDA 드라이버에 맞는 PyTorch 인덱스를 정해야 하면 공식 선택기를 사용하고 아래처럼 실행한다.

```bash
# 아래 값은 예시 토큰이므로 그대로 실행하지 말고 공식 선택기의 실제 URL로 교체한다.
TORCH_INDEX_URL='공식_CUDA_휠_인덱스_URL' bash scripts/setup_server.sh
```

GPU PyTorch 선택: https://pytorch.org/get-started/locally/
환경 설치와 최초 모델 다운로드에는 서버에서 인터넷 접근이 필요하다.
서버의 외부 인터넷도 제한된다면 학교가 허용한 패키지 미러 또는 wheel/모델 캐시 반입 절차로 별도 준비해야 한다.

## 4. 학교를 떠나기 전에 학습 시작

직접 GPU 실행이 허용된 서버에서, 본인에게 배정된 GPU를 선택한 뒤:

```bash
# GPU 번호는 실제 배정값으로 지정한다. 무조건 0을 사용하지 않는다.
export CUDA_VISIBLE_DEVICES=배정받은_GPU_번호
python src/server_tools.py start --session roblox-pd --pipeline
tmux attach -t roblox-pd
```

`--pipeline`은 학습 → 평가 → GGUF 변환을 순서대로 실행한다. 학습만 하려면 옵션을 뺀다.
각 단계가 실패하면 다음 단계를 실행하지 않고 `outputs/job_status.json`에 오류를 남긴다.
상세 로그는 `outputs/training.log`에 저장한다. 첫 실제 학습 loss를 확인한 다음 `Ctrl+B`, `D`로 detach한다.
그 뒤 노트북을 덮어도 서버 작업은 남지만 교외에서는 상태 확인이나 오류 수정이 불가능하다.

학교가 Slurm/PBS를 쓰면 스케줄러의 GPU 배정을 먼저 받아야 한다. tmux가 GPU를 배정하지 않는다.
서버 도구는 스케줄러가 감지되는데 배정이 없으면 직접 실행을 중단한다.
배치 작업 내부에서는 `.venv-gpu/bin/python src/server_tools.py _run --pipeline`으로 로그 래퍼를 실행할 수 있다.
큐 이름·GPU 수·시간·계정은 학교 지침대로 작성해야 하므로 임의 sbatch 자원값을 만들어 넣지 않는다.
tmux는 서버 재부팅, OOM, 배정 종료, 학습 오류로부터 프로세스를 복구하지 않는다.

중단된 동일 실행을 이어갈 때는 데이터·시스템 프롬프트·seed·모델 크기를 유지한다.
실제로 존재하는 checkpoint 번호로 교체한다:

```bash
python src/server_tools.py start --session roblox-pd-resume --pipeline --resume-checkpoint outputs/checkpoints/checkpoint-N
```

이는 optimizer 상태를 포함한 동일 실행 재개다. 수정 데이터를 넣고 완료된 어댑터를 추가 학습하는 기능은 아니다.
수정 데이터로 새 실험을 하려면 `--output-dir outputs/run2`를 사용하여 기반 모델에서 다시 학습한다.

## 5. 다음 학교 방문 때 결과 회수

```bash
python src/server_tools.py status
tail -n 80 outputs/training.log
python src/package_project.py --mode return --output outputs/roblox-pd-return.zip
python src/package_project.py --verify outputs/roblox-pd-return.zip
```

반환 ZIP에는 최종 GGUF·한국어 시스템 프롬프트·LoRA 어댑터·학습 manifest·loss 그래프·평가 결과와
현재 코드/데이터를 포함한다. 학습용 기반 모델 전체 캐시는 포함하지 않는다.
출력 폴더를 바꿨다면 status에 `--output-dir`, 패키지에 `--run-dir`을 지정한다.
학교 안에서 반환 ZIP을 노트북으로 가져온 후 파일별 검증을 하고 별도의 버전 폴더에 압축 해제한다.
ZIP 생성기는 파일 수와 checksum을 확인하지만 Studio 정확성이나 학습 성능을 검사하는 도구는 아니다.

## 6. 학교 밖에서 로컬 사용·수정

Windows용 llama.cpp 실행 파일을 공식 프로젝트에서 준비한다:
https://github.com/ggml-org/llama.cpp/releases

학습된 GGUF를 `outputs/roblox-pd-llm.gguf`에 두고 실행:

```powershell
python src/local_chat.py --llama-cli 'C:\실제경로\llama-cli.exe'
```

로컬 파일만 사용하며 서버 주소나 학교 내부망 접속은 필요하지 않다.
기본 CPU 실행으로 시작한다. 실제 노트북 RAM/GPU와 응답 속도는 로컬 실행 후 확인해야 한다.
`--gpu-layers`를 올리면 지원되는 로컬 GPU에 일부 레이어를 배치할 수 있다.
말투·역할·출력 지침은 `config/local_system_prompt.txt`를 수정한다.
가중치가 즉시 바뀌는 것은 아니며, 학습 지침을 바꾸려면 `src/prompts.py`와 데이터도 함께 수정한다.
노트북에서 데이터·코드를 개선하고 다음 학교 방문 때 새 school ZIP을 가져가 재학습한다.
처음에는 GGUF가 아직 없으므로 로컬 추론을 실행할 수 없다. 명령 구성만 확인하려면 `--dry-run`을 사용한다.

참고: https://github.com/ggml-org/llama.cpp/blob/master/tools/cli/README.md
https://github.com/tmux/tmux/wiki/Getting-Started
