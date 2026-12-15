-- ServerScriptService/EggRescue/Core (ModuleScript)
-- Pure state transitions: no Roblox service dependency; independently testable.
local Core = {}
function Core.new()
    return {phase = "idle", coins = 0, pets = 0, level = 0, egg = nil, deadline = nil}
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
    s.phase = "idle"
    s.egg = nil
    s.deadline = nil
    s.coins += egg.Reward
    s.pets += 1
    return true, egg.Pet .. " 부화! +" .. egg.Reward .. " 코인"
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
