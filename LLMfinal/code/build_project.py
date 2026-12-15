"""Reviewed, original Luau prototype and a six-stage build curriculum.

Packages files for Studio; this Python program is NOT a game runtime.
"""
import base64
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from build_verification import verification_status
from build_delivery import installer, diagnostics, delivery_guide, bundle_bytes, RELEASE_CHECKS
from build_quality import quality_data, quality_guide

ROOT = Path(__file__).resolve().parent
KIT = ROOT / 'game-kit/egg-rescue'
FILES = {
    'Config.luau': 'ReplicatedStorage/EggRescue/Config · ModuleScript',
    'Core.luau': 'ServerScriptService/EggRescue/Core · ModuleScript',
    'World.luau': 'ServerScriptService/EggRescue/World · ModuleScript',
    'Server.server.luau': 'ServerScriptService/EggRescue/Server · Script',
    'Client.client.luau': 'StarterPlayer/StarterPlayerScripts/EggRescueClient · LocalScript',
}
SOURCES = [
    {'title': 'ProximityPrompt: E키·터치 상호작용', 'url': 'https://create.roblox.com/docs/reference/engine/classes/ProximityPrompt', 'used_for': '알 획득·강화 상호작용'},
    {'title': '클라이언트·서버 경계 검증', 'url': 'https://create.roblox.com/docs/scripting/security/client-server-boundary', 'used_for': '거리·상태·보상 서버 검증'},
    {'title': 'PVInstance: PivotTo', 'url': 'https://create.roblox.com/docs/reference/engine/classes/PVInstance', 'used_for': '괴수 이동·캐릭터 복귀'},
    {'title': 'Studio 설치·코드 편집', 'url': 'https://create.roblox.com/docs/studio/overview', 'used_for': '편집 모드 설치 코드'},
    {'title': '프로젝트 저장과 게시', 'url': 'https://create.roblox.com/docs/production/publishing/publish-games-and-places', 'used_for': '본인 계정 게시·접근 권한 확인'},
]
STEPS = [
    dict(id='setup', title='맵과 시작 화면', goal='빈 Baseplate에 맵·안전지대·시작 안내를 준비한다.', files=list(FILES),
         tasks=['정확한 경로에 Folder와 Script 종류를 구분해 배치한다.', 'Config.Stage=1로 시작한다. 외부 모델·플러그인·API 키는 쓰지 않는다.', '땅·안전지대·괴수 모형·알 3개와 HUD를 만든다. 아직 상호작용은 잠근다.'],
         tests=['Play에서 땅 위에 정상 생성되고 HUD가 보인다.', 'Output에 빨간 오류가 없다.', '정지 후 재실행해 객체·HUD가 중복되지 않는다.']),
    dict(id='carry', title='알 획득과 안전 귀환', goal='알 하나를 들고 안전지대로 돌아오는 흐름을 만든다.', files=['Config.luau','Core.luau','Server.server.luau','World.luau'],
         tasks=['Config.Stage=2. ProximityPrompt.Triggered에서 서버가 거리·살아 있음·빈손·알 소유자를 확인한다.', '같은 알은 한 명만 들 수 있다. 보상은 아직 주지 않는다.', '안전지대 귀환·사망·퇴장 시 운반을 정리하고 알을 원위치에 돌린다.'],
         tests=['E키 또는 터치로 알을 들면 앞에 운반 알이 보인다.', '두 플레이어가 같은 알을 집으면 한 명만 성공한다.', '귀환·캐릭터 재설정·퇴장 후 다른 플레이어가 알을 다시 집을 수 있다.']),
    dict(id='monster', title='괴수 추격과 재도전', goal='괴수가 알 운반자를 추격하고, 잡히면 다시 도전하게 한다.', files=['Config.luau','Server.server.luau','World.luau'],
         tasks=['Config.Stage=3. 알 운반자 중 감지 거리 안의 가장 가까운 사람을 추격한다.', '괴수는 사람이 아닌 네발 모형이다. 열린 평지에서 직선 이동하며 장애물 경로 탐색은 이번 범위가 아니다.', '안전지대에서는 잡지 않는다. 잡히면 운반만 취소하고 안전지대로 돌아간다.'],
         tests=['빈손일 때는 추격 대상이 되지 않는다.', '알을 들면 괴수가 접근하고 안전지대에서는 잡지 않는다.', '잡힌 뒤 알을 다시 집어 두 번째 귀환을 시도할 수 있다.']),
    dict(id='hatch', title='부화와 첫 펫', goal='안전 귀환 후 5초 뒤 펫과 코인을 한 번만 지급한다.', files=['Config.luau','Core.luau','Server.server.luau','World.luau','Client.client.luau'],
         tasks=['Config.Stage=4. idle→carrying→hatching→idle 상태 전이를 서버에서 관리한다.', '서버 시각으로 부화 완료를 판단한다. 클라이언트 타이머는 표시만 담당한다.', '펫 수와 코인을 지급하고 종류별 펫을 캐릭터 뒤에 표시한다. 세션 안에서만 보관한다.'],
         tests=['귀환 후 카운트다운이 끝나야 펫과 코인이 증가한다.', '귀환 지점에서 기다려도 같은 알 보상이 반복 지급되지 않는다.', '사망해도 이미 획득한 펫 수·코인은 유지되고 퇴장 후 재접속하면 초기화된다.']),
    dict(id='upgrade', title='보상으로 속도 강화', goal='획득한 코인을 소비해 이동 속도를 강화한다.', files=['Config.luau','Core.luau','Server.server.luau','Client.client.luau'],
         tasks=['Config.Stage=5. 파란 강화대에서 서버 가격으로 차감한다.', '부족한 잔액·원거리·너무 빠른 요청·최대 강화 초과를 거부한다.', '강화 후 빈손과 운반 속도를 모두 갱신한다. 사망 후에도 현재 세션의 강화 수준을 복원한다.'],
         tests=['20코인으로 첫 강화 후 잔액이 정확히 20 감소한다.', '코인이 부족하면 레벨·잔액이 바뀌지 않는다.', '강화 3회 후에는 코인을 더 차감하지 않는다.']),
    dict(id='release', title='한 판 완주와 제출 기록', goal='펫 3마리 획득까지 플레이하고 남은 결함을 기록한다.', files=list(FILES),
         tasks=['Config.Stage=6. 시작 안내→획득→추격→귀환→부화→강화와 세 종류 펫 도감을 확인한다.', '펫 수입은 온라인 중 10초마다 서버 은행에 쌓인다. 노란 수입대에서 회수하고, 세 종류 발견·속도 3강의 일회성 보상을 확인한다.', '아래 완성도 개발 과정에서 맵·튜토리얼·저장·다인·모바일·밸런스·출시까지 순서대로 확장한다. 미구현 기능을 완료라고 기록하지 않는다.'],
         tests=['펫 3마리를 모으면 목표 달성 안내가 나온다.', '두 사람이 각자 다른 알을 들 때 보상·펫 수가 섞이지 않는다.', '다시 시작해도 오류 없이 첫 획득부터 반복할 수 있다.']),
]
TROUBLESHOOTING = [
    {'keywords':['부화','사망','죽','리셋'], 'title':'부화 중 죽으면 어떻게 되나요?', 'check':'이 기준 코드에서는 귀환 후 시작된 부화는 캐릭터 사망·리셋으로 취소되지 않는다. 서버에 남아 있으면 5초 뒤 보상을 한 번 지급한다. 퇴장하면 세션이 제거되므로 재접속에 보상이나 진행을 저장하지 않는다.'},
    {'keywords':['안보','안 보여','없어','맵'], 'title':'맵·화면이 안 보임', 'check':'Server가 Script인지, Client가 LocalScript인지와 각 배치 경로를 확인한다. Play 후 Output의 첫 빨간 오류를 확인한다. 파일을 열기만 한 편집 화면에는 실행 중 생성되는 맵이 없다.'},
    {'keywords':['안집','안 집','e키','터치','획득'], 'title':'알을 집을 수 없음', 'check':'Config.Stage가 2 이상인지, 알에서 8스터드 이내인지, 이미 다른 알을 운반 중인지 확인한다. 서버가 10스터드 밖의 요청을 거부하는 것은 정상이다.'},
    {'keywords':['괴수','추격','따라'], 'title':'괴수가 따라오지 않음', 'check':'Config.Stage가 3 이상인지, 알을 들고 있는지, 안전지대 밖인지, 감지 반경 58 이내인지 확인한다. 현재 코드는 평지 직선 추격이며 장애물 우회 AI가 아니다.'},
    {'keywords':['부화','코인','보상','펫'], 'title':'부화·보상이 안 나옴', 'check':'Config.Stage가 4 이상인지, 운반한 채 초록 안전지대 중심에서 19스터드 이내로 돌아왔는지 확인한다. 귀환 후 서버 기준 5초가 지나야 지급한다.'},
    {'keywords':['강화','속도'], 'title':'강화가 안 됨', 'check':'Config.Stage가 5 이상인지, 파란 강화대 옆인지, 다음 강화 비용을 보유했는지, 이미 3회 강화했는지 확인한다.'},
    {'keywords':['저장','재접속','초기화'], 'title':'재접속하면 초기화됨', 'check':'현재 첫 버전은 서버 메모리만 사용한다. 퇴장·서버 종료 후 초기화는 명시된 범위이며 DataStore 검증이 완료됐다는 뜻이 아니다. 실제 저장 추가는 핵심 플레이를 확인한 뒤 별도로 구현한다.'},
]

