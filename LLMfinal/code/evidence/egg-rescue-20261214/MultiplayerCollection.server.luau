-- Studio TWO-CLIENT local server Command Bar. Ephemeral coordination only.
local RunService=game:GetService("RunService")
assert(RunService:IsStudio() and RunService:IsServer(),"Studio local server only")
local RS=game:GetService("ReplicatedStorage")
assert(not RS:FindFirstChild("BMCollectionTest"),"Coordinator already installed")
local event=Instance.new("RemoteEvent");event.Name="BMCollectionTest";event.Parent=RS
local ready,done,expected={},{},{}
local started=false
local first,second=nil,nil
local phase="ready"
local function count(t) local n=0;for _ in t do n+=1 end;return n end
local function fail(message) warn("[BM-MULTI-COLLECTION] FAIL "..message) end
local function verifyIncome()
    local a,b=first,second
    if not (a:GetAttribute("RescueBank")>0 and b:GetAttribute("RescueBank")>0) then
        fail("missing online income");return
    end
    assert(a:GetAttribute("RescueIncome")==1 and b:GetAttribute("RescueIncome")==2,"rate isolation")
    print("[BM-MULTI-COLLECTION] PASS independent income rates and banks")
    phase="collect_a"
    event:SetAttribute("OtherCoins",b:GetAttribute("RescueCoins"))
    event:SetAttribute("FirstCoins",a:GetAttribute("RescueCoins"))
    event:FireClient(a,"collect")
end
event.OnServerEvent:Connect(function(player,kind)
    if kind=="ready" and phase=="ready" then
        ready[player]=true
        if count(ready)==2 and not started then
            started=true
            print("[BM-MULTI-COLLECTION] both clients ready; simultaneous same-egg attempt")
            event:FireAllClients("race")
            task.delay(1.8,function()
                local carriers=0
                for p in ready do
                    if p:GetAttribute("RescuePhase")=="carrying" then carriers+=1;first=p;expected[p]=20
                    else second=p;expected[p]=30 end
                end
                if carriers~=1 then fail("exclusive pickup carriers="..carriers);return end
                print("[BM-MULTI-COLLECTION] PASS same egg exactly one carrier")
                phase="deliver";event:FireAllClients("deliver")
            end)
        end
    elseif kind=="done" and phase=="deliver" then
        done[player]=true
        assert(player:GetAttribute("RescuePets")==1 and player:GetAttribute("RescueCoins")==expected[player],"player reward mismatch")
        if count(done)==2 then
            assert(first:GetAttribute("RescuePet1")==1 and first:GetAttribute("RescuePet2")==0,"first collection")
            assert(second:GetAttribute("RescuePet1")==0 and second:GetAttribute("RescuePet2")==1,"second collection")
            print("[BM-MULTI-COLLECTION] PASS isolated coins, pets and species collections")
            phase="income";task.delay(12,verifyIncome)
        end
    elseif kind=="collected" and phase=="collect_a" and player==first then
        assert(first:GetAttribute("RescueCoins")>event:GetAttribute("FirstCoins"),"first payout missing")
        assert(second:GetAttribute("RescueCoins")==event:GetAttribute("OtherCoins"),"first collection changed other balance")
        print("[BM-MULTI-COLLECTION] PASS first payout leaves other balance untouched")
        phase="collect_b";event:SetAttribute("FirstCoins",first:GetAttribute("RescueCoins"));event:SetAttribute("OtherCoins",second:GetAttribute("RescueCoins"));event:FireClient(second,"collect")
    elseif kind=="collected" and phase=="collect_b" and player==second then
        assert(second:GetAttribute("RescueCoins")>event:GetAttribute("OtherCoins"),"second payout missing")
        assert(first:GetAttribute("RescueCoins")==event:GetAttribute("FirstCoins"),"second collection changed first balance")
        assert(first:GetAttribute("RescuePets")==1 and second:GetAttribute("RescuePets")==1,"pet mixup")
        phase="complete"
        print("[BM-MULTI-COLLECTION] COMPLETE exclusive pickup, isolated rewards/collections/income and both payouts")
    elseif kind=="fail" then fail(player.Name) end
end)
print("[BM-MULTI-COLLECTION] coordinator ready")
