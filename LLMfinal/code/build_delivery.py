"""Studio delivery from the exact reviewed Luau sources, never model-generated installers."""
import io
import json
import zipfile
from build_quality import quality_guide


def lua_string(text):
    """A collision-free Luau long string, retaining leading newlines exactly."""
    level = 0
    while ']' + '=' * level + ']' in text:
        level += 1
    # The first newline of a long string is discarded by Lua; add our own.
    return '[' + '=' * level + '[\n' + text + ']' + '=' * level + ']'


def source_files(kit, stage):
    if type(stage) is not int or not 1 <= stage <= 6:
        raise ValueError('stage must be 1..6')
    names = ('Config.luau', 'Core.luau', 'World.luau', 'Server.server.luau', 'Client.client.luau')
    return {name: (kit / name).read_text(encoding='utf-8').replace('Stage = 6', f'Stage = {stage}') for name in names}


def installer(kit, stage):
    files = source_files(kit, stage)
    header = '''-- BUILD MATE: paste into STUDIO COMMAND BAR while NOT playing.
-- Creates only EggRescue scripts. Never overwrites existing game code.
do
local RunService = game:GetService("RunService")
assert(not RunService:IsRunning(), "Stop Play before installing. Nothing was changed.")
local rs = game:GetService("ReplicatedStorage")
local ss = game:GetService("ServerScriptService")
local starter = game:GetService("StarterPlayer"):FindFirstChild("StarterPlayerScripts")
assert(starter, "StarterPlayerScripts is missing. Open a fresh Baseplate.")
assert(not rs:FindFirstChild("EggRescue") and not ss:FindFirstChild("EggRescue") and not starter:FindFirstChild("EggRescueClient"),
    "EggRescue already exists. Save it, then change Config.Stage manually, or use a NEW Baseplate. No overwrite performed.")
assert(not workspace:FindFirstChild("EggRescueWorld"), "Runtime world exists. Stop Play or use a NEW Baseplate.")
local created = {}
local function make(className, name, parent, source)
    local object = Instance.new(className)
    table.insert(created, object)
    object.Name = name
    if source then object.Source = source end
    if parent then object.Parent = parent end
    return object
end
local ok, problem = pcall(function()
    -- Assemble off-tree. Source-write errors cannot leave half an installed game.
    local shared = make("Folder", "EggRescue")
    local server = make("Folder", "EggRescue")
'''
    lines = [header]
    for cls, name, parent, filename in (
        ('ModuleScript', 'Config', 'shared', 'Config.luau'),
        ('ModuleScript', 'Core', 'server', 'Core.luau'),
        ('ModuleScript', 'World', 'server', 'World.luau'),
        ('Script', 'Server', 'server', 'Server.server.luau'),
    ):
        lines.append(f'    make("{cls}", "{name}", {parent}, {lua_string(files[filename])})\n')
    lines.append(f'    local client = make("LocalScript", "EggRescueClient", nil, {lua_string(files["Client.client.luau"])})\n')
    lines.append(f'''    shared:SetAttribute("BuildMateStage", {stage})
    shared:SetAttribute("BuildMateDelivery", "0.9.7")
    shared.Parent = rs
    server.Parent = ss
    client.Parent = starter
end)
if not ok then
    for i = #created, 1, -1 do created[i]:Destroy() end
    error("Installation cancelled; newly created objects removed: " .. tostring(problem))
end
print("[BUILD MATE] INSTALLED stage {stage}/6: 3 ModuleScripts + 1 Script + 1 LocalScript. Save the place, then press Play.")
end
''')
    return ''.join(lines)


def diagnostics():
    return '''-- READ-ONLY Studio Command Bar check; does not change the place.
do
assert(not game:GetService("RunService"):IsRunning(), "Stop Play and run this in the edit-mode Command Bar.")
local checks = {
    {"ReplicatedStorage", "EggRescue", "Config", "ModuleScript"},
    {"ServerScriptService", "EggRescue", "Core", "ModuleScript"},
    {"ServerScriptService", "EggRescue", "World", "ModuleScript"},
    {"ServerScriptService", "EggRescue", "Server", "Script"},
    {"StarterPlayer", "StarterPlayerScripts", "EggRescueClient", "LocalScript"},
}
local passed = 0
for _, row in checks do
    local parent = game:GetService(row[1]):FindFirstChild(row[2])
    local object = parent and parent:FindFirstChild(row[3])
    local path = row[1] .. "/" .. row[2] .. "/" .. row[3]
    if object and object.ClassName == row[4] and #object.Source > 0 then
        passed += 1
        print("[BM-CHECK] OK " .. path .. " (" .. row[4] .. ")")
        if row[3] == "Config" then
            print("[BM-CHECK] Stage=" .. (string.match(object.Source, "Stage%s*=%s*(%d+)") or "unknown"))
        end
    else
        warn("[BM-CHECK] MISSING/WRONG TYPE/EMPTY: " .. path .. " expected " .. row[4])
    end
end
print("[BM-CHECK] Structure " .. passed .. "/5. This checks installation only, NOT gameplay or multiplayer.")
end
'''


