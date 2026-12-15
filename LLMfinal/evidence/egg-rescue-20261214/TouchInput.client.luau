-- Studio touch emulator CLIENT test helper. Observes native UI/touch input.
-- Uses only normal Humanoid movement to reach interaction points. No rewards/ownership edits.
do
    local player=game:GetService("Players").LocalPlayer
    local world=workspace:WaitForChild("EggRescueWorld")
    local UIS=game:GetService("UserInputService")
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

    shared.BMTouch={touches=0,buttons=0,autoReturn=false}
    local test=shared.BMTouch
    UIS.TouchStarted:Connect(function()
        test.touches+=1
        test.lastPosition=player.Character.HumanoidRootPart.Position
        print("[BM-TOUCH] native touch start count="..test.touches)
    end)
    UIS.TouchEnded:Connect(function()
        if test.lastPosition then
            local position=test.lastPosition
            task.delay(0.3,function()
                if player.Character and player.Character:FindFirstChild("HumanoidRootPart") then
                    print("[BM-TOUCH] touch movement distance="..string.format("%.2f",(player.Character.HumanoidRootPart.Position-position).Magnitude))
                end
            end)
        end
    end)
    local gui=player.PlayerGui:WaitForChild("EggRescueHUD")
    for _,object in gui:GetDescendants() do
        if object:IsA("TextButton") then
            object.Activated:Connect(function()
                test.buttons+=1
                print("[BM-TOUCH] button activated "..object.Name.." "..object.Text)
            end)
        end
    end
    shared.BMTouchLayout=function()
        local camera=workspace.CurrentCamera
        print("[BM-TOUCH] viewport="..tostring(camera.ViewportSize).." touchEnabled="..tostring(UIS.TouchEnabled))
        for _,object in gui:GetDescendants() do
            if object:IsA("TextLabel") and object.Visible then
                print("[BM-TOUCH] label fits="..tostring(object.TextFits).." bounds="..tostring(object.AbsoluteSize).." text="..object.Text:gsub("\n"," / "))
            end
        end
    end
    shared.BMGoEgg=function()
        task.spawn(function()
            go(-45,20);go(-45,-65);go(-24,-65)
            test.autoReturn=true
            print("[BM-TOUCH] READY tap/hold the on-screen egg prompt; phase="..attr("Phase"))
        end)
    end
    player:GetAttributeChangedSignal("RescuePhase"):Connect(function()
        if attr("Phase")=="carrying" and test.autoReturn then
            test.autoReturn=false
            print("[BM-TOUCH] PASS native on-screen pickup reached server")
            task.spawn(function()
                go(-45,-65);go(-45,28);go(0,28)
                waitFor(function()return attr("Pets")==1 end,10,"touch hatch")
                go(12,27)
                print("[BM-TOUCH] READY tap income prompt; coins="..attr("Coins"))
            end)
        end
    end)
    player:GetAttributeChangedSignal("RescueCoins"):Connect(function()
        print("[BM-TOUCH] observed coins="..attr("Coins"))
    end)
    player:GetAttributeChangedSignal("RescueLevel"):Connect(function()
        print("[BM-TOUCH] observed upgrade level="..attr("Level"))
    end)
    shared.BMGoUpgrade=function() task.spawn(function()go(-12,27);print("[BM-TOUCH] READY tap upgrade prompt")end) end
    shared.BMTouchLayout()
    print("[BM-TOUCH] hooks ready; desktop pointer inputs are mapped by Studio Device Simulator")
end
