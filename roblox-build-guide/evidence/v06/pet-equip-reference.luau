-- ServerScriptService/PetEquipServer (Script)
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
end)