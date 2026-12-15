-- Optional server-only extension. NOT installed or enabled in the verified Stage6 game.
-- Dependency injection lets the same state/lock rules run against a fake store in Luau CLI.
local Persistence = {}
local function integer(v, maximum)
    return type(v) == "number" and v == v and v >= 0 and v <= maximum and v % 1 == 0
end
local function snapshot(s)
    if type(s) ~= "table" or not integer(s.coins, 1000000000) or not integer(s.level, 3)
        or not integer(s.bank, 500) or type(s.collectionGoalClaimed) ~= "boolean" or type(s.collection) ~= "table" then return nil end
    local counts = {}
    for i = 1, 3 do
        if not integer(s.collection[i], 1000000) then return nil end
        counts[i] = s.collection[i]
    end
    if #s.collection ~= 3 then return nil end
    return {coins=s.coins, level=s.level, bank=s.bank, collection=counts, collectionGoalClaimed=s.collectionGoalClaimed}
end
local function valid(record)
    if type(record) ~= "table" or record.schema ~= 1 or not snapshot(record.data) then return false end
    if record.lock ~= nil and (type(record.lock) ~= "table" or type(record.lock.token) ~= "string"
        or not integer(record.lock.expires, 100000000000)) then return false end
    return true
end
function Persistence.new(store, options)
    assert(type(store) == "table" or typeof(store) == "Instance", "DataStore adapter required")
    assert(type(options.token) == "string" and #options.token > 0, "Unique server/session token required")
    local self = {store=store, token=options.token, now=options.now or os.time,
        wait=options.wait or task.wait, ttl=options.ttl or 180, handles={}, loading={}, attempts=options.attempts or 3}
    assert(self.ttl >= 60 and self.attempts >= 1 and self.attempts <= 3, "Bounded lease/retries required")
    local function update(key, transform)
        for attempt=1,self.attempts do
            local ok, result = pcall(function() return self.store:UpdateAsync(key, transform) end)
            if ok then return true, result end
            if attempt < self.attempts then self.wait(attempt) end
        end
        return false, nil
    end
    function self:load(userId, defaults)
        if not integer(userId, 100000000000) or userId == 0 then return nil, "invalid_user" end
        local key = "player_" .. userId
        if self.handles[key] or self.loading[key] then return nil, "already_loaded" end
        local initial = snapshot(defaults)
        if not initial then return nil, "invalid_defaults" end
        self.loading[key]=true
        local reason = "load_failed"
        local ok, result = update(key, function(old)
            if old == nil then old = {schema=1, data=initial} end
            if not valid(old) then reason="invalid_record"; return nil end
            if old.lock and old.lock.token ~= self.token and old.lock.expires > self.now() then reason="locked"; return nil end
            return {schema=1, data=snapshot(old.data), lock={token=self.token, expires=self.now()+self.ttl}}
        end)
        self.loading[key]=nil
        if not ok then return nil, "load_failed" end
        if not result or not result.lock or result.lock.token ~= self.token then return nil, reason end
        local data = snapshot(result.data)
        self.handles[key] = {busy=false}
        return data, "loaded"
    end
    function self:save(userId, state, release)
        local key = "player_" .. tostring(userId)
        local handle = self.handles[key]
        if not handle then return false, "not_loaded" end
        if handle.busy then return false, "busy" end
        local data = snapshot(state)
        if not data then return false, "invalid_state" end
        handle.busy = true
        local reason = "lease_lost"
        local ok, result = update(key, function(old)
            if not valid(old) or not old.lock or old.lock.token ~= self.token or old.lock.expires <= self.now() then return nil end
            return {schema=1, data=data, lock=not release and {token=self.token, expires=self.now()+self.ttl} or nil}
        end)
        handle.busy = false
        if not ok then return false, "save_failed_or_unknown" end
        if not result then self.handles[key]=nil; return false, reason end
        if release then self.handles[key]=nil end
        return true, "saved"
    end
    return self
end
function Persistence.restore(data)
    local result = snapshot(data)
    if not result then return nil end
    result.phase = "idle"; result.egg=nil; result.deadline=nil; result.lastIncome=nil
    result.pets = result.collection[1]+result.collection[2]+result.collection[3]
    return result
end
return Persistence
