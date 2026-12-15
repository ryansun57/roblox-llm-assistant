-- Prepared for Studio Play's CLIENT Command Bar. Preparation is NOT execution.
-- Uses normal Humanoid:MoveTo + ProximityPrompt hold input. No currency/ownership edits.
task.spawn(function()
    local player = game:GetService("Players").LocalPlayer
    assert(player and game:GetService("RunService"):IsStudio(), "Studio client required")
    local world = workspace:WaitForChild("EggRescueWorld", 10)
    assert(world, "World not ready")
    local function waitFor(test, seconds, name)
        local deadline = os.clock() + seconds
        repeat
            if test() then return end
            task.wait(0.1)
        until os.clock() > deadline
        error("[BM-COLLECTION] FAIL " .. name)
    end
    local function attr(name) return player:GetAttribute("Rescue" .. name) end
    local function go(x,z)
        local char = assert(player.Character)
        local hum = assert(char:FindFirstChildOfClass("Humanoid"))
        local root = assert(char:FindFirstChild("HumanoidRootPart"))
        local target = Vector3.new(x, root.Position.Y, z)
        local finish=os.clock()+18
        while true do
            local d=root.Position-target
            if Vector2.new(d.X,d.Z).Magnitude<5 then break end
            assert(hum.Health>0,"Character died during walk")
            assert(os.clock()<finish,"[BM-COLLECTION] FAIL walk timeout")
            -- Renew MoveTo so long carrying routes do not hit its built-in timeout.
            hum:MoveTo(target)
            task.wait(0.2)
        end
        hum:MoveTo(root.Position)
    end
    local function interact(prompt)
        assert(prompt.Enabled, "Prompt disabled")
        task.wait(0.4) -- Allow PromptShown to update after arriving.
        prompt:InputHoldBegin()
        task.wait(prompt.HoldDuration + 0.2)
        prompt:InputHoldEnd()
        task.wait(0.4)
    end
    local function rescue(i, expectedPets)
        local egg=world:FindFirstChild("Egg"..i)
        local lane = i==3 and 55 or -45
        go(lane,20);go(lane,egg.Position.Z);go(egg.Position.X,egg.Position.Z)
        interact(egg.ProximityPrompt)
        waitFor(function() return attr("Phase")=="carrying" end,3,"pickup "..i)
        go(lane,egg.Position.Z);go(lane,28);go(0,28)
        waitFor(function() return attr("Pets")==expectedPets end,9,"hatch "..i)
        assert(attr("Pet"..i)>0,"Missing collection item")
        print("[BM-COLLECTION] PASS hatch/collection egg="..i.." pets="..expectedPets)
    end
    local function collect()
        go(12,27)
        local before=(attr("Coins") or 0)+(attr("Bank") or 0)
        interact(world.IncomeDesk.ProximityPrompt)
        local after=(attr("Coins") or 0)+(attr("Bank") or 0)
        assert(after>=before,"Collection lost money")
    end
    local ok,problem=pcall(function()
        assert(attr("Pets")==4 and attr("Unique")==3 and attr("Level")==1,"Expected continuation after direct E-key upgrade")
        for level=2,3 do
            collect();go(-12,27)
            local before,price=attr("Coins"),attr("Cost")
            assert(before>=price,"Need more online income")
            interact(world.Upgrade.ProximityPrompt)
            waitFor(function() return attr("Level")==level end,3,"upgrade continuation")
            assert(attr("Coins")==before-price,"Wrong upgrade price")
        end
        go(12,27)
        local before=attr("Coins")+attr("Bank")
        interact(world.IncomeDesk.ProximityPrompt)
        waitFor(function() return attr("CollectionGoal") end,3,"goal reward")
        local total=attr("Coins")+attr("Bank")
        assert(total>=before+100 and total<=before+100+attr("Income"),"Wrong goal bonus")
        before=total;task.wait(0.6);interact(world.IncomeDesk.ProximityPrompt)
        assert(attr("Coins")+attr("Bank")<=before+attr("Income"),"Duplicate goal reward")
        go(-12,27);before=attr("Coins");interact(world.Upgrade.ProximityPrompt)
        assert(attr("Coins")==before and attr("Level")==3,"Upgrade cap charged coins")
        print("[BM-COLLECTION] COMPLETE continuation: upgrades 2/3, collection goal once, upgrade cap")
    end)
    if not ok then warn("[BM-COLLECTION] "..tostring(problem)) end
end)