def studio_document(stage=6):
    root=ET.Element('roblox',{'version':'4'})
    counter=0
    def item(parent, cls, name, source=None):
        nonlocal counter
        counter+=1
        node=ET.SubElement(parent,'Item',{'class':cls,'referent':f'RBX{counter}'})
        props=ET.SubElement(node,'Properties')
        ET.SubElement(props,'string',{'name':'Name'}).text=name
        if source is not None:ET.SubElement(props,'ProtectedString',{'name':'Source'}).text=source
        return node
    item(root,'Workspace','Workspace')
    rs=item(root,'ReplicatedStorage','ReplicatedStorage');shared=item(rs,'Folder','EggRescue')
    source=(KIT/'Config.luau').read_text(encoding='utf-8').replace('Stage = 6','Stage = '+str(stage))
    item(shared,'ModuleScript','Config',source)
    ss=item(root,'ServerScriptService','ServerScriptService');server=item(ss,'Folder','EggRescue')
    for name,cls in [('Core','ModuleScript'),('World','ModuleScript'),('Server.server','Script')]:
        item(server,cls,name.split('.')[0],(KIT/(name+'.luau')).read_text(encoding='utf-8'))
    starter=item(root,'StarterPlayer','StarterPlayer');scripts=item(starter,'StarterPlayerScripts','StarterPlayerScripts')
    item(scripts,'LocalScript','EggRescueClient',(KIT/'Client.client.luau').read_text(encoding='utf-8'))
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)

