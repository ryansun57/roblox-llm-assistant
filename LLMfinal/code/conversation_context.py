"""Bounded user-declared state and auditable lexical source selection.

This is a first retrieval layer, not an embedding model or learned interpreter.
Assistant replies never become confirmed project facts.
"""
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent
FEATURES={'storage':r'저장|datastore|GetAsync|SetAsync', 'hatching':r'부화',
          'stealing':r'약탈|뺏|훔치', 'trading':r'거래', 'payment':r'결제|과금',
          'placement':r'배치|갖다\s*놓|갖다놓', 'income':r'수입|돈\s*들어|돈들어',
          'protection':r'보호', 'combat':r'몬스터|전투|보스'}
LABELS={'storage':'영속 저장','hatching':'부화','stealing':'약탈','trading':'거래','payment':'결제',
        'placement':'알 배치','income':'수입','protection':'초보 보호','combat':'몬스터 전투'}
TOPICS={'S01':r'접속|몇\s*명|몇명|인기|순위|트렌드|급상승|리텐션|D1|D7',
        'S02':r'처음|시작|뭐부터|루프|단계|범위|알|기지|슬롯',
        'S03':r'RemoteEvent|OnServerEvent|FireServer|서버|클라이언트|LocalPlayer|거리|스터드|코드|스크립트|악용',
        'S04':r'수익화|BM|게임패스|상품|과금|결제|구매|외형|ProcessReceipt',
        'S05':r'저장|로드|datastore|GetAsync|SetAsync|UpdateAsync',
        'S06':r'몰입|리텐션|이탈|루프|성장|경제|인플레이션|업그레이드|강화|보호|수입|재미|비평',
        'S07':r'로그인|비밀번호|API\s*키|권한|게시|붙여|어디|파일|수정했|테스트.*통과'}

def clean_text(value,limit):
    if not isinstance(value,str):return ''
    # Do not carry accidentally pasted credential-shaped values into project state.
    value=re.sub(r'\b(?:sk-|ghp_|github_pat_)[A-Za-z0-9_-]+','[비밀 값 제외]',value)
    value=re.sub(r'(?i)(비밀번호|password|api[_ ]?key|token)\s*[:=]\s*\S+',r'\1=[비밀 값 제외]',value)
    return value[:limit]

def validate_state(raw):
    if raw is None:return {'version':1,'features':{},'constraints':{}}
    if not isinstance(raw,dict):raise ValueError('프로젝트 대화 상태 형식을 확인하세요.')
    out={'version':1,'features':{},'constraints':{}}
    for key in ('goal','topic','target_game'):
        if key in raw:
            if not isinstance(raw[key],str) or len(raw[key])>500:raise ValueError('프로젝트 상태가 너무 길거나 올바르지 않습니다.')
            out[key]=clean_text(raw[key],500)
    features=raw.get('features',{});constraints=raw.get('constraints',{})
    if not isinstance(features,dict) or not isinstance(constraints,dict):raise ValueError('기능 상태 형식을 확인하세요.')
    for key,value in features.items():
        if key not in FEATURES or value not in ('requested','deferred','excluded'):raise ValueError('알 수 없는 기능 상태입니다.')
        out['features'][key]=value
    for key,value in constraints.items():
        if key not in ('protection_seconds','protection_once'):raise ValueError('알 수 없는 프로젝트 조건입니다.')
        if key=='protection_seconds' and (type(value) is not int or not 0<=value<=86400):raise ValueError('보호 시간을 확인하세요.')
        if key=='protection_once' and type(value) is not bool:raise ValueError('보호 횟수 조건을 확인하세요.')
        out['constraints'][key]=value
    return out

def update_state(raw,history,question):
    state=validate_state(raw)
    # Replaying user messages in order is deterministic; newest explicit decision wins.
    prior=[] if raw is not None else [m['content'] for m in history if m['role']=='user']
    for text in prior+[question]:
        text=clean_text(text,1600)
        if re.search(r'몬스터|보스',text) and re.search(r'바꿀|바꿔|아니|대신',text):
            state['goal']=text[:500];state['target_game']='pet_combat'
            for key in ('placement','income','hatching','stealing'):state['features'].pop(key,None)
            state['constraints']={};state['topic']='combat'
        elif re.search(r'만들(?:고|래|어|\s*거)|개발.*게임',text) and not state.get('goal'):
            state['goal']=text[:500]
        if re.search(r'steal\s*an\s*egg|스틸\s*언?\s*에그',text,re.I):state['target_game']='steal_an_egg'
        clauses=re.split(r'[.!?。\n,]|(?:하고|하고서)\s*',text)
        for clause in clauses:
            # A question/hypothesis is not a decision. Prevent "저장 빼면 안 돼?"
            # and "보호를 30초로 하면 어떨까" from silently changing the state.
            if re.search(r'어떨|할까|될까|해도|하면|빼면|넣으면|왜|할\s*수',clause):continue
            for key,pattern in FEATURES.items():
                if not re.search(pattern,clause,re.I):continue
                match=re.search(pattern,clause,re.I)
                after=clause[match.end():]
                if re.search(r'했|하기로|보류',after) and re.search(r'이제|지금',after):
                    after=re.split(r'이제|지금',after)[-1]
                next_feature=re.search('|'.join('(?:'+p+')' for k,p in FEATURES.items() if k!=key),after,re.I)
                if next_feature:after=after[:next_feature.start()]
                if re.search(r'나중|다음에|담에|미루|보류',after):value='deferred'
                elif re.search(r'빼|제외|안\s*할|없애|하지\s*마|말고',after):value='excluded'
                elif re.search(r'만들|추가|먼저|구현|해\s*줘|해줘|할게|하자',after):value='requested'
                else:continue
                state['features'][key]=value
        # "그거 빼줘" can refer to the last user topic, never an assistant invention.
        explicit=[key for key,p in FEATURES.items() if re.search(p,text,re.I)]
        referred=explicit[0] if len(explicit)==1 else state.get('topic')
        if re.search(r'그거|그걸',text) and re.search(r'빼|제외',text) and not re.search(r'빼면|해도|할까|될까',text) and referred in FEATURES:
            state['features'][referred]='excluded'
        protection='protection' in explicit or (not explicit and state.get('topic')=='protection')
        if protection and not re.search(r'어떨|할까|될까|해도|하면|왜',text):
            seconds=re.findall(r'(\d{1,5})\s*초',text)
            if seconds and int(seconds[-1])<=86400:state['constraints']['protection_seconds']=int(seconds[-1])
            if re.search(r'한\s*번|1\s*회',text):state['constraints']['protection_once']=True
            if re.search(r'여러\s*번|매\s*접속',text) and re.search(r'바꿔|변경|하자|해줘',text):state['constraints']['protection_once']=False
        if explicit:state['topic']=explicit[-1]
    return state

