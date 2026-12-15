"""Validate actual Studio markers and extend verification for unchanged game sources."""
from pathlib import Path
import hashlib, json, os, re
import xml.etree.ElementTree as ET
E=Path(__file__).resolve().parent
ROOT=E.parents[1]
LOGS=Path(os.environ['LOCALAPPDATA'])/'Roblox/logs'
data=json.loads((ROOT/'data/build_verification.json').read_text(encoding='utf-8'))
hashes={n:hashlib.sha256((ROOT/'game-kit/egg-rescue'/n).read_bytes()).hexdigest() for n in data['source_sha256']}
assert hashes==data['source_sha256'], 'Gameplay changed since previous verification'
for fixture in ('EggRescue_ResilienceTest.rbxlx','EggRescue_RejoinFresh.rbxlx'):
    payloads=[p.text for p in ET.parse(E/fixture).findall('.//ProtectedString')]
    for n in hashes: assert (ROOT/'game-kit/egg-rescue'/n).read_text(encoding='utf-8') in payloads
text=(E/'reset-leave-runtime.txt').read_text(encoding='utf-8')
for marker in ('PASS native idle reset','PASS carrying death','PASS hatching death',
               'PASS repeated resets','PASS actual PlayerRemoving',
               'PASS released egg reclaimed','COMPLETE fresh mid-session join'):
    assert marker in text, marker
fresh=[]
for p in sorted(LOGS.glob('*Studio*last.log'),key=lambda p:p.stat().st_ctime,reverse=True)[:8]:
    with p.open(encoding='utf-8',errors='replace') as f:
        for line in f:
            if re.search(r'\[FLog::CreatorOutput\] \[BM-REJOIN\] COMPLETE ',line):fresh.append((p.name,line.rstrip()))
assert any('userId=-2 ' in line for _,line in fresh), 'Same simulated identity has not rejoined a new server'
assert all('2b066942-c38f-48af-9499-f442fd574146' not in line for _,line in fresh)
(E/'rejoin-runtime.txt').write_text('\n'.join(name+'\n'+line for name,line in fresh)+'\n',encoding='utf-8')
backup=E/'verification-before-reset.json'
if not backup.exists():backup.write_bytes((ROOT/'data/build_verification.json').read_bytes())
data['summary']='Studio 2인·터치 시뮬레이터·캐릭터 리셋·퇴장 정리 및 새 서버 초기화 확인'
data['checks'] += ['메뉴 리셋 후 펫·도감·강화·은행 유지',
                  '운반 중 사망: 알 반납·기존 진행 유지·추가 보상 없음',
                  '부화 중 사망: 부화 보상 1회·리스폰 후 펫 모형 복원',
                  '추가 2회 리셋 후 보상·펫 모형 중복 없음·HUD 유지',
                  '운반 중 실제 퇴장: 알 소유권 해제·남은 플레이어가 회수 후 정상 보상',
                  '같은 서버의 신규 플레이어: 코인·펫·강화·은행 초기 상태',
                  '같은 테스트 UserId(-2)가 새 서버에 접속: 세션 진행 초기화']
data['checks']=list(dict.fromkeys(data['checks']))
data['pending']=['실제 휴대폰·여러 기기 및 동시 멀티터치','2인 터치 조작 동시 사용',
                 '게시된 서버의 동일 계정 재접속 및 실제 네트워크 단절',
                 '같은 로컬 서버의 동일 UserId 재접속(추가 클라이언트는 새 ID로 생성됨)']
data['evidence']='evidence/egg-rescue-20261214/RESET_LEAVE_RESULT.md'
data['evidence_files']=['evidence/egg-rescue-20261214/'+n for n in
    ('multiplayer-touch-runtime.txt','reset-leave-runtime.txt','rejoin-runtime.txt')]
data['method'] += ' Reset extension: one native Roblox menu reset, four server-driven Humanoid deaths, actual client Kick/PlayerRemoving, native Add Player for fresh client, new-server session with same simulated UserId. Initial manual-reset timeout is retained; resumed checks do not edit progression.'
(ROOT/'data/build_verification.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Recorded reset/leave/new-server results for identical source hashes')
