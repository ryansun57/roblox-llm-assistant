"""Delivery integrity and Luau installer rollback tests (not Roblox runtime tests)."""
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from build_delivery import installer, source_files, lua_string, bundle_bytes, RELEASE_CHECKS, diagnostics
from build_project import ROOT, KIT, FILES, SOURCES, studio_document, project_data
from build_verification import verification_status

MOCK = r'''
local failSourceAt, sourceWrites, playing = 0, 0, false
local function node(className)
    local values = {ClassName = className, Name = className, children = {}, attributes = {}}
    local object = {}
    function object:FindFirstChild(name)
        for _, child in values.children do if child.Name == name then return child end end
        return nil
    end
    function object:SetAttribute(k,v) values.attributes[k] = v end
    function object:Destroy()
        local parent = values.Parent
        if parent then
            for i, child in parent.children do
                if child == object then table.remove(parent.children,i); break end
            end
        end
        values.Parent = nil
        values.destroyed = true
    end
    return setmetatable(object, {
        __index = function(_,k) return values[k] end,
        __newindex = function(_,k,v)
            if k == "Source" then
                sourceWrites += 1
                if failSourceAt > 0 and sourceWrites == failSourceAt then error("mock Source permission error") end
            end
            values[k] = v
            if k == "Parent" and v then table.insert(v.children,object) end
        end,
    })
end
local services = {}
for _, name in {"ReplicatedStorage", "ServerScriptService", "StarterPlayer"} do services[name] = node(name) end
local starter = node("StarterPlayerScripts"); starter.Parent = services.StarterPlayer
services.RunService = {IsRunning = function() return playing end}
local game = {GetService = function(_,name) return assert(services[name]) end}
local workspace = node("Workspace")
local Instance = {new = node}
local function execute(text)
    local chunk = assert(loadstring(text))
    setfenv(chunk, setmetatable({game=game, workspace=workspace, Instance=Instance}, {__index=getfenv()}))
    return pcall(chunk)
end
'''


class DeliveryTests(unittest.TestCase):
    def test_bundle_reproduces_sources_and_manifest(self):
        raw = bundle_bytes(KIT, FILES, SOURCES, studio_document, verification_status())
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(all('..' not in Path(n).parts for n in z.namelist()))
            manifest = json.loads(z.read('EggRescue/SOURCE_MANIFEST.json'))
            for name, digest in manifest['files'].items():
                self.assertEqual(hashlib.sha256(z.read('EggRescue/'+name)).hexdigest(), digest)
            for name in FILES:
                self.assertEqual(z.read('EggRescue/'+name), (KIT/name).read_bytes())
            for stage in range(1,7):
                self.assertEqual(z.read(f'EggRescue/studio/EggRescue_Stage{stage}.rbxlx'),studio_document(stage))
                self.assertEqual(z.read(f'EggRescue/installers/Install_Stage{stage}.luau').decode(),installer(KIT,stage))
        self.assertEqual(base64.b64decode(project_data()['delivery']['bundle']), raw)

    def test_release_ids_and_installers_have_no_external_execution(self):
        self.assertEqual(len(set(x[0] for x in RELEASE_CHECKS)),12)
        for stage in range(1,7):
            code=installer(KIT,stage)
            self.assertIn('RunService:IsRunning()',code)
            self.assertIn('local ok, problem = pcall',code)
            for source in source_files(KIT,stage).values():self.assertIn(lua_string(source),code)
            for unwanted in ('HttpGet','GetAsync','loadstring','require(123','ProcessReceipt'):
                self.assertNotIn(unwanted,code)
        for stage in (True,0,7,'6'):
            with self.assertRaises(ValueError):installer(KIT,stage)

    @unittest.skipUnless((ROOT/'.tools/luau/luau.exe').is_file(),'Official Luau CLI required')
    def test_installer_success_collision_play_and_rollback_in_luau_mock(self):
        body=MOCK+'\nlocal install = '+lua_string(installer(KIT,6))+'\n'
        body+='''
playing = true
assert(not execute(install)); assert(#services.ReplicatedStorage.children == 0)
playing = false
failSourceAt = 3
assert(not execute(install)); assert(#services.ReplicatedStorage.children == 0)
assert(#services.ServerScriptService.children == 0 and #starter.children == 0)
failSourceAt = 0
assert(execute(install))
local config = services.ReplicatedStorage:FindFirstChild("EggRescue"):FindFirstChild("Config")
assert(config.ClassName == "ModuleScript" and string.find(config.Source,"Stage = 6",1,true))
assert(#services.ServerScriptService:FindFirstChild("EggRescue").children == 3)
assert(starter:FindFirstChild("EggRescueClient").ClassName == "LocalScript")
local before = config.Source
assert(not execute(install)); assert(config.Source == before)
assert(#services.ReplicatedStorage.children == 1 and #starter.children == 1)
'''
        # Leading newline and arbitrary long-string closing sequences survive exactly.
        unusual='\n]] ]=] ]==] <script> 한국어'
        body+='local exact = '+lua_string(unusual)+'\nassert(#exact == '+str(len(unusual.encode()))+')\n'
        body+='assert(execute('+lua_string(diagnostics())+'))\nprint("PASS delivery mock: play guard, Source rollback, paths, no overwrite; NOT Studio execution")\n'
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path=Path(tmp)/'installer_mock.luau';path.write_text(body,encoding='utf-8')
            r=subprocess.run([str(ROOT/'.tools/luau/luau.exe'),str(path)],capture_output=True,encoding='utf-8',timeout=20)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn('PASS delivery mock',r.stdout)


if __name__=='__main__':unittest.main(verbosity=2)
