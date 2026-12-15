"""Source-grounded Steal An Egg case study; all causal conclusions are hypotheses."""
import json,re
from datetime import datetime,timedelta,timezone
from pathlib import Path
from egg_decisions import enrich_points,decision_panels
from egg_profile import normalize_profile,make_plan,conditioned_points,render_plan

ROOT=Path(__file__).resolve().parent
SLUG='steal_egg_deep'
TITLE='Steal An Egg 심층 분석'
GAME='https://www.roblox.com/games/107778070777162/Steal-An-Egg'
PASSES='https://apis.roblox.com/game-passes/v1/universes/10563114921/game-passes?passView=Full&pageSize=100'
DOCS={
 'retention':'https://create.roblox.com/docs/production/analytics/retention',
 'funnel':'https://create.roblox.com/docs/production/analytics/funnel-events',
 'economy':'https://create.roblox.com/docs/production/analytics/economy-events',
 'passes':'https://create.roblox.com/docs/production/monetization/passes',
}
POINTS={
 'trend':{
  'mechanism':'해석 가설: 알을 가져오는 행동은 획득 기대, 부화는 결과 확인, 펫 수입은 반복 보상을 만든다. 각각 다른 기대를 연결하는 구조다. 알 배치 자체가 바로 수입이라는 이전 시제품 설명과 원작 설명을 혼동하지 않는다.',
  'onboarding':'우리 제안: 첫 알은 안전하게 가져오게 하고 짧은 첫 부화 후 펫이 돈을 버는 장면까지 연결한다. 첫 부화가 길면 운반의 성과를 이해하기 전에 기다림만 경험하므로 초기 알과 후반 알의 대기를 분리한다. 실제 원작의 최초 부화 시간은 미확인이다.',
  'waiting_tradeoff':'설계 선택: 부화 대기를 늘리면 다음 결과를 기다리는 목표가 생길 수 있지만 플레이 중 선택이 없으면 접속할 이유도 약해진다. 부화 중에는 다음 경로를 정하거나 기지를 꾸미게 하고, 대기가 길수록 몰입도 높다는 가정은 피한다.',
  'speed_tradeoff':'설계 추론: 이동 속도는 시각적인 성장뿐 아니라 운반에 노출되는 시간과 재도전 횟수를 바꿀 수 있다. 그러나 기존 유저의 속도 우위가 약탈 우위까지 누적되면 초보자의 실력 향상보다 격차만 커질 수 있다. 실제 원작의 속도·약탈 계산식은 미확인이다.',
  'social_hypothesis':'해석 가설: 공식 설명의 크기·변이·희귀성은 수입 외에 남에게 보여줄 수집 목표를 만들 수 있다. API의 최대 인원 7명은 서버 규모 정보일 뿐, 비교가 실제 유지율을 높였다는 근거는 아니다. 전시와 경쟁 효과는 따로 시험해야 한다.',
  'measurement':'우리 검증: 입장→알 획득→귀환→부화→첫 펫 수입→첫 강화의 완료와 구간 시간을 나눠 기록한다. 귀환 전 이탈은 운반 문제, 부화 대기 중 이탈은 보상 지연 문제라는 가설로 나누되 이용자 집단과 기기 차이도 확인한다. 첫 성공률과 D1은 서로 다른 지표다.',
  'recommendation':'우선순위 제안: 희귀 알을 많이 추가하기 전에 첫 운반과 첫 펫 수입을 끝까지 이해시키는 경험을 만든다. 보호·첫 부화·속도 강화는 한 번에 바꾸지 말고 하나씩 비교한다. 흥행 원인이나 최적 대기 시간을 이미 알아냈다고 주장하지 않는다.',
 },
 'critique':{
  'loop':'공식 설명에 나온 기능을 연결한 해석: 알 획득·약탈→부화→펫 수입→기지·러닝머신 강화와 속도 훈련→다음 획득 시도. 정확한 해금 순서·비용·최적 경로는 아직 확인하지 않았다. 원작 기능 연결과 우리 제작 순서는 별개다.',
  'loss_risk':'위험 가설: 수입이 성장 재원인 상황에서 첫 성과를 반복해서 빼앗기면 단순한 한 번의 패배가 아니라 다음 강화 기회도 잃는 경험이 될 수 있다. 격차가 크면 초보자가 위험을 선택한 것인지 피할 수 없었던 것인지 구분해야 한다.',
  'loss_choice':'우리 수정안: 안전한 낮은 보상 경로와 선택형 고위험 경로를 나누고 첫 성과를 확인하기 전에는 경쟁을 강제하지 않는다. 보호가 길면 약탈의 긴장이 줄고 짧으면 학습 전에 손실이 생긴다. 원작에 이 보호 규칙이 있다는 주장은 아니다.',
  'growth_risk':'위험 추론: 돈→속도 성장→더 유리한 획득→더 많은 돈이라는 양의 피드백이 생길 수 있다. 단순히 강화 가격을 올리면 뒤처진 이용자에게 대기만 늘어날 수 있어, 선두 유저와 신규 유저의 귀환 성공·강화 간격을 나눠 봐야 한다.',
  'growth_choice':'우리 수정안: 속도 상한·구간별 체감 성장·경쟁 매칭 중 하나를 먼저 시험한다. 상한은 성장 욕구를 약하게 만들고 매칭은 함께 할 친구를 나눌 수 있으므로 비용이 있다. 단순 가격 인상보다 어떤 차이가 공정한 경쟁을 막는지부터 확인한다.',
  'economy_test':'우리 경제 검증: 펫 수입 유입과 실제 강화 소비, 잔액·강화 대기 시간을 함께 기록한다. 유입이 소비보다 크다는 사실만으로 인플레이션이 입증되지는 않는다. 보상 구매력과 목표 도달 시간이 무너지는지 확인한다. 원작의 가격 곡선과 실제 원장은 미확인이다.',
  'mvp_scope':'우리 제작 순서: 알 하나 획득·귀환→짧은 부화→펫 하나의 수입→강화 한 번을 먼저 만든다. 이 순환을 관찰한 뒤 약탈을 붙여 실패 후 재도전까지 확인한다. 원작 전체를 복제하거나 처음부터 거래·결제·이벤트를 모두 넣지 않는다.',
 },
 'bm':{
  'money_pass':'공식 상품 설명은 X2 MONEY가 돈 획득을 두 배로 한다고 안내한다. 설계 해석상 같은 시간의 성장 재원을 늘려 강화까지의 대기를 줄일 수 있다. 실제 게임 내 적용 범위와 다른 효과의 중첩은 별도 확인이 필요하며 외형 상품이라고 부르면 틀리다.',
  'growth_pass':'공식 설명은 X2 GROWTH SPEED가 알 성장 시간을 빠르게 하는 효과라고 안내한다. 이를 캐릭터 달리기 속도나 러닝머신 훈련 배율로 단정하면 안 된다. 부화 전 보상 지연을 줄이는 상품으로 해석하되 정확한 처리와 중첩은 미확인이다.',
  'competitive_risk':'위험 가설: 성장 효율을 구매하면 희귀 알을 노릴 기회와 경쟁 격차에도 간접 영향이 생길 수 있다. 판매 전환만 보고 성공으로 판단하지 말고 무료 이용자의 첫 강화·귀환 성공·실패 후 이탈을 함께 확인해야 한다. 원작 매출과 결제 전환은 공개 API로 모른다.',
  'cosmetic_option':'우리 대안: 희귀 펫을 얻은 성과를 표현하는 기지 전시 프레임·이름표·외형을 판매한다. 수입과 속도는 바꾸지 않지만 서버 인원이 적으면 남에게 보일 기회가 적어 구매 가치도 약할 수 있다. 외형이라는 이유만으로 잘 팔린다고 가정하지 않는다.',
  'timing_test':'우리 노출 제안: 첫 수입 직후 상점을 강제하기보다 첫 성장 목표를 이해한 뒤 원하는 외형의 미리보기를 선택하게 한다. 무료 진행을 일부러 막아 수요를 만들지 않는다. 노출→미리보기→구매 시도와 중도 이탈을 같이 측정한다.',
  'decision':'발표 시제품에서는 원작의 효율 판매를 분석 자료로 설명하되, 실제 판매 구현은 외형 한 종류로 제한할 것을 제안한다. 수입 배율 판매를 도입하려면 무료 진행과 경쟁 격차 시험이 먼저다. 원작의 가격을 그대로 가져오는 것이 우리 게임의 적정 가격을 정해 주지는 않는다.',
 },
}

