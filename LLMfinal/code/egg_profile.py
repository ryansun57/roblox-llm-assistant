"""Bounded design decisions from explicit user choices, separate from LLM reasoning."""
import hashlib,json,re

VERSION='egg-conditional-v1'
DEFAULT={'team':'solo','weeks':2,'style':'competitive','loss':'carried','monetization':'off'}
LABELS={
 'team':{'solo':'혼자 개발','team':'팀 개발'},
 'style':{'cooperative':'협동 중심','competitive':'경쟁 중심'},
 'loss':{'none':'플레이어 간 자산 손실 없음','carried':'운반 중 알만 손실','established':'성장 자산까지 손실'},
 'monetization':{'off':'첫 버전 결제 제외','cosmetic':'외형 결제 한 종류 검토'},
}

def normalize_profile(raw=None):
    if raw is None:return dict(DEFAULT)
    if not isinstance(raw,dict) or set(raw)-set(DEFAULT):raise ValueError('설계 조건 형식을 확인해 주세요.')
    p={**DEFAULT,**raw}
    if type(p['weeks']) is not int or p['weeks'] not in (1,2,4,8):raise ValueError('제작 기간은 1·2·4·8주 중 선택해 주세요.')
    for field in LABELS:
        if not isinstance(p[field],str) or p[field] not in LABELS[field]:raise ValueError('알 수 없는 설계 조건입니다: '+field)
    if p['style']=='cooperative' and p['loss']!='none':raise ValueError('협동 중심에서는 플레이어 간 자산 손실 없음을 선택해 주세요.')
    return p

def profile_summary(p):
    return ' / '.join([LABELS['team'][p['team']],str(p['weeks'])+'주 목표',LABELS['style'][p['style']],LABELS['loss'][p['loss']],LABELS['monetization'][p['monetization']]])

