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
