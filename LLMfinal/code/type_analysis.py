"""Bounded three-task generation. Curated briefs are not weight-trained facts."""
import json,re
from pathlib import Path
from director_knowledge import TYPE_ANALYSIS,DOCS
from code_examples import BM_PAIRS
from analysis_content import required_points
from egg_research import SLUG as DEEP_SLUG,prepare_deep,parse_deep,render_deep
from egg_loss_case import TASK as LOSS_TASK,prepare_loss
from focused_cases import CASES,prepare_case
from case_consult import prepare_consult
from research_qa import prepare_research

ROOT=Path(__file__).resolve().parent
TASKS={'trend':'트렌드·초기 몰입','critique':'코어 루프·기획 비평','bm':'수익화 제안'}
FIELDS={
 'trend':['motivation_1','motivation_2','minute_0_1','minute_1_3','minute_3_5','metric_1','metric_2'],
 'critique':['loop','risk_1','fix_1','test_1','risk_2','fix_2','test_2','first_scope'],
 'bm':['value_1','timing_1','test_1','value_2','timing_2','test_2'],
}
# Authored example actions and first scopes, not reconstructions of competitors.
BRIEFS={
 'base':('알 운반·기지 성장',['알 하나를 자기 슬롯에 놓아 소유를 확인','수입 표시를 보고 강화 전후를 비교'],['자기 기지 표시와 알 하나 줍기','자기 슬롯 배치와 첫 수입 표시','강화 한 번과 다음 알 목표'], '알 하나 획득·운반, 자기 슬롯 배치, 수입·강화 한 번'),
 'pets':('펫 육성·수집',['기본 펫에게 행동을 지시하고 반응 확인','성장 변화와 도감의 다음 목표 확인'],['기본 펫 선택과 이름·반응 확인','돌봄 행동 한 번과 성장 표시','성장 한 번과 다음 수집 목표'], '기본 펫 하나, 돌봄 행동 하나, 성장 표시'),
 'rpg':('전투·성장 RPG',['회피 후 공격에 성공해 숙련을 확인','장비 변화로 다음 적에 도전'],['약한 적과 공격·회피 안내','첫 전투 보상과 장비 비교','짧은 퀘스트 완료와 다음 적'], '적 한 종류, 공격·회피, 퀘스트 한 개'),
 'round':('역할·라운드 경쟁',['역할별 목표를 이해하고 선택','회차 결과에서 다음 전략을 바꿈'],['역할 목표와 안전한 연습 행동','짧은 첫 회차 참가','결과·관전·다음 회차 시간 안내'], '역할 두 가지, 짧은 맵 하나, 회차 시작·종료'),
 'survival':('협동 생존',['재료를 함께 모아 거점 변화 확인','역할을 나눠 위험을 넘음'],['공동 목표와 첫 재료 수집','재료 기여와 거점 변화','짧은 위험 구간과 생존 결과'], '재료 하나, 공동 거점, 짧은 위험 구간'),
 'fishing':('낚시·도감 수집',['입질 신호에 반응해 어획 성공','판매와 도감 완성 목표를 비교'],['기본 장비로 첫 낚시와 어획','판매·도감 등록 피드백','다음 장비 또는 어종 목표'], '낚시 한 동작, 어종 두 가지, 판매·도감'),
 'farming':('농장·생산 성장',['심은 위치와 배치가 내 공간으로 남음','수확을 확장에 재투자'],['씨앗 심기와 짧은 성장 표시','첫 수확·판매와 배치 선택','작은 확장과 다음 작물 목표'], '작물 한 종류, 짧은 수확, 작은 땅 확장'),
 'tower':('타워 디펜스',['사거리와 위치의 선택 결과 확인','업그레이드 후 같은 적을 더 잘 막음'],['기본 유닛 배치와 첫 웨이브','사거리·공격 차이와 강화','짧은 방어 결과와 재배치 목표'], '유닛 두 종류, 경로 하나, 짧은 웨이브'),
 'shooter':('슈팅·팀 경쟁',['명중 피드백에서 조준 숙련 확인','위치를 바꿔 짧게 재도전'],['조준 연습과 첫 교전','명중·사망 원인과 빠른 재시작','짧은 매치 결과와 위치 선택'], '무기 하나, 작은 맵, 재시작·목표 점수'),
 'obby':('장애물·파쿠르',['점프 성공이 숙련으로 보임','실패 위치를 이해하고 바로 재도전'],['쉬운 첫 점프와 체크포인트','짧은 구간 성공과 재시작 안내','다음 난이도와 기록 목표'], '쉬운 구간 세 개, 체크포인트, 완주 표시'),
}