def select_sources(question,state,limit=3):
    """Curated lexical routing over seven seeds. No oracle labels or answer rubric."""
    documents=json.loads((ROOT/'data/conversation_sources.json').read_text(encoding='utf-8'))['documents']
    scored=[]
    query=question
    if re.search(r'그거|그걸|그\s*보호|이어서|더\s*자세',question):
        query+=' '+{'protection':'보호','storage':'저장','combat':'몬스터 전투'}.get(state.get('topic'),'')
    for doc in documents:
        sid=doc['id']
        # Live site already supplies its selected game's dated catalog snapshot.
        # Never inject the three-game experiment snapshot into unrelated requests.
        if sid=='S01':continue
        if sid=='S02' and state.get('target_game')!='steal_an_egg':continue
        if sid=='S05' and state.get('features',{}).get('storage') in ('deferred','excluded') and re.search(r'빼|제외|나중|보류',question):continue
        score=len(re.findall(TOPICS[sid],query,re.I))
        if score:scored.append((score,doc))
    scored.sort(key=lambda pair:(-pair[0],pair[1]['id']))
    return [{**doc,'selection_score':score} for score,doc in scored[:limit]]

def prepare_context(question,history,raw_state=None,target_game=''):
    state=update_state(raw_state,history,question)
    if not state.get('target_game') and target_game:state['target_game']=target_game
    docs=select_sources(question,state)
    return {'project_state':state,'documents':docs,'retrieval_method':'curated_lexical_v1_not_embedding',
            'state_provenance':'user_declared_not_verified_execution'}

def state_summary(state):
    statuses={'requested':'현재 요청 범위','deferred':'나중에 진행, 지금 구현하지 않음','excluded':'이번 범위에서 제외'}
    lines=['현재 사용자 목표: '+state.get('goal','미확정')]
    lines += [LABELS[k]+': '+statuses[v] for k,v in state['features'].items()]
    c=state['constraints']
    if 'protection_seconds' in c:lines.append('보호 시간: '+str(c['protection_seconds'])+'초')
    if 'protection_once' in c:lines.append('보호 지급: 한 번만' if c['protection_once'] else '보호 1회 제한: 해제')
    return '\n'.join(lines)

def decision_confirmation(question,before,after):
    """Confirm only unambiguous edit commands, never answer design questions."""
    if re.search(r'코드|스크립트|분석|비평|이유|설명|어떨|할까|될까|하면|빼면|해도|방법|왜|["“”`]',question,re.I):return None
    if not re.search(r'빼\s*줘|제외해|나중에|담에|보류해|추가해|추가\s*해|바꿔\s*줘|바꿔줘|변경해',question):return None
    changes=[]
    for k,v in after['features'].items():
        if before['features'].get(k)!=v:
            changes.append(LABELS[k]+': '+{'requested':'이번 범위에 포함','deferred':'나중에 진행','excluded':'이번 범위에서 제외'}[v])
    for k,v in after['constraints'].items():
        if before['constraints'].get(k)!=v:
            changes.append('보호 시간: '+str(v)+'초' if k=='protection_seconds' else '보호 지급: 한 번만' if v else '보호 1회 제한 해제')
    if not changes:
        if re.search(r'그거|그걸|저거',question) and not before.get('topic'):
            return {'kind':'clarification','answer':'어떤 기능을 바꿀까요? 저장·부화·초보 보호처럼 대상 기능을 알려 주세요.'}
        return None
    return {'kind':'confirmed','answer':'기획 조건에 반영했어요.\n\n'+'\n'.join('- '+s for s in changes)+'\n\n다음 안내에도 이 조건을 사용합니다. Studio 파일을 수정한 결과는 아닙니다.'}

def scope_conflicts(answer,state):
    """Conservative explicit violations only; not a full semantic checker."""
    faults=[]
    prose=re.sub(r'```[\s\S]*?```','',answer)
    for k,v in state.get('features',{}).items():
        if v not in ('deferred','excluded'):continue
        for clause in re.split(r'[\n.!?。]',prose):
            if not re.search(FEATURES[k],clause,re.I):continue
            if re.search(r'제외|나중|보류|하지\s*않|구현하지|추가하지|필요\s*없|넣지|빼|미포함',clause):continue
            if re.search(r'(?:지금|이번|먼저|첫\s*(?:단계|구현)).*(?:구현|추가|만들|진행)|(?:구현|추가|생성)(?:하세요|해야|합니다|해요|하겠습니다)',clause):
                faults.append('excluded_feature_recommended:'+k);break
    return faults