def make_plan(profile):
    p=normalize_profile(profile);small=p['team']=='solo' and p['weeks']<=2
    core=['알 하나 획득·귀환','짧은 부화와 펫 하나의 수입','강화 한 번과 다음 목표']
    if p['style']=='cooperative':
        rec='알을 함께 운반하고 공동 목표를 완수하는 협동 수집 시제품'
        reason='타인의 자산을 빼앗는 긴장보다 역할 분담과 함께 성장하는 피드백을 먼저 검증한다.'
        trade='원작 약탈의 긴장과 기지 방어 재미는 약해진다. 대신 운반·기여 자체에 선택을 만들어야 한다.'
        alternative='경쟁을 넣으려면 자산 손실 대신 제한된 회차의 운반 기록 경쟁부터 비교한다.'
        chosen=['플레이어 약탈을 구현하지 않음','운반 도움과 기여 표시 한 가지']
        tests=['함께 완수한 목표가 개인 기여로도 보이는가','다른 플레이어의 방해 없이 첫 강화까지 가능한가']
    elif p['loss']=='none':
        rec='자산을 빼앗지 않고 운반 기록·목표 점수로 겨루는 경쟁 시제품'
        reason='경쟁은 유지하되 실패가 다음 성장 재원을 없애지 않도록 분리한다.'
        trade='상대 자산을 빼앗는 높은 긴장은 줄어든다. 점수·경로 선택이 승패를 바꿔야 한다.'
        alternative='긴장이 부족하면 손실을 추가하기 전에 같은 경로의 점수·시간 경쟁을 바꿔 본다.'
        chosen=['플레이어 자산 약탈 없음','같은 목표의 기록 비교']
        tests=['점수와 자산 손실이 분리되는가','실패 후 다음 도전에 필요한 재원이 남는가']
    elif p['loss']=='carried':
        rec='운반 중 알만 잃고 이미 얻은 기본 펫 수입은 남기는 경쟁 시제품'
        reason='새 획득에는 긴장을 주면서 실패한 사람의 다음 시도 준비를 가능하게 한다.'
        trade='성장한 기지 전체를 지켜야 하는 긴장은 약해진다.'
        alternative='더 큰 손실을 원하면 기본 순환 이후 성장 자산 한 종류만 위험에 넣어 비교한다.'
        chosen=['운반 중 알 손실','성장한 기본 펫·누적 재화는 약탈 대상에서 제외']
        tests=['운반 중 실패 시 누가 무엇을 소유하는지 하나로 정해지는가','이미 얻은 펫 수입이 남아 재도전할 수 있는가']
    else:
        rec='성장 자산 손실을 포함하되 손실 상한과 회복 경로를 먼저 정하는 경쟁 시제품'
        reason='사용자가 선택한 높은 손실을 유지하려면 소유권 이전과 실패 후 회복을 같은 기능으로 설계해야 한다.'
        trade='기지 방어의 긴장은 커지지만 반복 패배가 다음 성장 기회까지 막을 수 있다.'
        alternative='기간 안에 회복·동시 요청 시험을 못 하면 운반 중 알 손실로 줄이는 변경안을 권한다. 선택을 자동 변경한 것은 아니다.'
        chosen=['성장 자산 한 종류의 손실','손실 상한·회복 경로·소유권 이전 검증']
        tests=['성장 자산을 잃은 사람에게 재시도 경로가 남는가','동시 요청·퇴장에도 소유권이 복제되지 않는가']
    excluded=['거래','여러 지역·이벤트 상점','자동 매칭']
    if p['style']=='cooperative' or p['loss']=='none':excluded+=['플레이어 자산 약탈·기지 방어']
    elif p['loss']=='carried':excluded+=['성장한 펫·누적 재화 탈취']
    if p['monetization']=='off':
        excluded+=['실제 결제·상점·영수증 처리']
        payment='이번 버전에는 결제를 구현하지 않는다. BM 분석은 원작 이해와 향후 설계 기록으로만 남긴다.'
    else:
        payment='첫 순환 이후 외형 한 종류만 검토한다. 수입·속도·성장·승패를 바꾸지 않으며 지급·중복·실패 처리를 별도로 시험한다.'
        if small:payment+=' 혼자 1~2주 목표에서는 외형 미리보기까지를 우선하고 실제 결제 연결은 후순위로 권한다. 선택 조건 자체는 유지한다.'
    capacity=('혼자 짧게 제작하므로 맵·알·펫은 각각 하나, 동시 개발보다 순서대로 검증하는 범위를 권한다.' if small else '기간과 인원이 늘어도 핵심 순환을 먼저 완결하고 역할을 기획·서버 상태·화면·시험으로 나눌 것을 권한다.')
    if p['team']=='team':capacity+=' 같은 소유권·수입 계약을 먼저 공유해야 병렬 작업이 서로 충돌하지 않는다.'
    risks=[]
    if small and p['loss']=='established':risks.append('짧은 1인 개발과 성장 자산 손실은 구현 부담이 크다. 회복·동시 요청 검증이 불가능하면 손실 범위 축소를 결정해야 한다.')
    if small and p['monetization']=='cosmetic':risks.append('선택한 외형 결제는 유지하되 핵심 순환보다 먼저 구현하지 않는다.')
    roadmap=[{'phase':'먼저','work':' → '.join(core)},{'phase':'그다음','work':' / '.join(chosen)},{'phase':'마지막','work':payment+' 성공·실패 경로를 시험하고 결과를 기록한다.'}]
    plan={'version':VERSION,'profile':p,'summary':profile_summary(p),'recommendation':rec,'reason':reason,'tradeoff':trade,'alternative':alternative,
          'included':core+chosen,'excluded':excluded,'capacity':capacity,'payment_decision':payment,'risks':risks,'roadmap':roadmap,
          'next_task':('알 하나를 가져와 부화하고 첫 수입을 얻는 흐름을 정의한다. 성공과 운반 실패 때의 소유 상태를 나란히 적는다.'),
          'acceptance':tests+['첫 강화 전후의 차이를 관찰할 수 있는가'],
          'schedule_note':f"{p['weeks']}주는 사용자가 정한 목표 기간이다. 완료 가능성을 보장한 일정은 아니다.",
          'origin':'application_decision_rules_not_model_inference'}
    plan['plan_id']=hashlib.sha256(json.dumps({'version':VERSION,'profile':p},sort_keys=True).encode()).hexdigest()[:16]
    return plan

