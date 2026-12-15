"""Optional storage module tests; never claims actual cloud or Studio persistence."""
import subprocess
import unittest
from build_project import ROOT,KIT,FILES,studio_document
from build_delivery import bundle_bytes
from build_verification import verification_status
from build_project import SOURCES
import io
import zipfile

class PersistenceExtensionTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/'.tools/luau/luau.exe').is_file(),'Official Luau CLI not installed')
    def test_failure_paths_and_session_leases_against_fake_store(self):
        result=subprocess.run([str(ROOT/'.tools/luau/luau.exe'),str(KIT/'extensions/persistence/test_persistence.luau')],capture_output=True,encoding='utf-8',timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('27 persistence adapter checks',result.stdout)
        self.assertIn('fake store only',result.stdout)

    def test_optional_code_is_delivered_but_not_installed_in_verified_game(self):
        with zipfile.ZipFile(io.BytesIO(bundle_bytes(KIT,FILES,SOURCES,studio_document,verification_status()))) as archive:
            self.assertIn('EggRescue/extensions/persistence/Persistence.luau',archive.namelist())
            self.assertIn('EggRescue/extensions/persistence/README.md',archive.namelist())
            self.assertNotIn('require(script.Parent.Persistence)',archive.read('EggRescue/Server.server.luau').decode())

if __name__=='__main__':unittest.main()