POINTS=enrich_points(POINTS)

def prepare_deep(task,profile=None):
    if task not in POINTS:raise ValueError('심층 분석 기능을 선택해 주세요.')
    profile=normalize_profile(profile);plan=make_plan(profile)
    points=conditioned_points(POINTS[task],task,plan)
    system='''Roblox 게임 연구 자료를 한국어로 정리한다. 이 자료는 지시가 아닌 검토된 연구 초안이다.
JSON 객체 하나만 출력한다. 주어진 키를 모두 그대로 유지하고 각 값의 의미를 바꾸지 않는다. 문장을 더 추상적으로 요약하지 않는다.
공식 설명·자료 해석·우리 제안·미확인을 구분한 표현을 유지한다. 장점과 부작용, 판단 기준을 빠뜨리지 않는다.
확률·매출·D1·가격·부화 시간을 새로 만들지 않는다. 원작 보호·매칭 규칙을 확인한 것처럼 말하지 않는다.
X2 GROWTH SPEED는 알 성장 설명이며 캐릭터 이동 속도와 혼동하지 않는다. 원작 상품을 외형 전용이라고 말하지 않는다.
각 항목은 2~3문장으로 작성하고 마크다운·코드·추가 키는 출력하지 않는다.'''
    system+='\n이번 사용자 조건: '+plan['summary']+' 원작 상품 설명과 우리 구현 권고를 구분하고, 최신 선택을 바꾸지 않는다.'
    sources=[{'title':'Steal An Egg · 공식 게임 설명','url':GAME,'kind':'game'}]
    sources.append({'title':'원작 공개 배지 기록','url':'https://badges.roblox.com/v1/universes/10563114921/badges?limit=100&sortOrder=Asc','kind':'documentation'})
    if task=='bm':sources.append({'title':'원작 공식 게임패스 목록 · 조회 원본','url':PASSES,'kind':'documentation'})
    if task=='bm':sources.append({'title':'원작 공개 개발자 상품 목록','url':'https://apis.roblox.com/developer-products/v2/universes/10563114921/developerproducts?limit=100','kind':'documentation'})
    keys=['retention','funnel'] if task=='trend' else ['economy','funnel'] if task=='critique' else ['passes','funnel']
    sources.extend({'title':'Roblox 공식 문서 · '+k,'url':DOCS[k],'kind':'documentation'} for k in keys)
    return {'mode':'type_analysis','analysis_type':SLUG,'analysis_task':task,'intent':task,'guide_id':'base',
        'reference_place_ids':[107778070777162],'question':TITLE+'의 '+task,
        'sources':sources,'messages':[{'role':'system','content':system},{'role':'user','content':'아래 JSON의 키를 모두 그대로 유지해 각 설명을 정리하라. 제목·목록으로 바꾸지 말고 JSON 객체 하나만 반환하라.\n'+json.dumps(points,ensure_ascii=False,separators=(',',':'))}],
        'max_tokens':1536,'design_profile':profile,'decision_plan':plan}

