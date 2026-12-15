-- Private Studio fixture only. Never shipped as gameplay code.
local Players=game:GetService("Players")
assert(game:GetService("RunService"):IsStudio())
local event=Instance.new("RemoteEvent")
event.Name="BMResilienceTest";event.Parent=game:GetService("ReplicatedStorage")
local joined, primary, observer, removed = 0, nil, nil, false
local world=workspace:WaitForChild("EggRescueWorld")
local function checkFresh(p)
    for _,name in {"Coins","Pets","Level","Bank","Unique","Income"} do
        assert(p:GetAttribute("Rescue"..name)==0,"fresh "..name)
    end
    assert(p:GetAttribute("RescuePhase")=="idle","fresh phase")
end
event.OnServerEvent:Connect(function(p,kind)
    local ok,err=pcall(function()
        if kind=="ready" then
            joined+=1;checkFresh(p)
            print("[BM-RESET] fresh join "..p.Name.." userId="..p.UserId)
            if joined==1 then primary=p;event:FireClient(p,"primary")
            elseif joined==2 then observer=p;event:FireClient(p,"observer")
            else assert(removed,"mid-session join before leave");print("[BM-RESET] COMPLETE fresh mid-session join; no previous-player state");event:FireClient(p,"fresh") end
        elseif kind=="death" then
            assert(p==primary,"primary only")
            local hum=p.Character and p.Character:FindFirstChildOfClass("Humanoid")
            assert(hum and hum.Health>0,"alive required")
            hum.Health=0 -- Deliberate death input, never edits progression.
        elseif kind=="leave" then
            assert(p==primary and p:GetAttribute("RescuePhase")=="carrying","carry before leave")
            print("[BM-RESET] leaving with owned Egg2 userId="..p.UserId)
            p:Kick("BUILD MATE local leave/cleanup test completed")
        elseif kind=="reclaimed" then
            assert(p==observer and p:GetAttribute("RescuePets")==1 and p:GetAttribute("RescueCoins")==30,"observer reward")
            print("[BM-RESET] PASS released egg reclaimed by remaining player; one 30-coin reward")
            event:SetAttribute("AwaitingNewClient",true)
        elseif kind=="fail" then error("client reported failure: "..p.Name) end
    end)
    if not ok then warn("[BM-RESET] FAIL "..tostring(err)) end
end)
Players.PlayerRemoving:Connect(function(p)
    if p~=primary then return end
    task.delay(.3,function()
        assert(not Players:FindFirstChild(p.Name),"player still present")
        assert(world.Egg2.Transparency==0 and world.Egg2.ProximityPrompt.Enabled,"egg not released")
        removed=true
        print("[BM-RESET] PASS actual PlayerRemoving released owned egg")
        if observer then event:FireClient(observer,"reclaim") end
    end)
end)
print("[BM-RESET] server ready; session="..game:GetService("HttpService"):GenerateGUID(false))