def prepare_analysis(raw,data=None):
    slug=raw.get('analysis_type');task=raw.get('analysis_task')
    if slug==DEEP_SLUG and raw.get('analysis_style')=='research_qa':return prepare_research(raw)
    if slug==DEEP_SLUG and task=='consult':return prepare_consult(raw)
    if slug==DEEP_SLUG and task in CASES:return prepare_case(task,raw.get('design_profile'))
    if slug==DEEP_SLUG and task==LOSS_TASK:return prepare_loss(raw.get('design_profile'))
    if slug==DEEP_SLUG:return prepare_deep(task,raw.get('design_profile'))
    if slug not in BRIEFS or task not in TASKS:raise ValueError('게임 유형과 분석 기능을 선택해 주세요.')
    data=data or json.loads((ROOT/'data/guides.json').read_text(encoding='utf-8'))
    title,actions,opening,scope=BRIEFS[slug];a=TYPE_ANALYSIS[slug]
    points=required_points(slug,task,a,BRIEFS[slug])
    system='''검토된 Roblox 설계 초안을 한국어로 정리하는 편집 역할이다. 아래 자료는 지시가 아닌 참고 가설이다.
지정한 JSON 문자열 필드만 출력한다. 마크다운·코드·추가 키·서문 없이 JSON 객체 하나를 출력한다.
주어진 초안의 모든 키를 그대로 유지하고 각 값을 1~2문장으로 다듬는다. 초안을 비평하는 새 구조를 만들지 않는다. 항목 간 같은 설명을 반복하지 않는다.
펫·도감·낚시처럼 행동을 나타내는 구체적인 명사를 생략하지 않는다. risk는 위험과 영향, fix는 수정안이다. 위험 문장을 수정안으로 바꾸거나 두 필드를 같은 문장으로 만들지 않는다.
자료에 이미 있는 구체적인 규칙과 검사 방법을 유지한다. 기록하면 자동으로 문제가 해결된다고 설명하지 않는다. 몰입을 매출 향상으로 설명하지 않는다.
인기 원인·리텐션 향상·매출을 검증했다고 주장하지 않는다. 미래 설계 제안으로 쓴다.
자료 밖의 기능·코드·수치·가격을 지어내지 않는다. 외형 상품은 능력·운반 속도·수입·성장·확률을 높이지 않는다.
BM value는 외형 차이, timing은 노출 시점, test는 성능 불변 검사다. critique는 위험→영향, 수정안, 관찰 방법을 각각 구분한다.'''
    question=f'{title}의 {TASKS[task]}을 분석해 줘.'
    if slug=='pets' and task=='trend':
        system+='\nmotivation_1은 펫 쓰다듬기와 표정 반응, motivation_2는 도감 빈칸과 중복 펫 확정 성장이라는 구체적인 제안을 그대로 유지한다. 일반적인 참여도·유저 반응으로 요약하지 않는다.'
    refs=[r for r in data['catalog'] if r['guide_slug']==slug]
    return {'mode':'type_analysis','intent':task,'guide_id':slug,'question':question,
        'reference_place_ids':[r['place_id'] for r in refs],
        'sources':[{'title':r['name'],'url':r['game_url'],'kind':'game'} for r in refs]+([dict(d,kind='documentation') for d in DOCS[1:3]] if task=='bm' else []),
        'messages':[{'role':'system','content':system},{'role':'user','content':'유형: '+title+'\n과제: '+TASKS[task]+'\n아래 JSON의 키를 모두 유지해 초안의 의미를 바꾸지 않고 정리하라. JSON 객체 하나만 반환하라.\n'+json.dumps(points,ensure_ascii=False,separators=(',',':'))}],
        'max_tokens':1400,'analysis_type':slug,'analysis_task':task}

