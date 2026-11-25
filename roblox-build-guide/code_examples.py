"""Authored minimal reference examples, not original game source or Studio execution evidence."""
PET_EQUIP = '''-- ServerScriptService/PetEquipServer (Script)
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local remote = Instance.new("RemoteEvent")
remote.Name = "EquipPetRequest"
remote.Parent = ReplicatedStorage
local profiles = {}
local lastRequest = {}
local function setup(player)
    local petId = tostring(player.UserId) .. ":starter"
    profiles[player] = {owned = {[petId] = true}}
end
Players.PlayerAdded:Connect(setup)
for _, player in Players:GetPlayers() do setup(player) end
Players.PlayerRemoving:Connect(function(player)
    profiles[player] = nil
    lastRequest[player] = nil
end)
remote.OnServerEvent:Connect(function(player, petId)
    if typeof(petId) ~= "string" or #petId > 80 then return end
    local profile = profiles[player]
    if not profile or not profile.owned[petId] then return end
    local now = os.clock()
    if now - (lastRequest[player] or -math.huge) < 0.3 then return end
    lastRequest[player] = now
    profile.equipped = petId
    player:SetAttribute("EquippedPetId", petId)
end)'''

BM_PAIRS={
 'pets':['펫 외형 꾸미기 패스','집·펫 이름표 꾸미기 패스'],
 'base':['기지 테마 패스','운반 이펙트 패스'],
 'rpg':['무기 외형 패스','캐릭터 표현 패스'],
 'round':['대기 공간 장식 패스','승리 표현 패스'],
 'survival':['캠프 테마 패스','도구 외형 패스'],
 'fishing':['낚싯대 외형 패스','선박 장식 패스'],
 'farming':['농장 테마 패스','농기구 외형 패스'],
 'tower':['유닛 외형 패스','배치 효과 패스'],
 'shooter':['무기 외형 패스','승리 표현 패스'],
 'obby':['이동 궤적 패스','완주 표현 패스'],
}

def pet_equip_answer():
    return '''## 펫 소유권·장착 기본 코드
모델 초안에서 요청 범위나 서버/클라이언트 오류를 발견해, 사전 작성한 최소 예제를 제공합니다. 새 Baseplate의 ServerScriptService에 PetEquipServer라는 Script 하나를 만들고 넣으세요. 같은 이름의 이전 테스트 Script는 중복 실행하지 마세요.
이 예제는 서버 메모리의 기본 펫 소유권과 장착 Attribute만 다룹니다. 펫 외형·전투·재접속 저장은 포함하지 않습니다.

```luau
'''+PET_EQUIP+'''
```

## 클라이언트에서 요청해 보기
Play 테스트의 클라이언트 Command Bar에서 실행하거나, StarterPlayerScripts의 임시 LocalScript에 다음을 넣으세요. 서버 Script 안에서 LocalPlayer나 FireServer를 사용하면 안 됩니다.

```luau
local player = game:GetService("Players").LocalPlayer
local remote = game:GetService("ReplicatedStorage"):WaitForChild("EquipPetRequest")
remote:FireServer(tostring(player.UserId) .. ":starter")
```

1. 본인 id:starter를 요청하면 서버의 Player.EquippedPetId Attribute에 같은 값이 생겨야 합니다.
2. 다른 플레이어의 id:starter나 숫자를 요청하면 장착 값이 바뀌지 않아야 합니다. 요청 간격이 0.3초 미만이면 무시합니다.
Studio 실제 실행은 별도 확인이 필요합니다. 이 최소 예제를 확장할 때 소유권·타입·요청 간격 검사를 유지하세요.'''

def pet_equip_test_instructions():
    heading='## 클라이언트에서 요청해 보기'
    return heading+pet_equip_answer().split(heading,1)[1]
