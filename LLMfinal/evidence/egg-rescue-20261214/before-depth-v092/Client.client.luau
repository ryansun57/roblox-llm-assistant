-- StarterPlayer/StarterPlayerScripts/EggRescueClient (LocalScript)
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name = "EggRescueHUD"
gui.ResetOnSpawn = false
gui.Parent = player:WaitForChild("PlayerGui")
local panel = Instance.new("Frame")
panel.Size = UDim2.new(0.32, 0, 0, 185)
panel.Position = UDim2.new(0, 16, 0, 64)
panel.BackgroundColor3 = Color3.fromRGB(22, 33, 32)
panel.BackgroundTransparency = 0.1
panel.Parent = gui
local bounds = Instance.new("UISizeConstraint")
bounds.MinSize = Vector2.new(280, 185)
bounds.MaxSize = Vector2.new(430, 185)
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
local stats = text(42, 42, 16, Color3.new(1, 1, 1))
local objective = text(88, 38, 17, Color3.fromRGB(127, 240, 186))
local message = text(130, 50, 14, Color3.fromRGB(218, 222, 229))
local function update()
    local coins = player:GetAttribute("RescueCoins") or 0
    local pets = player:GetAttribute("RescuePets") or 0
    local level = player:GetAttribute("RescueLevel") or 0
    local goal = player:GetAttribute("RescueGoal") or 3
    local cost = player:GetAttribute("RescueCost") or 20
    local phase = player:GetAttribute("RescuePhase") or "idle"
    stats.Text = string.format("코인 %d · 펫 %d/%d\n속도 강화 %d단계 · 다음 강화 %d코인", coins, pets, goal, level, cost)
    objective.Text = phase == "carrying" and "알 운반 중! 괴수를 피해 초록 안전지대로 돌아가세요."
        or phase == "hatching" and string.format("부화까지 %d초", player:GetAttribute("RescueHatchSeconds") or 0)
        or pets >= goal and "첫 목표 달성! 다른 알도 구하고 파란 강화대에서 속도를 올려 보세요."
        or "숲에서 알을 찾아 E키 / 터치로 집으세요."
    message.Text = (player:GetAttribute("RescueMessage") or "서버 준비 중") .. "\n진행은 현재 서버 세션에만 보관됩니다."
end
for _, key in {"RescueCoins", "RescuePets", "RescueLevel", "RescueCost", "RescueGoal", "RescuePhase", "RescueMessage", "RescueHatchSeconds"} do
    player:GetAttributeChangedSignal(key):Connect(update)
end
update()
