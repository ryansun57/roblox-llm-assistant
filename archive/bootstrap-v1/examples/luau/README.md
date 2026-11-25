# Studio에서 남은 검증

4개 폴더는 서로 독립된 최소 예제다. 하나씩 빈 Place에서 테스트한다.
각 폴더의 Server 파일은 ServerScriptService의 Script, Client 파일은
StarterPlayerScripts의 LocalScript로 배치한다. RemoteEvent는 서버가 생성한다.
checkpoint는 Workspace/Checkpoints 아래 이름 "1", "2", "3"인 Anchored Part 세 개를 먼저 배치한다.

정상 흐름:

- shop: E 키 1회로 coins 50→45, count 0→1. 10개 뒤 추가 교환은 거절.
- cosmetic: E 키로 서버 CosmeticColor 속성이 blue가 되고 클라이언트에 승인 메시지 표시.
- round: E 키로 서버 phase 조회. Lobby 10초 → Active 30초 → Finished 5초 순환.
- checkpoint: 각 Part 12 studs 이내에서 E 키를 눌러 1→2→3 승인.

Studio의 다중 클라이언트 모드에서 확인할 것:

- 두 이용자의 잔액·진행·외형이 서로 섞이지 않는지.
- 잘못된 문자열/테이블/존재하지 않는 상품을 보내도 경제가 변하지 않는지.
- 상점에 가격이나 수량 인자를 추가로 보내도 서버 카탈로그가 기준인지.
- 초당 반복 호출로 서버가 보상 또는 교환을 무제한 승인하지 않는지.
- checkpoint에서 NaN/무한대/소수/건너뛴 번호/멀리 떨어진 번호가 거절되는지.
- 재접속 시 세션 상태가 초기화되는지(이 예제의 명시된 제한).

공식 Luau 컴파일러의 문법 검증은 수행했으나 Roblox 엔진 동작 검증은 아직 수행하지 않았다.
지급 영속화, ProcessReceipt, 물리 치트 방어, 실제 전투 판정, 상용 UI를 구현한 예제가 아니다.
공식 경계 검증 문서: https://create.roblox.com/docs/scripting/security/client-server-boundary