def conditioned_points(original,task,plan):
    p=plan['profile'];v=dict(original);coop=p['style']=='cooperative';no_loss=p['loss']=='none';small=p['team']=='solo' and p['weeks']<=2
    scope='이번 조건은 '+plan['summary']+'이다. '
    if task=='trend':
        v['onboarding']=scope+('첫 알을 함께 운반하고 도움을 준 행동을 보여준 뒤 짧은 부화·첫 수입·강화를 연결한다. 원작의 약탈을 그대로 넣지 않는다.' if coop else '안전하게 첫 알을 가져와 짧게 부화시키고 첫 펫 수입·강화까지 연결한다. 다음에 선택한 경쟁 방식만 시험한다.')
        v['speed_tradeoff']=('협동에서는 속도 차이가 친구를 기다리게 하는지부터 본다. 빠른 사람에게 독점 보상을 몰기보다 역할별 기여를 확인한다. 플레이어 약탈 회피를 목표로 속도를 설계하지 않는다.' if coop else ('자산 손실 없는 기록 경쟁이므로 같은 출발점·경로와 성장 수치 차이가 결과에 미치는 영향을 비교한다. 자산을 빼앗아 긴장을 보완하는 것은 선택 조건과 다르다.' if no_loss else '선택한 손실 범위는 '+LABELS['loss'][p['loss']]+'. 같은 경로에서 성장 수치와 조작 차이를 분리해 귀환 성공을 본다. 운반 실패 뒤 재도전 재원이 남는지 함께 확인한다.'))
        v['social_hypothesis']=('함께 완수한 운반과 개인 기여를 동시에 보여줄 것을 제안한다. 기여가 보이지 않으면 빠른 사람만 일하거나 다른 사람이 구경만 할 수 있다. 원작의 희귀성·전시 자료는 참고하되 협동이 실제 유지율을 높였다고 단정하지 않는다.' if coop else v['social_hypothesis'])
        v['recommendation']=plan['recommendation']+'. '+plan['capacity']+' '+plan['payment_decision']
    elif task=='critique':
        v['loss_risk']=('자산 손실 없는 협동에서는 먼저 독점·무임승차·진행 속도 차이를 본다. 친구에게 도움을 받아도 내 행동의 결과가 보이는지 시험한다. 약탈 보호 시간을 구현해 해결할 문제가 아니다.' if coop else ('손실 없는 경쟁에서는 점수 차이가 선택의 결과인지 성장 수치의 결과인지 구분한다. 패배 후 자산 손실을 추가하는 것은 이번 조건이 아니다.' if no_loss else '이번 손실 범위는 '+LABELS['loss'][p['loss']]+'. '+plan['reason']+' 사망·퇴장·동시 획득 때의 손실 대상을 먼저 정해야 한다.'))
        v['loss_choice']=plan['recommendation']+'. 이유: '+plan['reason']+' 대가: '+plan['tradeoff']
        v['growth_risk']=('협동에서도 성장한 사람만 과제를 끝내면 신규 이용자의 역할이 사라질 수 있다. 속도가 다른 두 사람이 각자 기여할 행동을 남기고 개인 진행이 멈추지 않는지 본다.' if coop else v['growth_risk'])
        v['growth_choice']=plan['alternative']+' '+('자동 매칭이나 많은 지역부터 만들지 않고 한 경로에서 비교해 구현 비용을 줄인다.' if small else '역할을 나눠 같은 상태 전이와 보상 계약을 기준으로 비교한다.')
        v['mvp_scope']=plan['capacity']+' 포함: '+' / '.join(plan['included'])+'. 제외: '+' / '.join(plan['excluded'])+'.'
    else:
        v['competitive_risk']=('이번 조건은 협동 중심이다. 구매가 팀 기여 독점이나 개인 진행 차이를 만드는지 검토한다. 원작 효율 판매를 분석하는 것과 우리 게임에 같은 상품을 넣는 것은 별개다.' if coop else '경쟁 방식과 손실 범위는 '+LABELS['loss'][p['loss']]+'. 원작 효율 상품을 그대로 넣으면 같은 시간의 수집·성장 기회가 달라질 수 있어 무료 진행과 경쟁 조건을 따로 시험해야 한다.')
        if p['monetization']=='off':
            v['cosmetic_option']='첫 버전 결제 제외를 유지한다. 외형·가격·수입 배율 상품을 지금 구현하도록 권하지 않는다. 원작 상품의 필요와 위험을 향후 검토 항목으로 문서화하고 현재는 무료 핵심 순환을 검증한다.'
            v['timing_test']='지금은 상점 노출·구매창·영수증 처리를 만들지 않는다. 첫 운반·부화·수입·강화와 실패 후 재도전을 관찰한다. 향후 결제를 도입하기로 조건을 바꿨을 때만 노출·미리보기·구매 이후 행동 시험을 추가한다.'
        else:
            v['cosmetic_option']='선택한 범위는 외형 한 종류다. '+('협동 기여를 표현하는 이름표·기지 장식' if coop else '수집 성과를 표현하는 전시 외형')+'을 제안한다. 수입·속도·성장·승패는 그대로 유지한다. 전시 상대나 표현 욕구가 약하면 외형이 팔리지 않을 수 있다는 반례도 남긴다.'
            v['timing_test']='우리 제안은 첫 수입·강화 경험 이후 외형 한 종류의 미리보기를 선택하게 하는 것이다. 외형 노출·미리보기·구매 취소와 이후 플레이를 비교한다. 부화 대기나 강화 비용을 줄여 주는 성능 상품으로 바꾸지 않는다. 원작 묶음 가격은 참고 자료이며 이번 판매 범위가 아니다.'
        v['decision']=scope+plan['payment_decision']+' '+plan['capacity']
    return v

