-- Run in each of the TWO Studio Play client Command Bars.
task.spawn(function()
    local p = game:GetService("Players").LocalPlayer
    local remote = game:GetService("ReplicatedStorage"):WaitForChild("BMStudioTest")
    local world = workspace:WaitForChild("EggRescueWorld")
    local function waitFor(test, seconds, name)
        local finish = os.clock() + seconds
        repeat if test() then return end; task.wait(0.1) until os.clock() > finish
        error("[BM-MULTI] FAIL " .. name)
    end
    local function go(point)
        local h = p.Character:FindFirstChildOfClass("Humanoid")
        local root = p.Character.HumanoidRootPart
        h:MoveTo(Vector3.new(point.X, root.Position.Y, point.Z))
        waitFor(function() local d=root.Position-point;return Vector2.new(d.X,d.Z).Magnitude<5 end,12,"walk")
        h:MoveTo(root.Position)
    end
    local function interact(prompt)
        prompt:InputHoldBegin(); task.wait(prompt.HoldDuration+0.2); prompt:InputHoldEnd()
    end
    remote.OnClientEvent:Connect(function(kind)
        local ok, err = pcall(function()
            if kind == "race" then
                interact(world.Egg1.ProximityPrompt)
            elseif kind == "deliver" then
                local expected = 20
                if p:GetAttribute("RescuePhase") ~= "carrying" then
                    expected = 30
                    go(world.Egg2.Position)
                    interact(world.Egg2.ProximityPrompt)
                    waitFor(function() return p:GetAttribute("RescuePhase")=="carrying" end,3,"second egg")
                end
                go(world.SafeZone.Position)
                waitFor(function() return p:GetAttribute("RescuePets")==1 end,10,"hatch")
                assert(p:GetAttribute("RescueCoins")==expected,"[BM-MULTI] FAIL own reward")
                print("[BM-MULTI] PASS client=" .. p.Name .. " reward=" .. expected)
                remote:FireServer("done")
            end
        end)
        if not ok then warn(tostring(err));remote:FireServer("fail") end
    end)
    go(world.Egg1.Position)
    remote:FireServer("ready")
    print("[BM-MULTI] ready client=" .. p.Name)
end)
