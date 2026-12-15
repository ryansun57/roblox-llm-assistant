-- Run ONLY in Studio Play's client Command Bar.
-- Uses real Humanoid movement and normal ProximityPrompt input methods.
-- Does not edit player currency, phase, ownership or server state.
task.spawn(function()
    local player = game:GetService("Players").LocalPlayer
    local world = workspace:WaitForChild("EggRescueWorld")
    local function waitFor(test, seconds, name)
        local finish = os.clock() + seconds
        repeat if test() then return end; task.wait(0.1) until os.clock() > finish
        error("[BM-STUDIO] FAIL " .. name)
    end
    local function go(position)
        local char = player.Character
        local hum = char:FindFirstChildOfClass("Humanoid")
        local root = char:FindFirstChild("HumanoidRootPart")
        hum:MoveTo(Vector3.new(position.X, root.Position.Y, position.Z))
        waitFor(function()
            local d = root.Position - position
            return Vector2.new(d.X, d.Z).Magnitude < 5
        end, 12, "walk to target")
        hum:MoveTo(root.Position)
    end
    local function interact(prompt)
        prompt:InputHoldBegin()
        task.wait(prompt.HoldDuration + 0.2)
        prompt:InputHoldEnd()
    end
    local function pickup()
        go(world.Egg1.Position)
        interact(world.Egg1.ProximityPrompt)
        waitFor(function() return player:GetAttribute("RescuePhase") == "carrying" end, 3, "pickup")
    end
    local function deliver(expectedPets)
        go(world.SafeZone.Position)
        waitFor(function() return player:GetAttribute("RescuePhase") == "hatching" end, 3, "delivery")
        print("[BM-STUDIO] PASS delivery started hatch")
        waitFor(function() return player:GetAttribute("RescuePets") == expectedPets end, 8, "hatch reward")
        assert(player:GetAttribute("RescuePhase") == "idle")
        print("[BM-STUDIO] PASS hatch reward pets=" .. expectedPets)
    end
    local ok, err = pcall(function()
        assert(player:GetAttribute("RescuePets") == 0, "Use a fresh Play session")
        pickup()
        print("[BM-STUDIO] PASS real prompt pickup")
        local before = world.ForestMonster:GetPivot().Position
        task.wait(0.3)
        assert((world.ForestMonster:GetPivot().Position - before).Magnitude > 0.2, "monster did not move")
        print("[BM-STUDIO] PASS monster pursues carrier")
        deliver(1)
        assert(player:GetAttribute("RescueCoins") == 20)
        task.wait(1.5)
        assert(player:GetAttribute("RescueCoins") == 20 and player:GetAttribute("RescuePets") == 1)
        print("[BM-STUDIO] PASS no duplicate reward")
        go(world.Upgrade.Position)
        interact(world.Upgrade.ProximityPrompt)
        waitFor(function() return player:GetAttribute("RescueLevel") == 1 end, 3, "upgrade")
        assert(player:GetAttribute("RescueCoins") == 0)
        print("[BM-STUDIO] PASS upgrade cost and level")
        task.wait(0.6)
        interact(world.Upgrade.ProximityPrompt)
        task.wait(0.5)
        assert(player:GetAttribute("RescueCoins") == 0 and player:GetAttribute("RescueLevel") == 1)
        print("[BM-STUDIO] PASS insufficient funds rejected")
        pickup()
        waitFor(function() return player:GetAttribute("RescuePhase") == "idle" end, 12, "monster catch")
        assert(player:GetAttribute("RescuePets") == 1 and player:GetAttribute("RescueCoins") == 0)
        print("[BM-STUDIO] PASS caught carrier resets; earned progress preserved")
        pickup(); deliver(2)
        pickup(); deliver(3)
        assert(player:GetAttribute("RescueCoins") == 40)
        print("[BM-STUDIO] COMPLETE single-player loop and failure/retry; pets=3 coins=40 level=1")
    end)
    if not ok then warn("[BM-STUDIO] " .. tostring(err)) end
end)
