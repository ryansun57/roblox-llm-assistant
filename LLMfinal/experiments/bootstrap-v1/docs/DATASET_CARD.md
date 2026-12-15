# Roblox PD bootstrap v1

한국어 설계 상담과 영어 Luau/API를 결합하는 로컬 실험용 초안이다.
AI가 작성했으며 사람의 검수를 마친 전문가 정답 데이터가 아니다.

## 구성과 출처

- 총 60개: 저장된 Roblox 공개 API 스냅샷을 문맥으로 사용한 상담 30개, 가상 설계 상담 30개.
- `data/raw/roblox_games.json`의 UTC 관측 시점·실제 지표·출처 URL을 문맥과 메타데이터에 보존했다.
- 게임의 실제 플레이, 리텐션, 매출은 관측하지 않았다. 제안된 루프는 원작의 동작 설명이 아니다.
- API 설명글을 모범 기획 답변으로 복사하지 않았고, 게임 제목과 관측 지표를 구분해서 사용했다.
- 가상 질문의 수치와 효과는 가정으로 표시한다. D1 18→22, 공급 100만/소비 40만 등은 실제 게임 통계가 아니다.
- 초안 원본 `data/curated/scenarios.json`을 편집한 뒤 build_bootstrap.py로 재생성한다.

## 범위

리텐션 지표 해석, 작은 MVP, 소프트 재화, 공정한 BM, 모바일 초기 경험,
외형 선택, 서버 가격표, 호출 제한, 체크포인트 진행, 구매/저장 코드의 한계를 다룬다.
실제 ProcessReceipt의 영속 멱등 처리, 거래, 물리 치트 방어, 전투 판정은 구현 범위 밖이라고 명시한다.

## 분할과 검증

- seed 42, 고유 대화 60개에서 eval 20개를 먼저 분리. 남은 40개를 train 36/val 4로 분할.
- 대화의 형식과 중복, 분할 간 질문 중복, 4개 제목의 순서와 내용, Luau 블록을 검사했다.
- 두 모델의 공식 tokenizer.json과 chat_template로 최대 1728토큰 확인.
- 실제 Transformers AutoTokenizer에서도 두 모델 각각 60개 예제의 길이·assistant-only 마스킹을 확인했다.
- 8개 고유 코드 블록을 공식 Luau 0.747로 문법 컴파일했다.
- 사람의 전문 평가와 Roblox Studio 다중 클라이언트 실행은 수행하지 않았다.

## 중요한 한계

네 종류의 서버/클라이언트 코드 뼈대가 반복되므로 템플릿 암기와 과적합 위험이 크다.
round 조회 예제가 30/60으로 많고 실제 게임 메커니즘을 구현한 독립 코드의 다양성은 낮다.
형식 준수 개선을 확인하는 작은 실험에는 사용할 수 있지만, 유용한 전문 모델을 만드는 데 충분하다고 판단하지 않는다.
eval도 같은 작성 방식과 공통 코드 템플릿을 공유하여 독립적인 코드 작성 능력이나 시장 판단력을 입증하지 못한다.
val 4개로 고른 최적 epoch는 변동성이 크다. 최종 판단은 별도 전문가 질문과 Studio 실행 결과로 해야 한다.

## 다음 데이터 개선

실제 플레이 관찰·적법하게 확보한 자료·직접 실행한 Luau 구현으로 다양성을 늘린다.
정확한 실패 사례와 수정 전후 이유를 포함하고, 같은 게임·같은 코드의 변형이 평가에 섞이지 않도록 그룹 단위로 관리한다.
전문가가 작성한 별도 평가 질문과 실행 테스트를 확보한다. 데이터와 평가 버전은 학습 전에 고정한다.
미래의 새 데이터 버전은 별도 출력 폴더에서 실험하고 이전 모델의 manifest·평가 결과를 보존한다.

참고 문서:

- https://create.roblox.com/docs/scripting/security/client-server-boundary
- https://create.roblox.com/docs/scripting/events/remote
- https://huggingface.co/unsloth/Qwen2.5-Coder-3B-Instruct-bnb-4bit
- https://huggingface.co/unsloth/Qwen2.5-Coder-7B-Instruct-bnb-4bit
