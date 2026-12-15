-- ServerScriptService/EggRescue/Server (Script)
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Config = require(RS:WaitForChild("EggRescue"):WaitForChild("Config"))
local Core = require(script.Parent:WaitForChild("Core"))
local World = require(script.Parent:WaitForChild("World"))
local world = World.create(Config)
local sessions = {}
local function alive(player)
    local c = player.Character
    local root = c and c:FindFirstChild("HumanoidRootPart")
    local hum = c and c:FindFirstChildOfClass("Humanoid")
    if root and hum and hum.Health > 0 then return root, hum end
    return nil, nil
end
local function safe(position)
    local d = position - world.safe.Position
    return Vector2.new(d.X, d.Z).Magnitude <= Config.SafeRadius
end
local function sync(player, message)
    local s = sessions[player]
    if not s then return end
    player:SetAttribute("RescuePhase", s.phase)
    player:SetAttribute("RescueCoins", s.coins)
    player:SetAttribute("RescuePets", s.pets)
    player:SetAttribute("RescueLevel", s.level)
    player:SetAttribute("RescueCost", Core.cost(s, Config))
    player:SetAttribute("RescueGoal", Config.SessionGoal)
    player:SetAttribute("RescueStage", Config.Stage)
    player:SetAttribute("RescueBank", s.bank)
    player:SetAttribute("RescueIncome", Core.incomeRate(s, Config))
    player:SetAttribute("RescueUnique", Core.unique(s))
    player:SetAttribute("RescueCollectionGoal", s.collectionGoalClaimed)
    for i, count in s.collection do player:SetAttribute("RescuePet" .. i, count) end
    player:SetAttribute("RescueHatchSeconds", s.deadline and math.max(0, math.ceil(s.deadline - os.clock())) or 0)
    if message then player:SetAttribute("RescueMessage", message) end
    local _, hum = alive(player)
    if hum then hum.WalkSpeed = Core.speed(s, Config) end
end
local function release(player)
    for _, egg in world.eggs do
        if egg.owner == player then
            egg.owner = nil
            egg.part.Transparency = 0
            egg.prompt.Enabled = Config.Stage >= 2
        end
    end
    local c = player.Character
    local carry = c and c:FindFirstChild("RescueCarriedEgg")
    if carry then carry:Destroy() end
end
local function fail(player)
    local s = sessions[player]
    if not s then return end
    local changed, message = Core.cancel(s)
    if changed then release(player); sync(player, message) end
end
for i, egg in world.eggs do
    egg.prompt.Triggered:Connect(function(player)
        local s = sessions[player]
        local root = alive(player)
        if Config.Stage < 2 or not s or not root or egg.owner or (root.Position - egg.part.Position).Magnitude > Config.PickupDistance then return end
        local ok, message = Core.pickup(s, i, Config)
        if ok then
            egg.owner = player
            egg.part.Transparency = 1
            egg.prompt.Enabled = false
            World.carried(player, egg.part.Color)
        end
        sync(player, message)
    end)
end
world.upgrade.Triggered:Connect(function(player)
    local s = sessions[player]
    local root = alive(player)
    if Config.Stage < 5 or not s or not root or (root.Position - world.gate.Position).Magnitude > Config.PickupDistance then return end
    local now = os.clock()
    if now - (s.lastRequest or -math.huge) < Config.RequestInterval then return end
    s.lastRequest = now
    local _, message = Core.upgrade(s, Config)
    sync(player, message)
end)
world.collect.Triggered:Connect(function(player)
    local s = sessions[player]
    local root = alive(player)
    if Config.Stage < 6 or not s or not root or (root.Position - world.bank.Position).Magnitude > Config.PickupDistance then return end
    local now = os.clock()
    if now - (s.lastCollect or -math.huge) < Config.RequestInterval then return end
    s.lastCollect = now
    local _, message = Core.collect(s, Config)
    sync(player, message)
end)
local function joined(player)
    if sessions[player] then return end
    sessions[player] = Core.new()
    player.RespawnLocation = world.spawn
    local function characterAdded(c)
        local hum = c:WaitForChild("Humanoid", 10)
        local root = c:WaitForChild("HumanoidRootPart", 10)
        if not hum or not root or not sessions[player] then return end
        if sessions[player].boundCharacter == c then return end
        sessions[player].boundCharacter = c
        fail(player)
        hum.Died:Connect(function() fail(player) end)
        if sessions[player].pets > 0 then World.pet(player, sessions[player].collection) end
        sync(player)
    end
    player.CharacterAdded:Connect(characterAdded)
    if player.Character then task.spawn(characterAdded, player.Character) end
    sync(player, "E키 또는 화면의 알 들기 버튼으로 알을 가져오세요. 초록색은 안전지대입니다.")
end
Players.PlayerAdded:Connect(joined)
Players.PlayerRemoving:Connect(function(player) release(player); sessions[player] = nil end)
for _, player in Players:GetPlayers() do joined(player) end
local elapsed = 0
RunService.Heartbeat:Connect(function(dt)
    elapsed += dt
    if elapsed < 0.1 then return end
    local step = math.min(elapsed, 0.25)
    elapsed = 0
    local now = os.clock()
    local target = nil
    local nearest = Config.DetectRadius
    local monsterPosition = world.monster:GetPivot().Position
    for player, s in sessions do
        if Config.Stage >= 6 and Core.accrue(s, now, Config) then sync(player) end
        local root = alive(player)
        if s.phase == "carrying" and root then
            if safe(root.Position) then
                if Config.Stage >= 4 then
                    local ok, message = Core.deliver(s, now, Config)
                    if ok then release(player); sync(player, message) end
                else
                    Core.cancel(s); release(player); sync(player, "귀환 성공! 다음 단계에서 부화를 추가합니다.")
                end
            elseif Config.Stage >= 3 then
                local distance = (root.Position - monsterPosition).Magnitude
                if distance <= Config.CatchRadius then
                    fail(player)
                    player.Character:PivotTo(CFrame.new(0, 4, 28))
                elseif distance < nearest then nearest = distance; target = root end
            end
        elseif s.phase == "hatching" then
            local ok, message = Core.hatch(s, now, Config)
            if ok then
                World.pet(player, s.collection)
                if s.pets >= Config.SessionGoal then message ..= " · 목표 달성! 계속 수집하거나 강화해 보세요." end
            end
            sync(player, message)
        end
    end
    local goal = Config.Stage >= 3 and target and target.Position or world.home
    local delta = Vector3.new(goal.X - monsterPosition.X, 0, goal.Z - monsterPosition.Z)
    if delta.Magnitude > 0.2 then
        local pos = monsterPosition + delta.Unit * math.min(Config.MonsterSpeed * step, delta.Magnitude)
        -- Creature faces its positive local Z; rotate that side toward its target.
        world.monster:PivotTo(CFrame.lookAt(pos, pos - delta.Unit))
    end
end)
print("[EggRescue] collection edition ready; session-memory only; verify this version in Studio")