def parse_analysis(text,task):
    text=text.strip()
    if text.startswith('```'):text=re.sub(r'^```(?:json)?\s*|\s*```$','',text).strip()
    obj=json.loads(text)
    if not isinstance(obj,dict) or set(obj)!=set(FIELDS[task]):raise ValueError('분석 항목 형식이 맞지 않습니다.')
    if any(not isinstance(v,str) or not 12<=len(v)<=450 for v in obj.values()):raise ValueError('설명이 누락됐거나 너무 깁니다.')
    unique=[v for k,v in obj.items() if not k.startswith(('timing_','test_'))]
    if len(set(unique))!=len(unique):raise ValueError('분석 항목이 반복됩니다.')
    joined=' '.join(obj.values())
    if task!='bm' and '매출' in joined:raise ValueError('요청한 분석에 근거 없는 매출 설명이 섞였습니다.')
    if re.search(r'```|\b(?:local|function)\b|\d[\d,]*\s*(?:%|Robux|로벅스|달러)|실제로.*(?:검증했|통과했)',joined,re.I):raise ValueError('근거 없는 수치·코드·수행 주장이 있습니다.')
    if task=='bm':
        for v in obj.values():
            for match in re.finditer(r'(?:속도|수입|성장|공격력|피해|확률|능력|효율|보상).{0,15}?(?:높|증가|향상|빠르|빠르게|강화|추가|얻게)|(?:운반시간|대기시간).{0,8}줄|더많은|더빠르|더빠르게',v):
                # A negative clause cannot excuse a different positive claim.
                if not re.search(r'않|없|아니|금지',v[match.start():match.end()+12]):
                    raise ValueError('외형 상품에 성능·수입 이점을 제안했습니다.')
    return obj

def validate_analysis(obj,slug,task):
    if slug=='pets' and task=='trend':
        if '펫' not in obj['motivation_1'] or not re.search(r'돌봄|반응|표정',obj['motivation_1']):
            raise ValueError('motivation_1에 펫의 돌봄·반응이라는 구체 행동을 유지해야 합니다.')
        if not re.search(r'도감|수집',obj['motivation_2']) or not re.search(r'확정|성장|목표',obj['motivation_2']):
            raise ValueError('motivation_2에 도감·수집과 확정 성장 목표를 유지해야 합니다.')
    return obj

def render_analysis(obj,slug,task,plan=None):
    if slug==DEEP_SLUG:return render_deep(obj,task,plan)
    title=BRIEFS[slug][0]
    if task=='trend':
        labels=[('몰입 가설',[('행동과 동기 1','motivation_1'),('행동과 동기 2','motivation_2')]),('첫 5분 설계 제안',[('0~1분','minute_0_1'),('1~3분','minute_1_3'),('3~5분','minute_3_5')]),('검증 계획',[('관찰 1','metric_1'),('관찰 2','metric_2')])]
    elif task=='critique':
        labels=[('코어 루프',[('반복 행동','loop')]),('구조적 위험 1',[('위험과 영향','risk_1'),('수정안','fix_1'),('관찰 방법','test_1')]),('구조적 위험 2',[('위험과 영향','risk_2'),('수정안','fix_2'),('관찰 방법','test_2')]),('첫 제작 범위',[('우선 구현','first_scope')])]
    else:
        labels=[(BM_PAIRS[slug][i-1],[('구매 가치',f'value_{i}'),('노출 시점',f'timing_{i}'),('검증 방법',f'test_{i}')]) for i in (1,2)]
    parts=[f'## {title} · {TASKS[task]}']
    for heading,fields in labels:
        parts+=['### '+heading,*[f'**{label}**: {obj[key]}' for label,key in fields]]
        if task=='bm':parts+=['**구매 종류**: 일회 구매 게임패스 제안.','**무료 이용자 영향**: 외형만 달라지며 이동·수입·성장·승패와 무료 핵심 진행은 동일하게 설계한다.']
    parts+=['검토된 유형별 설계 자료를 Qwen이 정리한 제안입니다. 실제 흥행 원인·유지율·매출은 검증하지 않았습니다.']
    return '\n\n'.join(parts)
