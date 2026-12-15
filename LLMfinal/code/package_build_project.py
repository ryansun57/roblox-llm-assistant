"""Package the Luau-only game kit and record exact source hashes."""
from pathlib import Path
import hashlib
import json
import zipfile
from build_project import ROOT,KIT,SOURCES,write_packages
from build_verification import verification_status

def main():
    write_packages()
    out=ROOT.parent/'output/game-build';out.mkdir(exist_ok=True,parents=True)
    dest=out/'BUILD_MATE_EggRescue_Luau_v0.9.7.zip'
    files=sorted(p for p in KIT.rglob('*') if p.is_file())
    manifest={'scope':'original Luau teaching prototype; see exact verification scope','verification':verification_status(),
              'files':{p.relative_to(KIT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,'EggRescue/'+p.relative_to(KIT).as_posix())
        z.write(ROOT/'evidence/egg-rescue-20261214/STATUS.txt','EggRescue/VERIFICATION_STATUS.txt')
        z.writestr('EggRescue/SOURCE_MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        z.writestr('EggRescue/OFFICIAL_SOURCES.json',json.dumps(SOURCES,ensure_ascii=False,indent=2))
        evidence=ROOT/'evidence/egg-rescue-20261214'
        for name in ('collection-runtime.txt','StudioCollectionSmoke.client.luau','collection-goal-verified.png','COLLECTION_STUDIO_RESULT.md','multiplayer-touch-runtime.txt','MULTIPLAYER_TOUCH_RESULT.md','multiplayer-final-verified.png','touch-landscape-before.png','touch-landscape-fixed.png','touch-portrait-fixed.png','touch-upgrade-verified.png','bank-cap-verified.png','RESET_LEAVE_RESULT.md','reset-leave-runtime.txt','rejoin-runtime.txt','reset-new-join.png','rejoin-new-server.png'):
            z.write(evidence/name,'EggRescue/verification/'+name)
    digest=hashlib.sha256(dest.read_bytes()).hexdigest()
    dest.with_suffix('.zip.sha256').write_text(digest+'  '+dest.name+'\n')
    print(json.dumps({'files':len(files),'bytes':dest.stat().st_size,'sha256':digest}))

if __name__=='__main__':main()
