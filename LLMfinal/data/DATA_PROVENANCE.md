# 데이터 구분

- 공개 게임 스냅샷: popular_snapshot.json. 조회 시각·공식 ID·출처 링크를 보존했습니다. 전체 Roblox 실시간 순위가 아닙니다.
- 검색 지식: game_knowledge.jsonl, director_knowledge.jsonl. 규칙·키워드 선택에 사용하며 가중치 학습 데이터와 다릅니다.
- 게임 심층 자료: egg_research_snapshot.json, egg_research_extended.json. 관측 사실과 설계 가설·제안은 구분합니다.
- 학습 자료: experiments 각 실험의 data/train.jsonl, val.jsonl, manifest·audit·review. 서로 중복·부분집합이 있어 합산 고유 건수로 쓰지 않습니다.
- 규칙 평가의 code/data/egg_evaluation.json은 저장된 고정 20문항 요약입니다. 자동 라운드 상태 로그의 분모 18은 검증 분할로 별개입니다.
- 상담 검증 20개는 10상황의 두 턴입니다. 개발 평가 30쌍의 추가 10개는 알려진 오류 재현으로 독립 최종 평가가 아닙니다.
- 외부 원작 소스·비공개 리텐션/매출 자료는 없습니다. 문서·게임 이미지의 권리는 Roblox와 각 제작자에게 있습니다.
