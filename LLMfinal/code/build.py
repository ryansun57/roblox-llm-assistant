"""Build the image-led, self-contained guide. No LLM call during normal browsing."""
import base64
from build_project import project_data,write_packages
from datetime import datetime,timezone
import json
from pathlib import Path
from rule_support.curriculum import align as align_egg_rule_guide
from curriculum import GUIDES
from curriculum_extra import EXTRA_GUIDES
from curriculum_variants import VARIANTS
from catalog_config import AMBIGUOUS_NAMES
from director_knowledge import SYSTEM, TYPE_ANALYSIS, DOCS as DIRECTOR_DOCS, build_knowledge

ROOT=Path(__file__).resolve().parent
DOCS=[
 {'title':'서버·클라이언트와 RemoteEvent','url':'https://create.roblox.com/docs/scripting/events/remote'},
 {'title':'Studio 테스트 모드','url':'https://create.roblox.com/docs/studio/testing-modes'},
 {'title':'DataStore와 테스트용 경험','url':'https://create.roblox.com/docs/cloud-services/data-stores'}]

def build():
    write_packages()
    snapshot=json.loads((ROOT/'data/popular_snapshot.json').read_text(encoding='utf-8'))
    games=[]
    for source in snapshot['games']:
        info={**GUIDES,**EXTRA_GUIDES}[source['slug']]
        image=base64.b64encode((ROOT/source['image_path']).read_bytes()).decode()
        games.append({**source,**info,'image_data':'data:image/png;base64,'+image})
    games.sort(key=lambda g:g['playing'],reverse=True)
    catalog=snapshot['catalog']
    variants={}
    for key,info in VARIANTS.items():
        source=next(r for r in catalog if r.get('variant')=='breakables')
        image=base64.b64encode((ROOT/'assets/petcollect.png').read_bytes()).decode()
        variants[key]={**source,**info,'slug':key,'image_data':'data:image/png;base64,'+image}
    data={'version':'0.9.7','director':{'system':SYSTEM,'type_analysis':TYPE_ANALYSIS},'built_utc':datetime.now(timezone.utc).isoformat(),
        'observed_utc':snapshot['observed_utc'],'selection':snapshot['selection'],
        'limitations':snapshot['limitations'],'games':games,'variants':variants,'catalog':catalog,
        'egg_evaluation':json.loads((ROOT/'data/egg_evaluation.json').read_text(encoding='utf-8')),'egg_rule_guide':align_egg_rule_guide(next(g for g in games if g['slug']=='base')),'ambiguous_names':AMBIGUOUS_NAMES,'docs':DOCS+DIRECTOR_DOCS,
        'curriculum_provenance':'AI가 사전 작성하고 구조 검사를 한 학습용 안내. 원본 게임 내부 구현·소스가 아님. 각 단계의 실제 Studio 구현·실행은 별도 검증 필요.',
        'deferred_features':['사용 플랜별 모델 추천은 후순위로 보류. 현재 구현 완료로 표시하지 않음.']}
    (ROOT/'data/guides.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (ROOT/'data/game_knowledge.jsonl').open('w',encoding='utf-8') as f:
        for r in catalog:
            f.write(json.dumps({**r,'purpose':'retrieval_knowledge_not_weight_training','classification':'editorial_type_and_alias_mapping'},ensure_ascii=False)+'\n')
    knowledge=build_knowledge(catalog)
    with (ROOT/'data/director_knowledge.jsonl').open('w',encoding='utf-8') as f:
        for row in knowledge:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    raw=json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
    page=(ROOT/'template.html').read_text(encoding='utf-8')
    for marker,filename in [('/*__BUILD_JS__*/','build-workbench.js'),('/*__BUILD_CSS__*/','build-workbench.css'),('/*__CSS__*/','style.css'),('/*__CORE__*/','guide-core.js'),('/*__CHAT__*/','chat-engine.js'),('/*__APP__*/','app-v06.js'),('/*__ANSWER_TEXT__*/','response-text.js'),('/*__CHAT_ROUTING__*/','chat-routing.js'),('/*__BUILD_CONVERSATION__*/','build-conversation.js'),('/*__CHAT_UI__*/','conversation-ui.js')]:
        page=page.replace(marker,(ROOT/filename).read_text(encoding='utf-8'))
    page=page.replace('</style>',(ROOT/'theme-editorial.css').read_text(encoding='utf-8')+'</style>',1)
    page=page.replace('/*__BUILD_DATA__*/','window.BUILD_PROJECT='+json.dumps(project_data(),ensure_ascii=False).replace('<','\\u003c')+';')
    page=page.replace('/*__DATA__*/','window.GUIDE_DATA='+raw+';')
    (ROOT/'index.html').write_text(page,encoding='utf-8')
    print(json.dumps({'games':len(games),'steps':sum(len(g['steps']) for g in games),'html_bytes':len(page.encode('utf-8'))}))

if __name__=='__main__':build()
