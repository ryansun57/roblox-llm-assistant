"""Record observed Studio results only after checking actual runtime markers."""
from pathlib import Path
import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET

E = Path(__file__).resolve().parent
ROOT = E.parents[1]
LOGS = Path(os.environ['LOCALAPPDATA']) / 'Roblox/logs'
SERVER = '0.750.0.7502041_20261214T165501Z_Studio_CD587_last.log'
CLIENTS = ['0.750.0.7502041_20261214T165507Z_Studio_7F8CE_last.log',
           '0.750.0.7502041_20261214T165508Z_Studio_ED611_last.log']
TOUCH = '0.750.0.7502041_20261214T164157Z_Studio_697E8_last.log'
BANK = '0.750.0.7502041_20261214T161804Z_Studio_C8911_last.log'

def actual(name, marker):
    lines=(LOGS/name).read_text(encoding='utf-8',errors='replace').splitlines()
    return [s for s in lines if re.search(r'\[FLog::Creator(?:Output|Warning)\] \['+marker+r'\]',s)]

multi=actual(SERVER,'BM-MULTI-COLLECTION')
assert any('COMPLETE exclusive pickup' in s for s in multi), 'Final two-client run has not completed'
assert not any('FAIL' in s for s in multi)
touch=actual(TOUCH,'BM-TOUCH')
assert any('PASS native on-screen pickup reached server' in s for s in touch)
assert any('observed coins=30' in s for s in touch)
assert any('observed coins=10' in s for s in touch)
assert any('observed upgrade level=1' in s for s in touch)
assert any('PASS on-screen jump' in s for s in touch)
bank=actual(BANK,'BM-BANK')
assert any('COMPLETE online bank reaches and remains capped at 500' in s for s in bank)

names=('Config.luau','Core.luau','World.luau','Server.server.luau','Client.client.luau')
sources={n:(ROOT/'game-kit/egg-rescue'/n).read_text(encoding='utf-8') for n in names}
for fixture in ('EggRescue_MultiplayerFinal.rbxlx','EggRescue_TouchFinal.rbxlx'):
    payloads=[s.text for s in ET.parse(E/fixture).findall('.//ProtectedString')]
    for name,source in sources.items():
        assert source in payloads, (fixture,name,'differs from tested source')

blocks=['Final desktop two-client run: '+SERVER, *multi]
for name in CLIENTS: blocks.extend(['\nClient: '+name,*actual(name,'BM-MULTI-COLLECTION')])
blocks.extend(['\nTouch simulator: '+TOUCH,*touch,'\nBank: '+BANK,*bank])
(E/'multiplayer-touch-runtime.txt').write_text('\n'.join(blocks)+'\n',encoding='utf-8')
old=ROOT/'data/build_verification.json'
backup=E/'verification-before-mobile.json'
if not backup.exists(): backup.write_bytes(old.read_bytes())
data={
 'status':'multiplayer_smoke_passed',
 'summary':'Studio 2인 소유권·보상·도감·수입 분리 및 iPhone XR 터치 시뮬레이터 확인',
 'tested_date':'2026-12-15',
 'method':'Actual Studio server plus two Play clients, normal Humanoid movement and ProximityPrompt hold input. iPhone XR Device Simulator: native pointer-to-touch taps/drags; official VirtualInput mouse hold for egg pickup. Movement helper and observation-only camera changes; no rewards, ownership or phase edits.',
 'checks':['기존 1인 수집·부화·3종 도감·목표 보상 검사 보존',
 '2인 같은 알 동시 획득: 정확히 한 명만 운반',
 '각자 펫·도감·20/30코인 보상 분리',
 '종류별 수입 +1/+2와 은행 분리',
 '각자의 수입 회수가 상대방 코인을 변경하지 않음',
 '은행 500 도달 후 12초 이상 상한 유지',
 'iPhone XR 가로·세로 HUD, 도감 열기·닫기, HUD 접기·펼치기',
 '터치 조이스틱 입력·이동 반응과 점프',
 '에뮬레이터 화면 알 버튼 0.8초 입력→획득·귀환·부화',
 '화면 회수 버튼: 20→30코인; 강화 버튼: 30→10코인·1강'],
 'pending':['실제 휴대폰·여러 기기 및 동시 멀티터치','캐릭터 리셋·퇴장·재접속 전체 시나리오','2인 터치 조작 동시 사용'],
 'evidence':'evidence/egg-rescue-20261214/multiplayer-touch-runtime.txt',
 'proof_image':'evidence/egg-rescue-20261214/multiplayer-final-verified.png',
 'source_sha256':{n:hashlib.sha256((ROOT/'game-kit/egg-rescue'/n).read_bytes()).hexdigest() for n in names}}
old.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Recorded source-matched actual Studio results')
