-- BUILD MATE: paste into STUDIO COMMAND BAR while NOT playing.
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
    make("ModuleScript", "Config", shared, [[
-- ReplicatedStorage/EggRescue/Config (ModuleScript)
-- Original teaching prototype; not source code from Steal An Egg.
return {
    Stage = 4, -- 1:map 2:carry 3:monster 4:hatch 5:upgrade 6:release
    WalkSpeed = 18, CarrySpeed = 15, MonsterSpeed = 13,
    DetectRadius = 58, CatchRadius = 4, SafeRadius = 19,
    PickupDistance = 10, HatchSeconds = 5, RequestInterval = 0.4,
    UpgradeBaseCost = 20, UpgradeLimit = 3, UpgradeSpeed = 2,
    SessionGoal = 3,
    IncomeInterval = 10, BankCapacity = 500, CollectionGoalReward = 100,
    Eggs = {
        {Name = "숲의 알", Reward = 20, Income = 1, Pet = "숲 친구", X = -24, Z = -65},
        {Name = "하늘 알", Reward = 30, Income = 2, Pet = "하늘 친구", X = 0, Z = -85},
        {Name = "황금 알", Reward = 50, Income = 4, Pet = "황금 친구", X = 25, Z = -105},
    },
}
]])
    make("ModuleScript", "Core", server, [[
-- ServerScriptService/EggRescue/Core (ModuleScript)
-- Pure state transitions: no Roblox service dependency; independently testable.
local Core = {}
function Core.new()
    return {phase = "idle", coins = 0, pets = 0, level = 0, egg = nil, deadline = nil,
        collection = {0, 0, 0}, bank = 0, lastIncome = nil, collectionGoalClaimed = false}
end
function Core.pickup(s, eggId, config)
    if s.phase ~= "idle" or type(eggId) ~= "number" or not config.Eggs[eggId] then
        return false, "먼저 현재 알을 안전지대로 가져가세요."
    end
    s.phase = "carrying"
    s.egg = eggId
    return true, "알을 획득했어요! 초록 안전지대로 돌아가세요."
end
function Core.deliver(s, now, config)
    if s.phase ~= "carrying" then return false end
    s.phase = "hatching"
    s.deadline = now + config.HatchSeconds
    return true, "무사히 귀환했어요! 부화 중입니다."
end
function Core.hatch(s, now, config)
    if s.phase ~= "hatching" or now < s.deadline then return false end
    local egg = config.Eggs[s.egg]
    s.collection[s.egg] += 1
    s.phase = "idle"
    s.egg = nil
    s.deadline = nil
    s.coins += egg.Reward
    s.pets += 1
    return true, egg.Pet .. " 부화! +" .. egg.Reward .. " 코인"
end
function Core.unique(s)
    local count = 0
    for _, amount in s.collection do if amount > 0 then count += 1 end end
    return count
end
function Core.incomeRate(s, config)
    local total = 0
    for i, amount in s.collection do total += amount * (config.Eggs[i].Income or 0) end
    return total
end
function Core.accrue(s, now, config)
    -- Online server time only: no client clock, no offline-income claim.
    if s.lastIncome == nil then s.lastIncome = now; return false end
    local ticks = math.floor((now - s.lastIncome) / config.IncomeInterval)
    if ticks <= 0 then return false end
    s.lastIncome += ticks * config.IncomeInterval
    local before = s.bank
    s.bank = math.min(config.BankCapacity, s.bank + ticks * Core.incomeRate(s, config))
    return s.bank ~= before
end
function Core.collect(s, config)
    local paid = s.bank
    s.coins += paid
    s.bank = 0
    local bonus = 0
    if not s.collectionGoalClaimed and Core.unique(s) == #config.Eggs and s.level >= config.UpgradeLimit then
        s.collectionGoalClaimed = true
        bonus = config.CollectionGoalReward
        s.coins += bonus
    end
    if paid == 0 and bonus == 0 then return false, "아직 수입이 없어요. 펫을 모으고 잠시 후 다시 오세요." end
    return true, "펫 수입 +" .. paid .. " 코인" .. (bonus > 0 and " · 수집·강화 목표 보상 +" .. bonus or "")
end
function Core.cancel(s)
    if s.phase ~= "carrying" then return false end
    s.phase = "idle"
    s.egg = nil
    return true, "알을 놓쳤어요. 얻은 펫과 코인은 유지돼요. 다시 도전하세요!"
end
function Core.cost(s, config) return config.UpgradeBaseCost * (s.level + 1) end
function Core.upgrade(s, config)
    if s.level >= config.UpgradeLimit then return false, "최대 강화에 도달했어요." end
    local cost = Core.cost(s, config)
    if s.coins < cost then return false, "강화 코인이 부족해요." end
    s.coins -= cost
    s.level += 1
    return true, "이동 속도를 강화했어요!"
end
function Core.speed(s, config)
    return (s.phase == "carrying" and config.CarrySpeed or config.WalkSpeed) + s.level * config.UpgradeSpeed
end
return Core
]])
    make("ModuleScript", "World", server, [[
-- ServerScriptService/EggRescue/World (ModuleScript)
local World = {}
local function part(parent, name, size, position, color)
    local p = Instance.new("Part")
    p.Name = name
    p.Size = size
    p.Position = position
    p.Anchored = true
    p.Color = color
    p.TopSurface = Enum.SurfaceType.Smooth
    p.BottomSurface = Enum.SurfaceType.Smooth
    p.Parent = parent
    return p
end
local function label(parent, text, height)
    local gui = Instance.new("BillboardGui")
    gui.Size = UDim2.fromOffset(240, 65)
    gui.StudsOffset = Vector3.new(0, height or 4, 0)
    gui.AlwaysOnTop = true
    gui.MaxDistance = 65
    gui.Parent = parent
    local t = Instance.new("TextLabel")
    t.Size = UDim2.fromScale(1, 1)
    t.BackgroundTransparency = 1
    t.TextColor3 = Color3.new(1, 1, 1)
    t.TextStrokeTransparency = 0.3
    t.Font = Enum.Font.GothamBold
    t.TextSize = 19
    t.TextWrapped = true
    t.Text = text
    t.Parent = gui
end
function World.create(config)
    assert(not workspace:FindFirstChild("EggRescueWorld"), "EggRescueWorld already exists: use only one server Script")
    local root = Instance.new("Folder")
    root.Name = "EggRescueWorld"
    root.Parent = workspace
    local ground = part(root, "Ground", Vector3.new(180, 2, 190), Vector3.new(0, -1, -45), Color3.fromRGB(86, 132, 86))
    ground.Material = Enum.Material.Grass
    local safe = part(root, "SafeZone", Vector3.new(38, 0.3, 38), Vector3.new(0, 0.15, 20), Color3.fromRGB(69, 210, 149))
    safe.Material = Enum.Material.SmoothPlastic
    safe.Transparency = 0.12
    -- Match the round visible zone to the server's radius check.
    safe.Shape = Enum.PartType.Cylinder
    safe.Size = Vector3.new(0.3, config.SafeRadius * 2, config.SafeRadius * 2)
    safe.Orientation = Vector3.new(0, 0, 90)
    safe.CanCollide = false
    label(safe, "안전지대 · 여기로 알을 가져오세요", 6)
    local spawn = Instance.new("SpawnLocation")
    spawn.Name = "RescueSpawn"
    spawn.Size = Vector3.new(8, 0.5, 8)
    spawn.Position = Vector3.new(0, 0.5, 28)
    spawn.Anchored = true
    spawn.Neutral = true
    spawn.Transparency = 0.25
    spawn.Duration = 0
    spawn.Parent = root
    local gate = part(root, "Upgrade", Vector3.new(6, 4, 4), Vector3.new(-12, 2, 20), Color3.fromRGB(51, 147, 255))
    label(gate, "이동 속도 강화", 5)
    local upgrade = Instance.new("ProximityPrompt")
    upgrade.ActionText = "강화"
    upgrade.ObjectText = "이동 속도"
    upgrade.MaxActivationDistance = 9
    upgrade.RequiresLineOfSight = false
    upgrade.Enabled = config.Stage >= 5
    upgrade.Parent = gate
    local bank = part(root, "IncomeDesk", Vector3.new(6, 3, 4), Vector3.new(12, 1.5, 20), Color3.fromRGB(245, 184, 59))
    label(bank, "펫 수입 받기 · 수집 목표 보상", 5)
    local collect = Instance.new("ProximityPrompt")
    collect.ActionText = "수입 받기"
    collect.ObjectText = "펫 수입 · 온라인 중 10초마다 적립"
    collect.MaxActivationDistance = 9
    collect.RequiresLineOfSight = false
    collect.Enabled = config.Stage >= 6
    collect.Parent = bank
    for _, x in {-64, 64} do
        for z = -115, 15, 26 do
            local trunk = part(root, "TreeTrunk", Vector3.new(3, 10, 3), Vector3.new(x, 5, z), Color3.fromRGB(105, 74, 52))
            local leaves = part(root, "TreeCrown", Vector3.new(15, 14, 15), Vector3.new(x, 13, z), Color3.fromRGB(46, 105, 66))
            leaves.Shape = Enum.PartType.Ball
            trunk.CanCollide = false
            leaves.CanCollide = false
        end
    end
    for _, x in {-27, 27} do
        part(root, "BasePillar", Vector3.new(2, 10, 2), Vector3.new(x, 5, 36), Color3.fromRGB(233, 213, 174))
    end
    part(root, "BaseBeam", Vector3.new(58, 2, 5), Vector3.new(0, 11, 36), Color3.fromRGB(74, 143, 121))
    for z = -25, -115, -15 do
        local strip = part(root, "Trail", Vector3.new(12, 0.12, 9), Vector3.new(0, 0.1, z), Color3.fromRGB(182, 166, 124))
        strip.CanCollide = false
    end
    local eggs = {}
    local colors = {Color3.fromRGB(150, 240, 158), Color3.fromRGB(116, 183, 255), Color3.fromRGB(255, 207, 65)}
    for i, def in config.Eggs do
        local p = part(root, "Egg" .. i, Vector3.new(3, 4, 3), Vector3.new(def.X, 2, def.Z), colors[i])
        p.Shape = Enum.PartType.Ball
        p.CanCollide = false
        label(p, def.Name .. " · " .. def.Reward .. " 코인" .. (config.Stage >= 6 and "\n펫 수입 +" .. def.Income .. "/10초" or ""), 4)
        local prompt = Instance.new("ProximityPrompt")
        prompt.ActionText = "알 들기"
        prompt.ObjectText = def.Name
        prompt.MaxActivationDistance = 8
        prompt.HoldDuration = 0.3
        prompt.Enabled = config.Stage >= 2
        prompt.Parent = p
        eggs[i] = {part = p, prompt = prompt, owner = nil}
    end
    -- An anchored, server-moved creature on an open map: no pathfinding claim.
    local monster = Instance.new("Model")
    monster.Name = "ForestMonster"
    monster.Parent = root
    local home = Vector3.new(15, 3, -55)
    local body = part(monster, "Body", Vector3.new(7, 5, 9), home, Color3.fromRGB(111, 58, 41))
    monster.PrimaryPart = body
    part(monster, "Head", Vector3.new(5, 4, 4), home + Vector3.new(0, 2, 5), Color3.fromRGB(148, 77, 44))
    for _, x in {-2, 2} do
        part(monster, "Eye", Vector3.new(0.8, 0.8, 0.4), home + Vector3.new(x, 3, 7.1), Color3.fromRGB(255, 213, 46))
        part(monster, "Horn", Vector3.new(1, 4, 1), home + Vector3.new(x, 5, 4), Color3.fromRGB(225, 211, 180))
        for _, z in {-3, 3} do
            part(monster, "Leg", Vector3.new(2, 3, 2), home + Vector3.new(x * 1.5, -1, z), Color3.fromRGB(80, 45, 34))
        end
    end
    for _, p in monster:GetChildren() do if p:IsA("BasePart") then p.CanCollide = false end end
    label(body, "알을 든 사람을 쫓는 숲 괴수", 7)
    return {root = root, safe = safe, spawn = spawn, gate = gate, upgrade = upgrade, bank = bank, collect = collect, eggs = eggs, monster = monster, home = home}
end
function World.carried(player, color)
    local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
    if not root then return nil end
    local egg = part(player.Character, "RescueCarriedEgg", Vector3.new(2, 2.7, 2), root.Position, color)
    egg.Shape = Enum.PartType.Ball
    egg.Anchored = false
    egg.CanCollide = false
    egg.Massless = true
    egg.CFrame = root.CFrame * CFrame.new(0, 0, -2)
    local weld = Instance.new("WeldConstraint")
    weld.Part0 = root
    weld.Part1 = egg
    weld.Parent = egg
    return egg
end
function World.pet(player, collection)
    local character = player.Character
    local root = character and character:FindFirstChild("HumanoidRootPart")
    if not root then return end
    local previous = character:FindFirstChild("RescuePets")
    if previous then previous:Destroy() end
    local folder = Instance.new("Folder")
    folder.Name = "RescuePets"
    folder.Parent = character
    local colors = {Color3.fromRGB(150, 240, 158), Color3.fromRGB(116, 183, 255), Color3.fromRGB(255, 207, 65)}
    for i, amount in collection or {1, 0, 0} do
        if amount > 0 then
            local pet = part(folder, "Pet" .. i, Vector3.new(1.5, 1.5, 1.5), root.Position, colors[i])
            pet.Shape = Enum.PartType.Ball
            pet.Anchored = false
            pet.CanCollide = false
            pet.Massless = true
            pet.CFrame = root.CFrame * CFrame.new((i - 2) * 2.2, -1, 3)
            local weld = Instance.new("WeldConstraint")
            weld.Part0 = root
            weld.Part1 = pet
            weld.Parent = pet
        end
    end
end
return World
]])
    make("Script", "Server", server, [[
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
]])
    local client = make("LocalScript", "EggRescueClient", nil, [[
-- StarterPlayer/StarterPlayerScripts/EggRescueClient (LocalScript)
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name = "EggRescueHUD"
gui.ResetOnSpawn = false
gui.Parent = player:WaitForChild("PlayerGui")
local panel = Instance.new("Frame")
panel.Size = UDim2.new(0.32, 0, 0, 250)
panel.Position = UDim2.new(0, 16, 0, 64)
panel.BackgroundColor3 = Color3.fromRGB(22, 33, 32)
panel.BackgroundTransparency = 0.1
panel.Parent = gui
local bounds = Instance.new("UISizeConstraint")
bounds.MinSize = Vector2.new(280, 250)
bounds.MaxSize = Vector2.new(430, 250)
bounds.Parent = panel
local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 12)
corner.Parent = panel
local function text(y, height, size, color)
    local t = Instance.new("TextLabel")
    t.Position = UDim2.new(0, 14, 0, y)
    t.Size = UDim2.new(1, -28, 0, height)
    t.BackgroundTransparency = 1
    t.Font = Enum.Font.GothamBold
    t.TextSize = size
    t.TextColor3 = color
    t.TextWrapped = true
    t.TextXAlignment = Enum.TextXAlignment.Left
    t.Parent = panel
    return t
end
local title = text(10, 28, 21, Color3.fromRGB(255, 215, 90))
title.Text = "EGG RESCUE · 알 구하기"
title.Size = UDim2.new(1, -60, 0, 28)
local collapse = Instance.new("TextButton")
collapse.Name = "CollapseHUD"
collapse.Size = UDim2.fromOffset(28, 28)
collapse.Position = UDim2.new(1, -36, 0, 7)
collapse.BackgroundColor3 = Color3.fromRGB(47, 76, 64)
collapse.TextColor3 = Color3.new(1, 1, 1)
collapse.TextSize = 20
collapse.Font = Enum.Font.GothamBold
collapse.Text = "−"
collapse.Parent = panel
local compact, collapsed = false, false
local stats = text(42, 62, 15, Color3.new(1, 1, 1))
local objective = text(108, 48, 16, Color3.fromRGB(127, 240, 186))
local message = text(160, 54, 13, Color3.fromRGB(218, 222, 229))
local toggle = Instance.new("TextButton")
toggle.Size = UDim2.new(1, -28, 0, 28)
toggle.Position = UDim2.new(0, 14, 0, 216)
toggle.BackgroundColor3 = Color3.fromRGB(47, 76, 64)
toggle.TextColor3 = Color3.new(1, 1, 1)
toggle.Text = "펫 도감 · 다음 목표 보기"
toggle.Font = Enum.Font.GothamBold
toggle.TextSize = 14
toggle.Parent = panel
local collection = Instance.new("TextLabel")
collection.Size = UDim2.new(1, 0, 0, 128)
collection.Position = UDim2.new(0, 0, 1, 6)
collection.BackgroundColor3 = Color3.fromRGB(22, 33, 32)
collection.TextColor3 = Color3.fromRGB(245, 235, 203)
collection.TextSize = 15
collection.Font = Enum.Font.Gotham
collection.TextWrapped = true
collection.Visible = false
collection.Parent = panel
toggle.Activated:Connect(function() collection.Visible = not collection.Visible end)
local function update()
    local coins = player:GetAttribute("RescueCoins") or 0
    local pets = player:GetAttribute("RescuePets") or 0
    local level = player:GetAttribute("RescueLevel") or 0
    local goal = player:GetAttribute("RescueGoal") or 3
    local cost = player:GetAttribute("RescueCost") or 20
    local phase = player:GetAttribute("RescuePhase") or "idle"
    local stage = player:GetAttribute("RescueStage") or 1
    local unique = player:GetAttribute("RescueUnique") or 0
    local bank = player:GetAttribute("RescueBank") or 0
    local income = player:GetAttribute("RescueIncome") or 0
    local upgradeText = level >= 3 and "최대 강화 달성" or string.format("다음 강화 %d코인", cost)
    stats.Text = string.format("코인 %d · 펫 %d마리 (첫 목표 %d)\n속도 강화 %d단계 · %s", coins, pets, goal, level, upgradeText)
    if stage >= 6 then stats.Text ..= string.format("\n도감 %d/3 · 수입 +%d/10초 · 회수 가능 %d", unique, income, bank) end
    if compact then
        stats.Text = string.format("코인 %d · 펫 %d · 도감 %d/3\n강화 %d/3 · %s", coins, pets, unique, level, level >= 3 and "최대" or cost .. "코인")
        if stage >= 6 then stats.Text ..= string.format("\n수입 %d/10초 · 은행 %d", income, bank) end
    end
    local nextGoal = pets < goal and "첫 목표: 펫 3마리를 구하세요."
        or unique < 3 and "다음 목표: 서로 다른 알 3종을 부화시키세요."
        or level < 3 and "다음 목표: 수입을 모아 속도 강화 3단계에 도전하세요."
        or not player:GetAttribute("RescueCollectionGoal") and "목표 완료! 노란 수입대에서 목표 보상을 받으세요."
        or "수집·강화 목표 달성! 계속 수집하거나 다른 사람의 도전을 도와주세요."
    objective.Text = phase == "carrying" and "알 운반 중! 괴수를 피해 초록 안전지대로 돌아가세요."
        or phase == "hatching" and string.format("부화까지 %d초", player:GetAttribute("RescueHatchSeconds") or 0)
        or stage >= 6 and nextGoal
        or pets >= goal and "첫 목표 달성! 다른 알도 구하고 파란 강화대에서 속도를 올려 보세요."
        or "숲에서 알을 찾아 E키 / 터치로 집으세요."
    local notice = player:GetAttribute("RescueMessage") or "서버 준비 중"
    if compact then
        if pets == 0 and phase == "idle" then notice = "알 앞의 버튼을 길게 눌러 첫 알을 구하세요." end
        local cut = utf8.offset(notice, 35)
        message.Text = cut and string.sub(notice, 1, cut - 1) .. "…" or notice
    else
        message.Text = notice .. "\n진행은 현재 서버 세션에만 보관됩니다."
    end
    collection.Text = string.format("펫 도감 · 숲 %d / 하늘 %d / 황금 %d\n종류별 수입: +1 / +2 / +4 (10초마다)\n노란 수입대에서 회수 · 적립 한도 500\n%s\n진행은 현재 서버 세션에만 보관", player:GetAttribute("RescuePet1") or 0, player:GetAttribute("RescuePet2") or 0, player:GetAttribute("RescuePet3") or 0, nextGoal)
    toggle.Visible = stage >= 6 and not collapsed
end
local function layout()
    local camera = workspace.CurrentCamera
    local viewport = camera and camera.ViewportSize or Vector2.new(1280, 720)
    compact = viewport.Y < 500
    local height = collapsed and 40 or compact and 178 or 250
    local minimum, maximum = compact and 220 or 280, compact and 310 or 430
    bounds.MinSize = Vector2.new(minimum, height)
    bounds.MaxSize = Vector2.new(maximum, height)
    panel.Size = UDim2.new(0.32, 0, 0, height)
    panel.Position = UDim2.fromOffset(compact and 12 or 16, compact and 8 or 64)
    title.Position = UDim2.fromOffset(14, compact and 5 or 10)
    title.Size = UDim2.new(1, -60, 0, compact and 24 or 28)
    title.TextSize = compact and 16 or 21
    stats.Position = UDim2.fromOffset(14, compact and 30 or 42)
    stats.Size = UDim2.new(1, -28, 0, compact and 42 or 62)
    stats.TextSize = compact and 12 or 15
    objective.Position = UDim2.fromOffset(14, compact and 74 or 108)
    objective.Size = UDim2.new(1, -28, 0, compact and 38 or 48)
    objective.TextSize = compact and 12 or 16
    message.Position = UDim2.fromOffset(14, compact and 114 or 160)
    message.Size = UDim2.new(1, -28, 0, compact and 28 or 54)
    message.TextSize = compact and 11 or 13
    toggle.Position = UDim2.fromOffset(14, compact and 146 or 216)
    toggle.Size = UDim2.new(1, -28, 0, compact and 26 or 28)
    toggle.TextSize = compact and 12 or 14
    stats.Visible = not collapsed
    objective.Visible = not collapsed
    message.Visible = not collapsed
    collapse.Text = collapsed and "+" or "−"
    if collapsed then collection.Visible = false end
    if compact then
        -- Keep a landscape codex above the movement controls, rather than below the HUD.
        collection.Size = UDim2.fromOffset(250, 128)
        collection.Position = UDim2.new(1, 8, 0, 0)
        if viewport.X < 600 then
            collection.Size = UDim2.new(1, 0, 0, 112)
            collection.Position = UDim2.fromOffset(0, 30)
        end
        collection.TextSize = 12
    else
        collection.Size = UDim2.new(1, 0, 0, 128)
        collection.Position = UDim2.new(0, 0, 1, 6)
        collection.TextSize = 15
    end
    collection.ZIndex = 3
    update()
end
collapse.Activated:Connect(function() collapsed = not collapsed; layout() end)
local cameraConnection
local function bindCamera()
    if cameraConnection then cameraConnection:Disconnect() end
    if workspace.CurrentCamera then
        cameraConnection = workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(layout)
    end
    layout()
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(bindCamera)
for _, key in {"RescueCoins", "RescuePets", "RescueLevel", "RescueCost", "RescueGoal", "RescuePhase", "RescueMessage", "RescueHatchSeconds", "RescueStage", "RescueBank", "RescueIncome", "RescueUnique", "RescuePet1", "RescuePet2", "RescuePet3", "RescueCollectionGoal"} do
    player:GetAttributeChangedSignal(key):Connect(update)
end
bindCamera()
]])
    shared:SetAttribute("BuildMateStage", 4)
    shared:SetAttribute("BuildMateDelivery", "0.9.7")
    shared.Parent = rs
    server.Parent = ss
    client.Parent = starter
end)
if not ok then
    for i = #created, 1, -1 do created[i]:Destroy() end
    error("Installation cancelled; newly created objects removed: " .. tostring(problem))
end
print("[BUILD MATE] INSTALLED stage 4/6: 3 ModuleScripts + 1 Script + 1 LocalScript. Save the place, then press Play.")
end
