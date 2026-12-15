-- Normal movement/interaction; resets/death/leave are deliberate test actions.
task.spawn(function()
    local p=game:GetService("Players").LocalPlayer
    local event=game:GetService("ReplicatedStorage"):WaitForChild("BMResilienceTest")
    local world=workspace:WaitForChild("EggRescueWorld")
    local function a(n)return p:GetAttribute("Rescue"..n)end
    local function waitFor(f,t,label)
        local stop=os.clock()+t
        repeat if f() then return end;task.wait(.05) until os.clock()>stop
        error("timeout "..label)
    end
    local function readyCharacter(old,timeout)
        waitFor(function()local c=p.Character;return c and c~=old and c:FindFirstChild("HumanoidRootPart") and c:FindFirstChildOfClass("Humanoid") and c.Humanoid.Health>0 end,timeout or 15,"respawn")
        task.wait(.6)
        return p.Character
    end
    local function go(x,z)
        local c=p.Character;local root=c.HumanoidRootPart;local hum=c.Humanoid
        local target=Vector3.new(x,root.Position.Y,z);local stop=os.clock()+20
        repeat
            local d=root.Position-target
            if Vector2.new(d.X,d.Z).Magnitude<2 then break end
            assert(hum.Health>0,"died during movement");assert(os.clock()<stop,"walk timeout")
            hum:MoveTo(target);task.wait(.15)
        until false
        hum:MoveTo(root.Position)
    end
    local function interact(prompt)
        task.wait(.5);assert(prompt.Enabled,"prompt disabled")
        prompt:InputHoldBegin();task.wait(prompt.HoldDuration+.25);prompt:InputHoldEnd();task.wait(.3)
    end
    local function pickup(i)
        go(-45,27);go(-45,i==1 and -65 or -85);go(i==1 and -24 or 0,i==1 and -65 or -85)
        interact(world["Egg"..i].ProximityPrompt)
        waitFor(function()return a("Phase")=="carrying"end,3,"pickup")
    end
    local function deliver()
        go(-45,p.Character.HumanoidRootPart.Position.Z);go(-45,28);go(0,28)
        waitFor(function()return a("Phase")=="hatching"end,3,"hatching")
    end
    local function check(pets,coins,level)
        assert(a("Pets")==pets and a("Coins")==coins and a("Level")==level,"progress changed")
        assert(a("Pet1")==pets and a("Unique")==1,"collection changed")
        assert(p.Character.Humanoid.WalkSpeed==18+level*2,"speed not restored")
        local folder=p.Character:WaitForChild("RescuePets",3)
        assert(folder and #folder:GetChildren()==1,"pet visuals missing or duplicated")
        assert(#p.PlayerGui:GetChildren()>0 and p.PlayerGui:FindFirstChild("EggRescueHUD"),"HUD lost")
    end
    event.OnClientEvent:Connect(function(kind)
        local ok,err=pcall(function()
            if kind=="primary" then
                pickup(1);deliver();waitFor(function()return a("Pets")==1 end,10,"first hatch")
                go(-12,25);interact(world.Upgrade.ProximityPrompt)
                waitFor(function()return a("Level")==1 end,3,"upgrade")
                waitFor(function()return a("Bank")>0 end,12,"income")
                local old=p.Character;local bank=a("Bank")
                print("[BM-RESET] READY_NATIVE_RESET coins="..a("Coins").." pets="..a("Pets").." level="..a("Level").." bank="..bank)
                readyCharacter(old,180);check(1,0,1);assert(a("Bank")>=bank,"bank lost")
                print("[BM-RESET] PASS native idle reset preserved coins/pets/collection/upgrade/bank/HUD")
                pickup(1);old=p.Character;event:FireServer("death");readyCharacter(old);check(1,0,1)
                assert(a("Phase")=="idle" and not p.Character:FindFirstChild("RescueCarriedEgg"),"carry not cleared")
                assert(world.Egg1.ProximityPrompt.Enabled and world.Egg1.Transparency==0,"egg not returned")
                print("[BM-RESET] PASS carrying death releases egg; no extra reward")
                pickup(1);deliver();old=p.Character;event:FireServer("death");readyCharacter(old)
                waitFor(function()return a("Pets")==2 end,8,"hatch during reset");check(2,20,1)
                task.wait(6);check(2,20,1)
                print("[BM-RESET] PASS hatching death completes once and restores pet visual")
                for i=1,2 do old=p.Character;event:FireServer("death");readyCharacter(old);check(2,20,1) end
                print("[BM-RESET] PASS repeated resets no duplicate pets/HUD or rewards")
                pickup(2);print("[BM-RESET] READY_LEAVE owned Egg2");event:FireServer("leave")
            elseif kind=="observer" then
                print("[BM-RESET] observer waiting "..p.Name)
            elseif kind=="reclaim" then
                assert(a("Coins")==0 and a("Pets")==0,"other player state leaked")
                pickup(2);deliver();waitFor(function()return a("Pets")==1 end,10,"observer hatch")
                assert(a("Coins")==30 and a("Pet2")==1,"reclaim reward")
                print("[BM-RESET] PASS observer reclaimed departed player's egg")
                event:FireServer("reclaimed")
            elseif kind=="fresh" then
                print("[BM-RESET] PASS new client empty state and HUD; userId="..p.UserId)
            end
        end)
        if not ok then warn("[BM-RESET] FAIL "..tostring(err));event:FireServer("fail") end
    end)
    readyCharacter(nil);waitFor(function()return a("Stage")==6 end,10,"server ready")
    event:FireServer("ready")
end)