RELEASE_CHECKS = [
    ('install', '설치', '다섯 파일의 경로·Script 종류가 맞고 첫 빨간 오류가 없다.'),
    ('pickup', '획득', '빈손으로 가까이 가면 알 하나만 집을 수 있다.'),
    ('chase', '추격', '알 운반 중 괴수가 접근하고 빈손·안전지대에서는 잡지 않는다.'),
    ('retry', '재도전', '잡히면 알만 잃고 다시 알을 집어 귀환할 수 있다.'),
    ('hatch', '부화', '귀환 후 5초가 지나 펫과 보상이 정확히 한 번 증가한다.'),
    ('upgrade', '강화', '충분한 코인만 차감하고 잔액 부족·3회 상한에서는 차감하지 않는다.'),
    ('goal', '완주', '펫 3마리 이후 3종·속도 3강 목표로 이어지고 목표 보상을 한 번만 받는다.'),
    ('lifecycle', '캐릭터', '운반 중 리셋은 알을 반환하고, 부화 중 리셋은 보상을 중복 지급하지 않는다.'),
    ('multiplayer', '2인', '같은 알은 한 명만 획득하며 서로의 펫·코인이 섞이지 않는다.'),
    ('touch', '터치', '모바일 에뮬레이터에서 이동·알 획득·강화와 HUD를 확인한다.'),
    ('reopen', '저장·재실행', '편집 프로젝트를 파일로 저장하고 다시 열어 Play할 수 있다.'),
    ('disclosure', '제출', '세션 초기화·저장 미구현 등 범위와 남은 결함을 결과물에 적는다.'),
]


