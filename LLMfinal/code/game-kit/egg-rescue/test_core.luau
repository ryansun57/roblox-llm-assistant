local Core = require("./Core")
local C = require("./Config")
local count = 0
local function check(value, name) assert(value, name); count += 1 end
local s = Core.new()
check(not Core.deliver(s, 0, C), "no delivery before pickup")
check(not Core.pickup(s, "1", C), "reject malformed egg id")
check(not Core.pickup(s, 90, C), "reject unknown egg")
check(Core.pickup(s, 1, C), "first pickup")
check(not Core.pickup(s, 2, C), "no second carry")
check(s.coins == 0, "pickup pays nothing")
check(Core.deliver(s, 100, C), "delivery starts hatch")
check(not Core.deliver(s, 101, C), "duplicate delivery")
check(not Core.hatch(s, 104.9, C), "no early reward")
check(not Core.cancel(s), "death cannot lose already delivered egg")
check(Core.hatch(s, 105, C), "hatch after deadline")
check(s.coins == 20 and s.pets == 1 and s.phase == "idle", "reward exactly once")
check(not Core.hatch(s, 200, C) and s.coins == 20, "duplicate hatch pays nothing")
check(Core.upgrade(s, C) and s.level == 1 and s.coins == 0, "upgrade debits price")
check(not Core.upgrade(s, C) and s.level == 1, "insufficient balance")
check(Core.pickup(s, 2, C) and Core.cancel(s), "failure returns idle")
check(s.egg == nil and s.pets == 1 and s.coins == 0, "failure preserves earned progress")
check(not Core.cancel(s), "duplicate failure harmless")
check(Core.speed(s, C) == C.WalkSpeed + C.UpgradeSpeed, "upgrade changes speed")
s.level = C.UpgradeLimit; s.coins = 999
check(not Core.upgrade(s, C) and s.coins == 999, "upgrade cap")
print("PASS: " .. count .. " pure Luau state checks; NOT Roblox Studio execution")
math.randomseed(1234)
local randomState = Core.new()
local now = 0
for _ = 1, 1000 do
    now += math.random(0, 8)
    local op = math.random(1, 5)
    local oldCoins, oldPets, oldPhase = randomState.coins, randomState.pets, randomState.phase
    if op == 1 then Core.pickup(randomState, math.random(1, 3), C)
    elseif op == 2 then Core.deliver(randomState, now, C)
    elseif op == 3 then Core.hatch(randomState, now, C)
    elseif op == 4 then Core.cancel(randomState)
    else Core.upgrade(randomState, C) end
    assert(randomState.coins >= 0 and randomState.level <= C.UpgradeLimit)
    assert(randomState.pets >= oldPets and randomState.pets - oldPets <= 1)
    if randomState.coins > oldCoins then assert(op == 3 and oldPhase == "hatching") end
    if randomState.phase == "idle" then assert(randomState.egg == nil) end
end
print("PASS: 1000 seeded state-transition invariant checks; NOT Studio execution")
local economy = Core.new()
assert(Core.accrue(economy, 0, C) == false)
assert(Core.pickup(economy, 1, C)); assert(Core.deliver(economy, 0, C)); assert(Core.hatch(economy, 5, C))
assert(economy.collection[1] == 1 and Core.unique(economy) == 1 and Core.incomeRate(economy, C) == 1)
assert(not Core.accrue(economy, 9.99, C) and economy.bank == 0)
assert(Core.accrue(economy, 10, C) and economy.bank == 1)
assert(not Core.accrue(economy, 10, C) and economy.bank == 1)
assert(Core.collect(economy, C) and economy.coins == 21 and economy.bank == 0)
assert(not Core.collect(economy, C) and economy.coins == 21)
assert(Core.pickup(economy, 1, C)); assert(Core.deliver(economy, 10, C)); assert(Core.hatch(economy, 15, C))
assert(economy.collection[1] == 2 and Core.unique(economy) == 1 and Core.incomeRate(economy, C) == 2)
for i = 2, 3 do
    assert(Core.pickup(economy, i, C)); assert(Core.deliver(economy, 20, C)); assert(Core.hatch(economy, 25, C))
end
assert(Core.unique(economy) == 3 and Core.incomeRate(economy, C) == 8)
assert(not Core.collect(economy, C) and not economy.collectionGoalClaimed)
economy.level = 3
local before = economy.coins
assert(Core.collect(economy, C) and economy.collectionGoalClaimed and economy.coins == before + 100)
assert(not Core.collect(economy, C) and economy.coins == before + 100)
assert(Core.accrue(economy, 10000, C) and economy.bank == C.BankCapacity)
assert(not Core.accrue(economy, 10000, C) and economy.bank == C.BankCapacity)
local other = Core.new()
assert(other.bank == 0 and Core.unique(other) == 0 and not other.collectionGoalClaimed)
assert(Core.collect(economy, C) and other.coins == 0 and other.bank == 0)
print("PASS: collection, online bank ticks/cap, unique goal, exactly-once claim, session isolation; NOT Studio execution")
