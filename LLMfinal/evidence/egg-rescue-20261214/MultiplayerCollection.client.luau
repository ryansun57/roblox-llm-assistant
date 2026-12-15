-- Studio Play CLIENT Command Bar in BOTH client windows. No game state edits.
task.spawn(function()
    local player=game:GetService("Players").LocalPlayer
    local world=workspace:WaitForChild("EggRescueWorld")
    local event=game:GetService("ReplicatedStorage"):WaitForChild("BMCollectionTest")
    local function waitFor(test, seconds, name)
        local deadline = os.clock() + seconds
        repeat
            if test() then return end
            task.wait(0.1)
        until os.clock() > deadline
        error("[BM-MULTI-COLLECTION] FAIL " .. name)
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
            assert(os.clock()<finish,"[BM-MULTI-COLLECTION] FAIL walk timeout")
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

    event.OnClientEvent:Connect(function(kind)
        local ok,problem=pcall(function()
            if kind=="race" then
                -- Both attempts are server-coordinated after both clients have arrived.
                interact(world.Egg1.ProximityPrompt)
            elseif kind=="deliver" then
                local reward=20
                if attr("Phase")~="carrying" then
                    reward=30
                    go(-45,-65);go(-45,-85);go(0,-85)
                    interact(world.Egg2.ProximityPrompt)
                    waitFor(function()return attr("Phase")=="carrying" end,3,"second egg")
                    go(-45,-85)
                else go(-45,-65) end
                go(-45,28);go(0,28)
                waitFor(function()return attr("Pets")==1 end,10,"hatch")
                assert(attr("Coins")==reward,"own reward mismatch")
                print("[BM-MULTI-COLLECTION] PASS client "..player.Name.." reward="..reward)
                event:FireServer("done")
            elseif kind=="collect" then
                go(12,27);interact(world.IncomeDesk.ProximityPrompt)
                event:FireServer("collected")
            end
        end)
        if not ok then warn("[BM-MULTI-COLLECTION] "..tostring(problem));event:FireServer("fail") end
    end)
    local ok,problem=pcall(function()
        local character=player.Character or player.CharacterAdded:Wait()
        character:WaitForChild("HumanoidRootPart",10)
        waitFor(function()return attr("Stage")==6 end,10,"server ready")
        assert(attr("Pets")==0 and attr("Stage")==6,"Fresh Stage6 required")
        go(-45,20);go(-45,-65);go(-24,-65)
        event:FireServer("ready")
        print("[BM-MULTI-COLLECTION] client ready "..player.Name)
    end)
    if not ok then warn("[BM-MULTI-COLLECTION] "..tostring(problem));event:FireServer("fail") end
end)
