"""Create a portable v0.8 handoff, preserving earlier releases."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
FILES=('index.html','START_APP.cmd','START_GUIDE.cmd','CONNECT_MODEL.cmd','UPDATE_TRENDS.cmd','README.md',
       'guide-core.js','app-v06.js','style.css','template.html','build.py','curriculum.py','curriculum_extra.py',
       'curriculum_variants.py','catalog_config.py','fetch_catalog.py','fetch_public.py','chat-engine.js','conversation-ui.js',
       'response_text.py','response-text.js','director_knowledge.py','director_chat.py','code_examples.py','chat_server.py','test_director.py','test_ui_contract.py','test_rule_integration.py','fetch_egg_results.py','FETCH_EGG_RESULTS.cmd',
       'export-prompts.cjs','test_guide.cjs','test_chat.cjs','test_response_text.py','test_response_text.cjs','audit_current_site.py','live_conversation_probe.py','serve.py','package_guide.py')

def main():
    entries={}
    def add(p,name):entries['BUILD_MATE_GUIDE/'+name]=p.read_bytes()
    for name in FILES:add(ROOT/name,name)
    for name in ('connect_model.py','remote_model_server.py','serve.py','start_model.sh'):
        add(ROOT/'model-bridge'/name,'model-bridge/'+name)
    for directory in ('assets','data','screenshots/v06','evidence/v06','screenshots/v08','evidence/egg-lora-v1','evidence/site-audit-20261125','rule_support','prompts','full-guides'):
        for p in sorted((ROOT/directory).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:add(p,p.relative_to(ROOT).as_posix())
    entries['START_HERE.txt']=('BUILD MATE v0.8 — 기존 사이트 통합판\n\n'
        '전체 ZIP을 압축 해제하고 BUILD_MATE_GUIDE/START_APP.cmd를 실행합니다. Windows Python 3과 기존 Ubuntu 모델 연결이 필요합니다.\n'
        '기존 목록 10개 유형·50개 게임을 유지합니다.\n'
        '대화하기 → 대화 방식 → Steal An Egg 규칙 해석 · 발표용을 선택하세요.\n'
        '기존 기획·제작 대화 · 전체 게임 모드도 유지합니다.\n'
        '실제 모델은 현재 기본 Qwen입니다. 학습 후보는 고정 평가 13/20으로 적용을 보류했습니다.\n'
        'evidence/egg-lora-v1/ERROR_ANALYSIS.md에서 실제 학습 결과와 오답을 확인하세요.\n'
        '만들기 탭은 아직 미구현입니다. 새 학습은 이번 통합 작업에서 시작하지 않았습니다.\n'
        '이미지·접속자 자료는 저장된 관측값입니다. 원작 내부 규칙이나 실제 유지율을 측정한 DB가 아닙니다.\n').encode('utf-8-sig')
    manifest={'version':'0.8.0','created_utc':datetime.now(timezone.utc).isoformat(),
        'scope':'Preserves the existing 10-type/50-game site and integrates a Steal An Egg rule-classification conversation mode plus aligned demo roadmap. Includes retrieved v1 evaluation responses and error analysis. Held adapter is not enabled; no new training started. Make tab remains future work.',
        'files':[{'path':name,'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest()} for name,blob in sorted(entries.items())]}
    entries['PACKAGE_MANIFEST.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
    out=ROOT.parent/'BUILD_MATE_GUIDE_v0.8.zip'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,blob in sorted(entries.items()):z.writestr(name,blob)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for r in manifest['files']:assert hashlib.sha256(z.read(r['path'])).hexdigest()==r['sha256']
    digest=hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix('.zip.sha256').write_text(digest+'  '+out.name+'\n',encoding='ascii')
    print(json.dumps({'path':str(out),'bytes':out.stat().st_size,'files':len(entries),'sha256':digest,'verified':True},indent=2))

if __name__=='__main__':main()