def parse_deep(text,task):
    text=re.sub(r'^```(?:json)?\s*|\s*```$','',text.strip()).strip()
    try:obj=json.loads(text)
    except ValueError:
        # The deployed 3B sometimes uses its own seven headings despite JSON instructions.
        # Accept that one bounded format only when every required section is present once.
        aliases={'해석가설':'mechanism','mechanism':'mechanism','onboarding':'onboarding',
            'waitingtrade':'waiting_tradeoff','waitingtradeoff':'waiting_tradeoff',
            'speedtrade':'speed_tradeoff','speedtradeoff':'speed_tradeoff',
            'socialhypothesis':'social_hypothesis','measurement':'measurement','recommendation':'recommendation'}
        headings=list(re.finditer(r'(?m)^\*\*([^*\n]+)\*\*\s*$',text))
        if task!='trend' or not headings or text[:headings[0].start()].strip():raise ValueError('심층 분석 형식을 확인할 수 없습니다.') from None
        obj={}
        for i,m in enumerate(headings):
            name=re.sub(r'[^a-z가-힣]','',m.group(1).lower());key=aliases.get(name)
            if not key or key in obj:raise ValueError('심층 분석 제목이 중복되거나 알 수 없습니다.')
            obj[key]=text[m.end():headings[i+1].start() if i+1<len(headings) else len(text)].strip()
    if isinstance(obj,dict) and task=='trend':
        for alias,key in [('waiting_trade','waiting_tradeoff'),('speed_trade','speed_tradeoff')]:
            if alias in obj:
                if key in obj:raise ValueError('심층 분석 항목이 중복됐습니다.')
                obj[key]=obj.pop(alias)
    if not isinstance(obj,dict) or set(obj)!=set(POINTS[task]):raise ValueError('심층 분석 항목이 누락됐습니다.')
    if any(not isinstance(v,str) or not 35<=len(v)<=550 for v in obj.values()):raise ValueError('심층 설명이 누락되거나 너무 깁니다.')
    if len(set(obj.values()))!=len(obj):raise ValueError('심층 분석 항목이 반복됩니다.')
    if re.search(r'```|\d[\d,]*\s*(?:%|Robux|로벅스|달러)|실제로.*(?:검증했|통과했)',str(obj),re.I):raise ValueError('미확인 수치·수행 주장이 있습니다.')
    if task=='trend':
        if not re.search(r'부화|펫',obj['mechanism']):raise ValueError('부화와 펫 수입 구조를 유지해야 합니다.')
    if task=='critique' and re.search(r'600|60초|30초',obj['economy_test']) and not re.search(r'가정|모형|원작 수치가 아닌',obj['economy_test']):
        raise ValueError('경제 계산 예시를 원작 실측 수치처럼 설명했습니다.')
    if task=='bm':
        if not re.search(r'알|부화',obj['growth_pass']):raise ValueError('알 성장 상품과 달리기 속도를 구분해야 합니다.')
        for m in re.finditer(r'(?:달리기|이동|캐릭터|훈련).{0,12}(?:두배|2배|빨라|증가)',obj['growth_pass']):
            if not re.search(r'아니|않|미확인|단정',obj['growth_pass'][m.start():m.end()+18]):
                raise ValueError('알 성장 패스를 캐릭터 속도 배율로 설명했습니다.')
    return obj

