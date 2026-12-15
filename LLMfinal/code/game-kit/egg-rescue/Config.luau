-- ReplicatedStorage/EggRescue/Config (ModuleScript)
-- Original teaching prototype; not source code from Steal An Egg.
return {
    Stage = 6, -- 1:map 2:carry 3:monster 4:hatch 5:upgrade 6:release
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
