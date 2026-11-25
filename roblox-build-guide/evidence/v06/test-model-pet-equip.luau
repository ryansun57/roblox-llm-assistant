local function signal()
 local s={callbacks={}}
 function s:Connect(fn) table.insert(self.callbacks,fn) end
 function s:Fire(...) for _,fn in self.callbacks do fn(...) end end
 return s
end
local function player(id)
 local p={UserId=id,attributes={},writes=0}
 function p:SetAttribute(key,value) self.attributes[key]=value;self.writes+=1 end
 return p
end
local p1,p2=player(101),player(202)
local Players={PlayerAdded=signal(),PlayerRemoving=signal()}
function Players:GetPlayers() return {p1,p2} end
local storage={}
local game={}
function game:GetService(name) if name=="Players" then return Players elseif name=="ReplicatedStorage" then return storage end error(name) end
local remoteMock
local Instance={new=function(name) assert(name=="RemoteEvent");remoteMock={OnServerEvent=signal()};return remoteMock end}
local clock=100
local os={clock=function()return clock end}
local function runServer()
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

end
runServer()
local function request(p,id) remoteMock.OnServerEvent:Fire(p,id) end
request(p1,"101:starter")
assert(p1.attributes.EquippedPetId=="101:starter","own pet accepted")
local count=p1.writes
request(p1,"202:starter")
assert(p1.writes==count,"other player's pet rejected")
request(p1,42)
assert(p1.writes==count,"invalid type rejected")
request(p1,string.rep("x",81))
assert(p1.writes==count,"long input rejected")
request(p1,"101:starter")
assert(p1.writes==count,"burst request rejected")
clock+=0.31
request(p1,"101:starter")
assert(p1.writes==count+1,"valid request accepted after cooldown")
Players.PlayerRemoving:Fire(p1)
clock+=1
request(p1,"101:starter")
assert(p1.writes==count+1,"removed profile rejected")
local p3=player(303)
Players.PlayerAdded:Fire(p3)
request(p3,"303:starter")
assert(p3.attributes.EquippedPetId=="303:starter","new player granted default own pet")
print("PASS: 8 ownership/type/cooldown/lifecycle checks using mocked Roblox services; not Studio execution")
