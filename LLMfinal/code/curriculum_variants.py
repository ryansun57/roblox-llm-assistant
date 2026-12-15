"""Named reference variants where the core loop differs inside one broad type."""
from copy import deepcopy
from curriculum import PETS,step,scope,foundation,persistence,final_test
from curriculum_extra import info

PETCOLLECT=deepcopy(PETS)
PETCOLLECT[0]=scope('PetGame','펫 2종·파괴물 1종·코인·알 1종·지역 2개',
    '펫 장착 → 파괴물 지정 → 서버 피해·처치 → 코인 획득 → 알 부화·펫 수집 → 다음 지역',
    '돌봄·씻기·원작 확률·거래·유료 알·다수 지역')
PETCOLLECT[1]=foundation('PetGame','Workspace/PetMap에 Breakables·EggStation·ZoneGate를 만들고 ServerStorage/PetTemplates에 펫 2종을 둔다.',
    'maxEquipped=1, breakableHP=30, petDamage=5, attackCooldown=1, eggCost=20; 학습용 값',
    'EquipPetRequest(petId), AssignTargetRequest(targetId), OpenEggRequest(eggType), PetStateChanged(snapshot)')
PETCOLLECT[4]=step('targets','펫으로 파괴물을 공략하기','펫의 시각 연출과 서버 피해 판정을 분리한다.',
    ['장착·따라오기 단계가 동작하는지 확인한다.','파괴물에 targetId·lifeId·체력을 서버에서 배정한다.'],
    ['ServerScriptService/PetGame/BreakableService (ModuleScript)','ServerScriptService/PetGame/PetService (ModuleScript)'],
    ['요청은 targetId만 받고 펫 소유·장착·대상 생존·지역 접근·캐릭터와 대상 거리·호출 간격을 서버에서 확인한다.',
     '피해량과 주기는 서버 설정에서 읽는다. 대상·펫·캐릭터가 바뀌면 이전 공격 루프를 종료한다. 클라이언트의 펫 이동을 타격 증거로 채택하지 않는다.',
     '같은 lifeId의 파괴·보상을 한 번만 처리한다. 두 이용자가 기여한 경우의 보상 정책은 SPEC에서 정하고 서버 기여 기록으로 지급한다.'],
    [('장착 펫으로 유효 파괴물을 지정한다.','설정 주기로 체력이 줄고 한 번 파괴된다.'),('미장착·잠긴 지역·원거리 대상을 요청한다.','공격이 거부된다.'),('둘이 동시에 마지막 체력을 공격한다.','동일 생명의 코인이 중복 지급되지 않는다.')],
    '클라이언트가 피해·보상·희귀도를 결정하지 않는다. 돌봄형 가이드의 CareRequest는 사용하지 않는다.',
    'Pet Simulator 99는 이 가이드에서 파괴물·코인 수집형으로 구분합니다. Adopt Me!의 먹이·씻기 단계를 그대로 사용하지 않습니다.')
PETCOLLECT[5]=step('eggs','코인으로 알을 열고 펫 수집','서버 가격과 추첨표로 한 요청을 한 번 처리한다.',
    ['알 종류 하나와 펫 2종의 가중치·코인 비용을 Config에 둔다.','EggStation·개인 펫 보유 한도를 정한다.'],
    ['ServerScriptService/PetGame/EggService (ModuleScript)','ServerScriptService/PetGame/PlayerData (ModuleScript)'],
    ['서버가 현재 코인·유효 알 종류·실제 거리·보유 한도·호출 간격을 확인한다.',
     '비용 차감·결과 확정·고유 petId 지급을 한 경로로 묶고 같은 요청의 재처리로 다시 추첨하지 않는다.',
     '무료 게임 내 코인만 사용하고 원작 뽑기 확률이라고 주장하지 않는다. UI는 서버 결과를 받은 뒤 수집품을 확정한다.'],
    [('코인이 충분할 때 한 번 요청한다.','정한 비용만 차감되고 고유 펫 하나가 생긴다.'),('연타·잔액 부족·보유 한도를 시험한다.','음수 재화·중복 지급이 없다.'),('같은 요청을 재전송한다.','같은 거래 결과를 다시 지급하지 않는다.')],
    '유료 랜덤 상품·거래·원본 내부 성장 곡선은 제외한다.',
    '새 펫을 얻는 것과 기존 펫을 장착하는 기능을 분리하면 오류를 찾기 쉽습니다.')
PETCOLLECT[6]=step('zones-ui','지역 해금과 수집 화면','서버가 해금 조건을 확인하고 다음 목표를 보여 준다.',
    ['잠긴 지역 한 곳과 ZoneGate를 준비한다.','펫 목록·코인·지역 상태를 표시할 HUD를 만든다.'],
    ['ServerScriptService/PetGame/ZoneService (ModuleScript)','StarterGui/PetHUD (ScreenGui)','StarterPlayer/StarterPlayerScripts/PetGameClient (LocalScript)'],
    ['서버 설정의 코인·진행 조건으로 지역을 해금한다. 클라이언트가 통과했다고 지역 소유를 인정하지 않는다.',
     '공격 서비스가 대상 지역 접근 권한을 다시 확인하게 한다. 시각 문 하나만 닫아 두는 방식에 의존하지 않는다.',
     '펫 장착·코인·알 결과·다음 지역 목표를 서버 스냅샷으로 표시하고, 리스폰 때 연결과 시각 모델을 정리한다.'],
    [('잠긴 지역의 파괴물을 직접 지정한다.','서버 공격이 거부된다.'),('같은 해금 요청을 반복한다.','비용과 해금이 중복 반영되지 않는다.'),('리스폰·늦은 접속 후 확인한다.','현재 펫·코인·지역 상태가 일치한다.')],
    '전체 월드·고급 환생·거래를 덧붙이지 않는다.',
    '이 하위 유형은 돌봄형과 첫 목표가 다릅니다. 파괴물→코인→알의 루프를 먼저 확인하세요.')
PETCOLLECT[7]=persistence('PetGame','보유 petId·petType·장착 ID·코인·해금 지역과 버전','현재 targetId/lifeId·진행 중 공격·시각 펫·알 연출')
PETCOLLECT[8]=final_test('PetGame','펫 장착 → 파괴물 지정 → 코인 → 알 부화 → 새 펫 장착 → 지역 해금 → 재접속','두 이용자의 소유권·기여 보상·알 중복 지급·잠긴 지역 직접 요청을 확인한다.')

VARIANTS={'petcollect':info('펫 육성·수집 / 파괴물형','펫으로 파괴하고 알을 수집','PetGame',
    'Pet Simulator 99의 핵심을 참고해 파괴물·코인·알·지역 해금을 연결합니다.',
    ['펫 공격','파괴물·코인','알 수집','지역 해금'],'펫 2종·파괴물 1종·알 1종·지역 2개',
    '돌봄·원작 확률·거래·유료 알은 제외합니다.',PETCOLLECT)}
