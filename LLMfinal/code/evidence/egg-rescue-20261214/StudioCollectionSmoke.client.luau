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
        assert(attr("Stage")==6 and attr("Pets")==0,"Use a fresh Stage6 Play session")
        rescue(1,1)
        assert(attr("Unique")==1 and attr("Income")==1)
        waitFor(function() return attr("Bank")>0 end,12,"online income accrual")
        local coins=attr("Coins")
        collect()
        assert(attr("Coins")>coins,"Bank did not pay out")
        print("[BM-COLLECTION] PASS online bank accrual and collection")
        rescue(1,2)
        assert(attr("Unique")==1 and attr("Income")==2,"Duplicate species incorrectly became new species")
        print("[BM-COLLECTION] PASS duplicate species increments count/rate, not unique")
        rescue(2,3);rescue(3,4)
        assert(attr("Unique")==3 and attr("Income")==8)
        assert(not attr("CollectionGoal"),"Goal paid before upgrading")
        local folder=player.Character:FindFirstChild("RescuePets")
        assert(folder and #folder:GetChildren()==3,"Expected 3 species visuals")
        print("[BM-COLLECTION] PASS three species and three pet models")
        for level=1,3 do
            waitFor(function() return attr("Coins")+attr("Bank")>=attr("Cost") end,90,"income for upgrade")
            collect();go(-12,27)
            local before,price=attr("Coins"),attr("Cost")
            interact(world.Upgrade.ProximityPrompt)
            waitFor(function() return attr("Level")==level end,3,"upgrade "..level)
            assert(attr("Coins")==before-price,"Wrong upgrade debit")
        end
        assert(not attr("CollectionGoal"),"Goal must be collected at desk")
        go(12,27)
        local before=attr("Coins")+attr("Bank")
        interact(world.IncomeDesk.ProximityPrompt)
        waitFor(function() return attr("CollectionGoal")==true end,3,"goal reward")
        local total=attr("Coins")+attr("Bank")
        assert(total>=before+100 and total<=before+100+attr("Income"),"Wrong goal reward")
        before=total
        task.wait(0.6)
        interact(world.IncomeDesk.ProximityPrompt)
        total=attr("Coins")+attr("Bank")
        assert(total<=before+attr("Income"),"Goal paid twice")
        print("[BM-COLLECTION] PASS capped upgrade, goal reward exactly once")
        go(-12,27)
        before=attr("Coins")
        interact(world.Upgrade.ProximityPrompt)
        assert(attr("Coins")==before and attr("Level")==3,"Upgrade cap debit")
        local gui=player.PlayerGui:FindFirstChild("EggRescueHUD")
        assert(gui,"HUD missing")
        print("[BM-COLLECTION] COMPLETE collection/income/upgrade-goal; UI manual tap, multiplayer and bank-cap timing remain separate checks")
    end)
    if not ok then warn("[BM-COLLECTION] "..tostring(problem)) end
end)