def delivery_guide():
    return '''EGG RESCUE · BUILD MATE로 끝까지 만들기

완성 목표
숲에서 알 획득 → 괴수 추격 → 안전 귀환 → 5초 부화 → 펫·코인 → 속도 강화.
펫 3마리를 모으면 첫 목표 달성. 한 맵에서 반복 플레이하는 독립 게임이다.
6단계에서는 3종 도감·펫 수입·수집 목표가 이어진다. 노란 수입대에서 수입을 회수한다.
3종 발견과 속도 3강을 모두 달성하면 목표 보상 100코인을 한 번 받는다.
원작 Steal An Egg 전체 복제·운영 수준 완성을 뜻하지 않는다.
게임 실행 언어는 전부 Luau. Python은 웹 서비스에만 사용한다.

A. 가장 빠른 실행
1. Studio에서 studio/EggRescue_Stage6.rbxlx를 연다.
2. Play → WASD로 이동 → 알 앞에서 E키를 누른 채 기다린다.
3. 초록 원 안으로 돌아온다. 5초 후 부화하고 코인을 받는다.
4. 파란 강화대에서 E. 펫 3마리를 모은다.
5. Stop 후 편집 프로젝트를 .rbxl 또는 .rbxlx로 저장한다.
   Play 도중의 코인·펫은 저장되지 않는다. 프로젝트 저장과 게임 진행 저장은 다르다.

B. 빈 프로젝트부터 서비스로 설치
1. 기존 프로젝트를 먼저 저장하고 새 Baseplate를 연다. Play 중이면 Stop.
2. Studio의 Script 탭 또는 창(Window) → Script 메뉴에서 Command Bar(명령 모음)를 연다.
   메뉴 배치는 Studio 버전에 따라 다르다. Output(출력)도 함께 연다.
3. 서비스 만들기에서 1단계 선택 → 설치 코드 복사.
4. CMD/PowerShell이나 일반 Script 편집기가 아닌 Studio Command Bar에 전체 붙여넣고 실행.
5. Output의 [BUILD MATE] INSTALLED를 확인한다. 기존 EggRescue가 있으면 덮어쓰지 않고 중단한다.
6. Play로 1단계 확인. Stop 후 ReplicatedStorage/EggRescue/Config의 Stage를 2로 바꾼다.
7. 3→4→5→6도 같은 파일에서 Stage 숫자만 올린다. 설치 코드를 다시 실행할 필요가 없다.
8. Source 쓰기 권한 오류가 나면 권한을 낮추거나 우회하지 말고 A의 Studio 파일을 연다.
설치 코드는 다섯 Luau 파일을 정확한 객체에 넣는 도구다. 다운로드·외부 명령 실행은 하지 않는다.

C. AI로 변경하기
1. 작업 전 Studio 파일을 다른 이름으로 저장해 백업한다.
2. 현재 단계의 '코드 포함 AI 작업 자료' TXT를 Codex 같은 에이전트에게 전달한다.
3. 현재 수정본이 있다면 TXT의 기준 코드 대신 실제 파일을 함께 전달한다.
4. 바꿀 기능은 하나씩 요청한다. 에이전트가 내놓은 코드를 지정된 Script 전체에 적용한다.
5. Play → 수동 검사 → 실패하면 첫 Output 오류와 재현 순서를 서비스 상담에 넣는다.
6. 상담 답변은 실행 결과가 아니다. 기준 코드의 기존 검증이 수정본까지 보장하지 않는다.

D. 2인·터치·제출
1. Studio 테스트 메뉴의 Server & Clients에서 클라이언트 2개로 시작한다.
2. 같은 알 동시 획득, 다른 알 각자 귀환, 보상 분리, 운반자 퇴장 후 알 복구를 확인한다.
3. Device Emulator에서 작은 화면과 터치 상호작용을 별도로 확인한다.
4. 서비스의 완성 점검을 실제 확인한 항목만 체크하고 제작 기록을 JSON으로 저장한다.
5. Stop 후 프로젝트 저장. 지인 테스트가 필요하면 File > Publish로 본인 계정에 저장하고
   Creator Dashboard에서 접근 권한을 확인한다. 웹 서비스는 자동으로 계정 로그인·공개하지 않는다.
6. 공개 조건은 변경될 수 있으므로 OFFICIAL_SOURCES.json의 공식 게시 안내를 확인한다.

현재 포함하지 않은 기능
영속 저장, 거래, 결제, 원작 자산, 장애물 우회 AI, 원작의 모든 시스템.
퇴장하면 진행 초기화. 종류별 한 마리씩 최대 세 마리를 표시하고 도감 수량은 누적한다.
펫 수입은 6단계의 온라인 서버 시간에만 적립한다. 오프라인 수입은 없다.
기본 6단계 다음의 완성도 개발 과정에서 저장·맵·연출·모바일·밸런스·출시를 확장한다.
검증 기록은 SOURCE_MANIFEST.json의 범위를 확인한다. 사용자 체크와 실제 실행 증거는 별개다.
'''


def bundle_bytes(kit, files, sources, document, verification):
    buffer = io.BytesIO()
    entries = {name: (kit / name).read_bytes() for name in files}
    # Optional modules are shipped separately and never injected into verified Stage1-6.
    for optional in (kit / 'extensions').rglob('*'):
        if optional.is_file() and optional.suffix in ('.luau','.md'):
            entries[optional.relative_to(kit).as_posix()] = optional.read_bytes()
    entries['START_HERE.txt'] = delivery_guide().encode('utf-8')
    entries['QUALITY_ROADMAP.txt'] = quality_guide().encode('utf-8')
    entries['Check_Installation.luau'] = diagnostics().encode('utf-8')
    entries['OFFICIAL_SOURCES.json'] = json.dumps(sources, ensure_ascii=False, indent=2).encode('utf-8')
    for stage in range(1, 7):
        entries[f'studio/EggRescue_Stage{stage}.rbxlx'] = document(stage)
        entries[f'installers/Install_Stage{stage}.luau'] = installer(kit, stage).encode('utf-8')
    import hashlib
    entries['SOURCE_MANIFEST.json'] = json.dumps({
        'version': '0.9.7', 'verification': verification,
        'files': {name: hashlib.sha256(data).hexdigest() for name, data in entries.items()},
        'installer_validation': 'see service test logs; Studio installation execution tracked separately',
    }, ensure_ascii=False, indent=2).encode('utf-8')
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in entries.items():
            info = zipfile.ZipInfo('EggRescue/' + name, (2026, 12, 14, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return buffer.getvalue()
