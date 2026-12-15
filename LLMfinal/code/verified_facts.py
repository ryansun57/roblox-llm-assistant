"""Answer narrow application/catalog fact questions from code and stored observations.

These answers are application responses, never attributed to model generation.
This does not establish the truth of user-reported actions or fetch live counts.
"""
import re
from datetime import datetime,timezone,timedelta

def direct_fact(question,catalog,reference_ids=()):
    q=re.sub(r'\s+','',question).lower()
    # Requests to explain, implement, or imagine a system remain model tasks.
    if re.search(r'코드|스크립트|만약|가정|어떻게|방법|설계|구현|분석|비평|왜|테스트하는|검토|봐줘|고쳐',q):return None
    if re.search(r'대화|채팅|기획조건',q) and re.search(r'꺼|켰|켜도|재시작|닫|다른기기|다른컴퓨터|유지|남아|보존|저장',q) and not re.search(r'저장해|보존해|유지해',q):
        return {'kind':'conversation_storage','answer':'이 대화와 기획 조건은 이 브라우저에 저장돼요. 같은 브라우저 프로필과 같은 사이트 주소에서 저장소가 보존돼 있으면 다시 열 때 복원할 수 있어요. 브라우저 데이터를 지우거나 다른 프로필·기기를 사용하면 자동으로 이어지지 않아요. 모든 전원 장애나 학교 PC의 저장소 정책에서 복원을 보장한 것은 아니에요.','sources':[]}
    execution=re.search(r'Studio|스튜디오|파일|코드',question,re.I) and re.search(r'수정했|수정하고|바꿨|생성했|만들었|테스트.*(?:통과|끝|완료|했)|실행했',q)
    if execution and re.search(r'맞|했어|했니|했지|완료|통과|됐|되었',q):
        return {'kind':'execution_capability','answer':'이 대화 앱은 Roblox Studio의 파일을 직접 수정하거나 테스트를 실행하지 않아요. 따라서 앱이 수정·테스트를 완료했다고 확인해 줄 수는 없어요. 직접 작업했다면 결과나 로그를 보내 주세요. 그 내용을 검토하는 것과 제가 실제로 실행한 것은 구분할게요.','sources':[]}
    count=re.search(r'(?:몇명.*(?:하고|플레이|접속)|(?:동시접속|접속자|플레이어수|유저수).*(?:몇|수|얼마|알려|보여)|(?:지금|현재).*(?:몇명))',q)
    if not count:return None
    norm=lambda s:re.sub(r'[^\w가-힣]','',s).lower()
    normalized=norm(question)
    refs=[r for r in catalog if any(norm(a) and norm(a) in normalized for a in [r['name'],*r.get('aliases',[])])]
    if not refs and re.search(r'그게임|이게임|해당게임|^지금몇명|^현재몇명|^동시접속|^접속자|^유저수',q):
        refs=[r for r in catalog if r['place_id'] in reference_ids]
    if len(refs)!=1:
        return {'kind':'catalog_clarification','answer':'어떤 게임의 접속자 수가 궁금한가요? 게임 이름 하나를 알려 주세요.','sources':[]}
    r=refs[0]
    if type(r.get('playing')) is not int or r['playing']<0:return None
    try:
        observed=datetime.fromisoformat(r['observed_utc'].replace('Z','+00:00'))
        if observed.tzinfo is None:return None
    except (ValueError,KeyError,TypeError):return None
    stamp=observed.astimezone(timezone(timedelta(hours=9))).strftime('%Y년 %m월 %d일 %H:%M KST')
    return {'kind':'catalog_snapshot','answer':f"저장된 자료에서 {r['name']}의 동시접속자는 {r['playing']:,}명이에요. {stamp}에 관측한 값이고, 지금의 접속자 수는 이 자료만으로 확인할 수 없어요.",
            'sources':[{'title':r['name'],'url':r['game_url'],'kind':'game','playing':r['playing'],'observed_utc':r['observed_utc']}]}
