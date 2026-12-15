local P = require("./Persistence")
local count = 0
local function check(x, label) assert(x,label); count+=1 end
local function copy(x)
    if type(x)~="table" then return x end
    local out={} for k,v in x do out[k]=copy(v) end return out
end
local now=1000
local store={data={}, calls=0, failures=0}
function store:UpdateAsync(key, callback)
    self.calls+=1
    if self.failures>0 then self.failures-=1; error("simulated unavailable") end
    local changed=callback(copy(self.data[key]))
    if changed==nil then return nil end
    self.data[key]=copy(changed);return copy(changed)
end
local function adapter(token)
    return P.new(store,{token=token,now=function()return now end,wait=function()end,ttl=180})
end
local defaults={coins=0,level=0,bank=0,collection={0,0,0},collectionGoalClaimed=false}
local a,b=adapter("server_A"),adapter("server_B")
local data,why=a:load(123,defaults)
check(data and why=="loaded" and data.coins==0,"missing key is new player")
check(not b:load(123,defaults),"other valid lease blocks load")
check(not a:load(123,defaults),"duplicate load rejected")
data.coins=90;data.collection={2,1,3};data.level=2;data.bank=12
check(a:save(123,data,false),"save and renew")
check(store.data.player_123.data.coins==90,"snapshot saved")
data.coins=91
check(store.data.player_123.data.coins==90,"snapshot does not alias live state")
check(a:save(123,data,true),"save and release")
check(not a:save(123,data,true),"release cannot save twice")
local restored=b:load(123,defaults)
check(restored and restored.coins==91 and restored.bank==12,"other session restores after release")
local state=P.restore(restored)
check(state.phase=="idle" and state.pets==6 and state.lastIncome==nil,"transient carry/clock excluded")
check(state.egg==nil and state.deadline==nil,"hatch ownership never persisted")
local invalid=copy(state);invalid.coins=-1
check(not b:save(123,invalid,false),"negative coins rejected")
invalid.coins=0/0
check(not b:save(123,invalid,false),"NaN rejected")
invalid=copy(state);invalid.collection[2]=1.5
check(not b:save(123,invalid,false),"fractional collection rejected")
invalid=copy(state);invalid.level=4
check(not b:save(123,invalid,false),"level above cap rejected")
store.data.player_456={schema=99,data=defaults}
check(not a:load(456,defaults),"future/corrupt schema blocks load")
check(not a:save(456,defaults,true),"failed load never overwrites")
check(store.data.player_456.schema==99,"original corrupt record preserved")
store.failures=3
check(not a:load(789,defaults),"API failure is not a new player")
check(not a:save(789,defaults,true) and store.data.player_789==nil,"failed load cannot write defaults")
store.failures=1
check(a:load(789,defaults),"bounded retry can recover")
now+=181
check(not b:save(123,state,false),"expired owner cannot save")
check(a:load(123,defaults),"new session acquires expired lease")
check(not b:save(123,state,true),"old session cannot overwrite new owner")
store.failures=3
local ok,reason=a:save(123,state,false)
check(not ok and reason=="save_failed_or_unknown","write failure not reported as success")
check(a:save(123,state,true),"save can retry after service recovery")
check(not a:load(-2,defaults),"Studio simulated negative IDs require fake store only")
print("PASS "..count.." persistence adapter checks; fake store only, no Roblox DataStore execution")