def validate_conditioned(obj,task,profile):
    p=normalize_profile(profile)
    # Inspect recommendation fields, not descriptions of the original game's products.
    keys={'trend':['onboarding','speed_tradeoff','recommendation'],'critique':['loss_choice','growth_choice','mvp_scope'],'bm':['cosmetic_option','timing_test','decision']}[task]
    for key in keys:
        text=obj[key]
        # A negation in a different sentence must not excuse a positive instruction.
        for clause in re.split(r'[.!?。;\n]|하지만|그러나|대신',text):
            future=bool(re.search(r'향후|나중|도입하기로.*때|조건을.*바꿨을 때',clause))
            for match in re.finditer(r'(?:결제|구매창|상점).{0,12}?(?:구현|연결|띄우|추가|만들)(?:한다|합니다|세요|자|도록|는|지)?',clause):
                nearby=clause[max(0,match.start()-10):match.end()+14]
                negative=bool(re.search(r'않|제외|말|아니|필요 없',nearby))
                if p['monetization']=='off' and not negative and not future:
                    raise ValueError('결제 제외 조건과 구현 권고가 충돌합니다.')
            for match in re.finditer(r'(?:약탈|기지 ?방어).{0,12}?(?:구현|추가|넣)(?:한다|합니다|세요|자|도록|는|지)?',clause):
                nearby=clause[max(0,match.start()-10):match.end()+14]
                if p['style']=='cooperative' and not re.search(r'않|없|제외|아니|말',nearby) and not future:
                    raise ValueError('협동 조건에 플레이어 약탈 구현을 권했습니다.')
    return obj

def render_plan(plan):
    lines=['### 이번에 선택한 설계 조건',plan['summary'],'### 추천안과 선택 이유',plan['recommendation'],plan['reason'],
           '**포기하는 점**: '+plan['tradeoff'],'**다른 안이 맞는 경우**: '+plan['alternative'],
           '### 첫 제작 범위','**포함**: '+' / '.join(plan['included']),'**이번에는 제외**: '+' / '.join(plan['excluded']),
           '**제작 여건**: '+plan['capacity'],'**결제 범위**: '+plan['payment_decision']]
    if plan['risks']:lines+=['**조건 간 주의점**: '+' '.join(plan['risks'])]
    lines+=['### 다음 작업과 완료 기준',plan['next_task'],*['- '+x for x in plan['acceptance']],plan['schedule_note']]
    return '\n\n'.join(lines)
