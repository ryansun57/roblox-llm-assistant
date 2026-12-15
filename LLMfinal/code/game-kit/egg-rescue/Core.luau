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