def project_data():
    verification=verification_status()
    proof=ROOT/verification.get('proof_image','evidence/egg-rescue-20261214/studio-goal-polished.png')
    proof_image='data:image/png;base64,'+base64.b64encode(proof.read_bytes()).decode() if verification['status'] in ('single_player_smoke_passed','multiplayer_smoke_passed') and proof.is_file() else ''
    return {'id':'egg-rescue','title':'숲 괴수에게서 알 구하기','subtitle':'알을 들고 도망쳐 부화시키는 작은 Roblox 게임',
            'language':'Luau','steps':STEPS,'sources':SOURCES,'troubleshooting':TROUBLESHOOTING,
            'files':{name:{'path':path,'code':(KIT/name).read_text(encoding='utf-8')} for name,path in FILES.items()},
            'studio_status':verification['status'],'verification':verification,'proof_image':proof_image,'scope':'알 3종 · 괴수 추격 · 펫 도감 · 온라인 수입 · 강화 · 수집 목표',
            'limits':['저장·거래·결제 없음','열린 평지의 직선 추격 · 장애물 우회 없음','수입·도감은 세션 안에서만 유지 · 오프라인 수입 없음'],
            'quality':quality_data(),
            'delivery':{'installers':{str(i):installer(KIT,i) for i in range(1,7)},
                        'diagnostics':diagnostics(),'guide':delivery_guide(),
                        'release_checks':[{'id':key,'title':title,'test':test} for key,title,test in RELEASE_CHECKS],
                        'bundle':base64.b64encode(bundle_bytes(KIT,FILES,SOURCES,studio_document,verification)).decode()},
            'packages':{str(i):base64.b64encode(studio_document(i)).decode() for i in range(1,7)}}

def write_packages():
    dest=KIT/'studio';dest.mkdir(exist_ok=True)
    for stage in range(1,7):(dest/f'EggRescue_Stage{stage}.rbxlx').write_bytes(studio_document(stage))
    install_dir=KIT/'installers';install_dir.mkdir(exist_ok=True)
    for stage in range(1,7):(install_dir/f'Install_Stage{stage}.luau').write_text(installer(KIT,stage),encoding='utf-8')
    (KIT/'Check_Installation.luau').write_text(diagnostics(),encoding='utf-8')
    (KIT/'BUILD_WITH_SERVICE.txt').write_text(delivery_guide(),encoding='utf-8')
    (KIT/'START_HERE.txt').write_text(delivery_guide(),encoding='utf-8')
    (KIT/'QUALITY_ROADMAP.txt').write_text(quality_guide(),encoding='utf-8')
    (ROOT/'data/build_project.json').write_text(json.dumps(project_data(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':write_packages()
