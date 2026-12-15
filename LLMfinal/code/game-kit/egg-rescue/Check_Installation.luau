-- READ-ONLY Studio Command Bar check; does not change the place.
do
assert(not game:GetService("RunService"):IsRunning(), "Stop Play and run this in the edit-mode Command Bar.")
local checks = {
    {"ReplicatedStorage", "EggRescue", "Config", "ModuleScript"},
    {"ServerScriptService", "EggRescue", "Core", "ModuleScript"},
    {"ServerScriptService", "EggRescue", "World", "ModuleScript"},
    {"ServerScriptService", "EggRescue", "Server", "Script"},
    {"StarterPlayer", "StarterPlayerScripts", "EggRescueClient", "LocalScript"},
}
local passed = 0
for _, row in checks do
    local parent = game:GetService(row[1]):FindFirstChild(row[2])
    local object = parent and parent:FindFirstChild(row[3])
    local path = row[1] .. "/" .. row[2] .. "/" .. row[3]
    if object and object.ClassName == row[4] and #object.Source > 0 then
        passed += 1
        print("[BM-CHECK] OK " .. path .. " (" .. row[4] .. ")")
        if row[3] == "Config" then
            print("[BM-CHECK] Stage=" .. (string.match(object.Source, "Stage%s*=%s*(%d+)") or "unknown"))
        end
    else
        warn("[BM-CHECK] MISSING/WRONG TYPE/EMPTY: " .. path .. " expected " .. row[4])
    end
end
print("[BM-CHECK] Structure " .. passed .. "/5. This checks installation only, NOT gameplay or multiplayer.")
end
