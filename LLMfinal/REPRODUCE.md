# BUILD MATE 최종 제출 재현 안내

## 빠른 실행

서버 없이 결과만 둘러보기: 저장소 ZIP을 내려받아 `LLMfinal/START_DEMO.html`을 브라우저로 연다. 실제 캡처와 66초 영상이 있는 정적 결과물 안내이며, 실행 중인 LLM 서비스를 대체하지 않는다.

1. GitHub 저장소를 내려받고 `LLMfinal`을 연다.
2. 게임: `code/game-kit/egg-rescue/studio/EggRescue_Stage6.rbxlx`를 Roblox Studio로 열고 Play한다. 편집 화면이 비어 보여도 실행 시 맵이 생성된다.
3. 서비스: Python 3.11 이상에서 `python code/chat_server.py --no-browser` 실행 후 `http://127.0.0.1:8870/#build` 접속. `code/START_APP.cmd`도 같은 실행을 돕는다.
4. 유형 안내·제작 프롬프트·Luau/Studio 다운로드는 모델 없이 작동한다. 게임 자체에도 Python이나 외부 API 키가 필요 없다.
5. LLM 생성 상담은 별도 Ubuntu GPU 추론 서버가 필요하다. 기본 코드 주소는 로컬 `127.0.0.1:8080`; 학교 서버 주소·비밀번호는 포함하지 않았다. `ROBLOX_SSH_TARGET=user@your-server`를 지정한 뒤 `code/CONNECT_MODEL.cmd`를 사용할 수 있지만 해당 서버에 모델 환경·가중치가 미리 준비되어야 한다.

## 서비스 검사

```text
cd LLMfinal/code
python -m unittest discover -v
node test_build_conversation.cjs
node test_build_workbench.cjs
node test_chat_routing.cjs
node test_chat.cjs
node test_guide.cjs
node test_response_text.cjs
```

Python 서비스 런타임은 표준 라이브러리만 사용한다. Node.js는 JavaScript 검사·자료 내보내기용이며 일반 서비스 실행에 필수가 아니다. Roblox Studio는 게임 실행에 필요하다.

일부 순수 Luau 검사·컴파일 검사는 공식 Luau CLI가 `code/.tools/luau/luau.exe`, `luau-compile.exe`에 있을 때 실행된다. 실행 바이너리를 저장소에 넣지 않았으므로 없는 환경에서는 해당 검사가 SKIP이다. 전체 118개 검사를 동일 조건으로 재실행하려면 `https://github.com/luau-lang/luau/releases`에서 운영체제에 맞는 공식 CLI를 준비한다. 프로젝트의 실제 전체 검사 로그는 evidence에 포함한다.

## 학습 재현

- 기반 모델: `unsloth/Qwen2.5-Coder-3B-Instruct-bnb-4bit`; 비교·상담 후보: `Qwen/Qwen3-4B-Instruct-2507`.
- 모델별 라이선스와 배포 조건은 기반 모델 저장소에서 확인한다. 기반 가중치와 어댑터는 이 제출에 포함하지 않는다. 공개 모델 다운로드와 GPU 환경 구축이 필요하다.
- `experiments/director-v2/teacher-v1/data/train.jsonl`, `val.jsonl`과 `training_plan.json`, `tokenizer_source.json`이 상담 실험의 기준이다. 원본 데이터 SHA-256을 기록한 token_audit/content_review/학습 summary와 비교한다.
- 기록된 환경은 Python 3.11.18, torch 2.14.1, transformers 5.17.0, unsloth 2026.11.6, peft 0.21.3 등이다. 이는 당시 환경 기록이며 현재 모든 조합의 자동 설치 성공을 보장하는 lockfile이 아니다.
- 별도 conda 환경 `$HOME/.conda/envs/buildmate-director-v2`에서 `python train_teacher.py`로 감사를 확인한다. GPU 여유·환경 검사를 통과한 뒤에만 `--train --isolated-env --smoke`의 2스텝 시험, 별도 본 실행을 진행한다. 기존 결과 폴더는 자동 덮어쓰지 않으므로 새 실험 경로를 지정하도록 복제하거나 원본을 보존한 별도 작업 폴더에서 실행한다.
- `run_training_pipeline.py`, `evaluate_teacher.py`, `report_evaluation.py`와 과거 결과를 함께 제공한다. 어댑터가 없으면 학습 전후 GPU 응답 재생성은 즉시 실행되지 않는다. 먼저 가중치 확보·학습이 필요하다.
- `teacher-v2`, `prompt-v2`, `grounding-v1` 자료와 과거 결과는 입력 개선·비교 기록이다. 준비된 모든 자료를 실제 재학습한 것으로 간주하지 않는다.

## 게임 저장과 확장

기본 Stage6는 세션 전용이다. 캐릭터 리셋은 진행을 유지하고 게임 퇴장은 초기화한다. `code/game-kit/egg-rescue/extensions/persistence`는 가짜 저장소 검사를 마친 선택 확장이다. 기본 Studio 파일에 설치되지 않았고 실제 DataStore 검증은 남았다. 통합 순서와 사용자가 직접 해야 할 테스트 경험 게시·Studio API 설정은 해당 README에 있다.

## 데이터 출처·한계

`code/data/popular_snapshot.json`은 관측 시점의 공개 게임 자료이며 실시간 전체 순위가 아니다. `game_knowledge.jsonl`, `director_knowledge.jsonl`은 검색 자료다. 실제 학습 파일은 experiments 각 실험의 train/val과 manifest를 확인한다. 데이터 수는 중복·부분집합이 있어 합산 고유 건수로 쓰지 않는다.

모델 가중치가 없어도 공개 자료·학습 입력·설정·평가 원문과 요약·게임 실행으로 프로젝트의 수행 내용과 재현 절차를 검토할 수 있다. 외부 서버 없이 생성형 상담까지 완전히 재현되는 제출은 아니다.