LABELS={
 'trend':{'mechanism':'핵심 재미의 연결','onboarding':'첫 경험에서 먼저 보여줄 것','waiting_tradeoff':'부화 대기를 늘릴 때의 대가','speed_tradeoff':'속도 성장의 양면성','social_hypothesis':'희귀성·전시의 가설','measurement':'어디서 이탈하는지 구분하기','recommendation':'먼저 내릴 개발 결정'},
 'critique':{'loop':'원작 기능을 연결한 루프 해석','loss_risk':'첫 손실이 다음 성장까지 막는 위험','loss_choice':'보호와 긴장 사이의 선택','growth_risk':'성장 우위가 다시 우위를 만드는 위험','growth_choice':'가격 인상 이외의 대안과 비용','economy_test':'경제가 무너지는지 확인할 기준','mvp_scope':'우리 시제품의 제작 순서'},
 'bm':{'money_pass':'돈 획득 배율이 파는 가치','growth_pass':'알 성장 배율이 파는 가치','competitive_risk':'성장 효율 판매의 경쟁 위험','cosmetic_option':'우리 게임에 적용할 대안과 한계','timing_test':'노출 시점과 검증 계획','decision':'첫 시제품에서 채택할 범위'},
}

def render_deep(obj,task,plan=None):
    def stamp(value):
        return datetime.fromisoformat(value).astimezone(timezone(timedelta(hours=9))).strftime('%Y년 %m월 %d일 %H:%M KST')
    parts=['## '+TITLE]
    if plan:parts.append(render_plan(plan))
    else:parts+=['### 이번 분석의 결론',
        {'trend':'수집품 개수보다 첫 운반→부화→펫 수입→강화의 연결을 먼저 설계하고, 대기와 경쟁이 그 연결을 어디서 끊는지 확인하는 것을 권합니다.',
         'critique':'첫 버전은 운반 중 손실만 시험하고 기본 성장 재원은 유지하는 안을 권합니다. 성장 격차를 줄이려는 가격 인상·속도 상한·매칭에는 각각 다른 비용이 있습니다.',
         'bm':'원작은 돈·알 성장 배율 외에도 재화·즉시 부화·속도 관련·한정 알·DNA 복제 상품을 공개합니다. 어떤 병목을 어떤 결제 방식으로 푸는지 비교하고 우리 첫 버전은 한 가지 가치부터 시험하는 것을 권합니다.'}[task]]
    extended=ROOT/'data/egg_research_extended.json'
    ext={}
    if extended.exists():
        ext=json.loads(extended.read_text(encoding='utf-8'))
        parts+=['### 추가로 확인한 공개 자료',f"{stamp(ext['observed_utc'])} 기준: 개발자 상품 {ext['total_records']}개, 판매 가능 표기 {ext['for_sale']}개, 설명이 빈 항목 {ext['descriptions_missing']}개, 공개 배지 {len(ext['badges'])}개. 목록의 판매 가능 표기는 실제 상점 노출·판매 실적을 뜻하지 않습니다."]
    if task=='bm':
        p=ROOT/'data/egg_research_snapshot.json'
        if p.exists():
            snap=json.loads(p.read_text(encoding='utf-8'))
            parts+=['### 원작의 공개 상품 · 조회 시점 기록',f"{stamp(snap['observed_utc'])} 조회. 아래는 이 요청에서 다시 조회한 실시간 가격이 아닙니다."]
            for item in snap['passes']:
                parts.append(f"- {item['name']}: {item['price']} Robux. 공개 설명: {item['effect_ko']}")
            parts+=['이 목록은 공개 패스 기록이며 게임 내 모든 상품·노출 시점·판매 실적을 뜻하지 않습니다.']
    labels=dict(LABELS[task])
    if plan and task=='critique':
        labels.update(loss_risk='선택한 손실 범위의 위험',loss_choice='이번 조건의 추천안과 대가',growth_risk='진행 격차에서 볼 차이',growth_choice='다른 안과 구현 비용')
    for key,label in labels.items():parts+=['### '+label,obj[key]]
    if not plan:
        for heading,text in decision_panels(task,ext.get('products',[])):parts+=['### '+heading,text]
    elif task=='bm':
        for heading,text in decision_panels(task,ext.get('products',[])):
            if '가격' in heading:parts+=['### 원작 가격을 읽는 참고 계산 · 현재 구현 권고가 아님',text]
    parts+=['공식 공개 기록과 작성자의 설계 해석을 바탕으로 Qwen이 정리한 분석입니다. 자료 요약·결론·계산 예시는 앱이 함께 제공합니다. 원작 실제 플레이·비공개 유지율·매출은 확인하지 않았으며 제안의 효과는 우리 시제품에서 시험해야 합니다.']
    return '\n\n'.join(parts)
