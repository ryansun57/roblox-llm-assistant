-- ServerScriptService/PetEquipServer (Script)
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local remote = Instance.new("RemoteEvent")
remote.Name = "EquipPetRequest"
remote.Parent = ReplicatedStorage

-- 서버 테이블 생성
local petDatabase = {}
local lastRequest = {}

-- 서버 메모리 소유권 및 장착 상태만 관리
local function setup(player)
    local petId = tostring(player.UserId) .. ":starter"
    petDatabase[player] = {owned = {[petId] = true}}
end

Players.PlayerAdded:Connect(setup)
for _, player in Players:GetPlayers() do setup(player) end

Players.PlayerRemoving:Connect(function(player)
    petDatabase[player] = nil
    lastRequest[player] = nil
end)

remote.OnServerEvent:Connect(function(player, petId)
    if typeof(petId) ~= "string" or #petId > 80 then return end
    local profile = petDatabase[player]
    if not profile or not profile.owned[petId] then return end
    local now = os.clock()
    if now - (lastRequest[player] or -math.huge) < 0.3 then return end
    lastRequest[player] = now
    profile.equipped = petId
    player:SetAttribute("EquippedPetId", petId)
end)
