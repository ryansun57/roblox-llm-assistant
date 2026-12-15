-- Studio local server Command Bar ONLY. Ephemeral test coordination.
-- No production scripts, currency, ownership or game phases are modified.
local RS = game:GetService("ReplicatedStorage")
assert(not RS:FindFirstChild("BMStudioTest"), "Test coordinator already running")
local remote = Instance.new("RemoteEvent")
remote.Name = "BMStudioTest"
remote.Parent = RS
local ready, done = {}, {}
local started = false
remote.OnServerEvent:Connect(function(player, kind)
    if kind == "ready" then
        ready[player] = true
        local n = 0
        for _ in ready do n += 1 end
        if n == 2 and not started then
            started = true
            print("[BM-MULTI] both clients ready; issuing simultaneous pickup")
            remote:FireAllClients("race")
            task.delay(1.5, function()
                local carrying = 0
                for p in ready do if p:GetAttribute("RescuePhase") == "carrying" then carrying += 1 end end
                if carrying ~= 1 then warn("[BM-MULTI] FAIL exclusive pickup count=" .. carrying); return end
                print("[BM-MULTI] PASS same egg has exactly one carrier")
                remote:FireAllClients("deliver")
            end)
        end
    elseif kind == "done" then
        done[player] = true
        local count, coins, pets = 0, 0, 0
        for p in done do
            count += 1
            coins += p:GetAttribute("RescueCoins") or 0
            pets += p:GetAttribute("RescuePets") or 0
        end
        if count == 2 then
            assert(coins == 50 and pets == 2, "[BM-MULTI] FAIL aggregate rewards")
            for p in done do
                assert(p:GetAttribute("RescuePets") == 1, "[BM-MULTI] FAIL pet ownership")
                print("[BM-MULTI] player=" .. p.Name .. " coins=" .. p:GetAttribute("RescueCoins") .. " pets=1")
            end
            print("[BM-MULTI] COMPLETE two clients, exclusive pickup, isolated rewards; total coins=50 pets=2")
        end
    elseif kind == "fail" then
        warn("[BM-MULTI] FAIL client=" .. player.Name)
    end
end)
print("[BM-MULTI] coordinator ready; waiting for two client drivers")
