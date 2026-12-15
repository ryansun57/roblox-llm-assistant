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
