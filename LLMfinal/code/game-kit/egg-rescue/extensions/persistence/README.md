# 진행 저장 확장 코드

2026-12-15. 기본 Stage1~6 게임에는 설치·활성화하지 않았다. 독립 Luau 모듈과 가짜 DataStore 검사만 완료했다. 실제 클라우드 저장·재접속 성공을 뜻하지 않는다.

## 준비한 내용

`Persistence.luau`는 서버 전용 ModuleScript다. `UpdateAsync` 저장소를 주입받아 다음을 처리한다.

- 스키마 1과 정수·유한값·범위를 검사하고 coins, collection[3], level, bank, collectionGoalClaimed만 저장한다. 펫 수는 도감 합계로 복원한다.
- 운반 상태·알 소유자·부화 완료 시각·캐릭터·서버 시계는 저장하지 않는다. 오프라인 수입은 없다.
- 없는 키는 신규 플레이어로 처리하되 API 실패·잘못된 스키마·유효한 타 서버 잠금은 로드 실패로 구분한다. 로드 실패한 키는 저장하지 못한다.
- 만료가 있는 세션 잠금과 저장 시 소유권 검사를 사용한다. 살아 있는 다른 서버의 잠금을 빼앗지 않는다. 같은 키의 로드·저장 중복을 제한한다.
- 실패 요청은 최대 3회 재시도한다. 저장 응답 실패는 실제 반영 여부가 불명확할 수 있으므로 성공으로 표시하지 않는다.

## 기본 게임에 연결할 때 필요한 작업

1. **별도 테스트 경험**을 게시하고 테스트용 DataStore 이름을 사용한다. 운영 데이터에 바로 연결하지 않는다. Studio API 접근 설정은 계정 소유자가 확인해야 한다.
2. 모듈을 `ServerScriptService/EggRescue/Persistence`에 넣는다. 서버에서 DataStoreService:GetDataStore("EggRescue_Test_v1")와 HttpService:GenerateGUID(false)로 생성한 세션 토큰을 `Persistence.new`에 전달한다.
3. PlayerAdded에서 `load(UserId, Core.new())` 완료 전에는 sessions[player]를 만들지 않는다. 성공했을 때만 `Persistence.restore(data)`로 세션을 구성하고 기존 CharacterAdded 연결·HUD 동기화·펫 외형 복원을 한다. 실패 시 해당 플레이어의 플레이를 열지 않고 저장하지 않는다.
4. 60초 간격 저장으로 180초 잠금을 갱신한다. 저장 중 같은 플레이어의 추가 저장을 중복 실행하지 않는다. 실패·잠금 만료 시 플레이 진행을 중단하고 원인과 재접속 안내를 표시한다. 게임이 계속 바뀌는 동안 오래된 스냅샷을 반복 전송하지 않는다.
5. PlayerRemoving에서는 운반 소유권을 해제하고 변경을 정지한 뒤 `save(UserId, state, true)`로 저장·해제한다. BindToClose에서도 같은 플레이어의 종료 처리가 중복되지 않도록 관리한다. 종료 제한 시간 내 완료되지 못한 저장은 성공으로 기록하지 않는다.
6. 로드 중 퇴장, 로드 직후 퇴장, 저장 중 퇴장, 저장 실패 후 복구, 잠금 만료·충돌, 두 서버에서 빠르게 재접속을 실제 서버에서 검사한 다음 기본 파일에 반영한다. 음수인 Studio 로컬 테스트 UserId는 실제 저장 키로 사용하지 않는다.

## 실행한 검사

저장 성공과 복원, 중복 지급 방지를 위한 목표 플래그, 스냅샷 참조 분리, 잠금 충돌·만료, 실패한 로드의 덮어쓰기 금지, 잘못된 데이터, 저장 실패와 복구를 가짜 저장소에서 검사했다.

```text
luau extensions/persistence/test_persistence.luau
```

이 모듈은 완성된 서비스 생명주기 구현이 아니다. 위의 로드 중 퇴장·서버 종료·실제 API 제한과 불확실한 저장 결과의 재확인은 통합 검사가 남아 있다. 기본 게임은 계속 세션 전용이며 퇴장 후 초기화된다.

## 공식 참고 자료

- [Data stores](https://create.roblox.com/docs/cloud-services/data-stores)
- [Player data and session locking](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing)
- [DataStore best practices](https://create.roblox.com/docs/cloud-services/data-stores/best-practices)
- [Errors and limits](https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits)

문서 확인일: 2026-12-15. 공식 문서의 API·실패 처리 원칙을 참고해 별도로 작성했다. Roblox 공식 라이브러리 전체를 구현한 것은 아니다.
