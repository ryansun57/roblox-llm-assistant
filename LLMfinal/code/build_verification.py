"""Only show Studio verification for the exact Luau sources that were tested."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
NAMES=('Config.luau','Core.luau','World.luau','Server.server.luau','Client.client.luau')
def source_hashes():
    return {name:hashlib.sha256((ROOT/'game-kit/egg-rescue'/name).read_bytes()).hexdigest() for name in NAMES}
def verification_status():
    p=ROOT/'data/build_verification.json'
    if not p.exists():return {'status':'not_playtested','summary':'Studio 실제 플레이 확인 예정','checks':[],'pending':['1인 플레이','2인 플레이','터치 입력']}
    data=json.loads(p.read_text(encoding='utf-8'))
    if data.get('source_sha256')!=source_hashes():
        return {'status':'changed_since_test','summary':'코드 변경 후 재검사 필요','checks':[],'pending':['현재 코드의 Studio 재검사']}
    return data
