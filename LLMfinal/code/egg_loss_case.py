"""A focused decision case. Authored rules and model judgment are distinct."""
import json,re
from egg_profile import normalize_profile,make_plan,validate_conditioned

TASK='first_loss'
QUESTION='초보자가 첫 알을 잃어도 다시 도전하게 하려면 어떻게 설계할까?'
SOURCES=[{'title':t,'url':u} for t,u in [
 ('Steal An Egg · 제작자 공개 설명','https://www.roblox.com/games/107778070777162/Steal-An-Egg'),
 ('서버 입력·권한 검증','https://create.roblox.com/docs/scripting/security/client-server-boundary'),
 ('진행 단계 분석','https://create.roblox.com/docs/production/analytics/funnel-events'),
 ('복귀율 정의','https://create.roblox.com/docs/production/analytics/retention'),
 ('서버 데이터 저장','https://create.roblox.com/docs/cloud-services/data-stores')]]
FACTS='제작자 공개 설명은 알 획득·부화·펫 수입·강화·속도 훈련·다른 이용자 알 약탈을 안내한다. 첫 알 보호·실제 손실 대상·복구 정책·첫 부화 시간·재도전율은 이 설명으로 확인할 수 없다. 직접 플레이 관찰은 확보하지 않았다.'
OPTIONS={
 'anchor':{'name':'A · 기본 성장 재원을 먼저 보존',
 'rule':'경쟁 전에 귀속 기본 펫 하나와 첫 수입을 경험하게 한다. 이후 이번에 운반하던 알만 잃고 기본 펫·기존 잔액은 유지하는 안이다.',
 'gain':'실패해도 다음 시도의 준비가 남는다. 첫 손실이 성장 전체의 중단으로 이어지는 것을 줄일 수 있다.',
 'cost':'기지 전체를 지키는 긴장은 약해진다. 기본 수입만 기다리는 편이 유리해지면 운반할 동기도 약해진다.',
 'abuse':'기본 펫은 거래·양도·복제 대상에서 빼고 최초 튜토리얼 보상 ID로 한 번만 지급한다. 재접속·사망으로 지급 권한을 초기화하지 않는다.',
 'burden':'상대적으로 작음: 소유 구분과 최초 지급 기록이 필요하다. 저장·재접속 복구가 자동으로 해결되는 것은 아니다.'},
 'retry':{'name':'B · 첫 손실 뒤 1회 재도전 지원',
 'rule':'서버에서 확인된 첫 운반 실패 뒤 낮은 등급의 귀속 연습 알에 재도전할 권리만 한 번 제공한다. 잃은 희귀 알의 가치나 현금을 복제하지 않는다.',
 'gain':'실패 원인을 안내한 직후 다음 행동을 연결한다. 이미 성공한 사람까지 오래 보호할 필요는 없다.',
 'cost':'실패가 성공보다 이득이면 일부러 죽는 전략을 만든다. 경로·조작 문제가 원인이면 지원을 받아도 다시 실패한다.',
 'abuse':'서버 운반 기록·실패 ID·계정별 사용 기록을 확인한다. 같은 실패 재전송은 한 번만 처리하고 양도·자진 폐기에는 지급하지 않는다.',
 'burden':'상대적으로 큼: 진짜 실패 판별·중복·동시 요청·재접속·저장 실패를 처리해야 한다. 보상 버튼 하나로 끝나지 않는다.'},
 'practice':{'name':'C · 첫 성장까지 안전한 연습 경로',
 'rule':'공개 경쟁과 분리한 짧은 연습 운반을 제공한다. 첫 펫 수입·강화를 경험한 뒤 경쟁 경로를 선택하게 하며 임의의 보호 시간 만료만으로 내보내지 않는다.',
 'gain':'조작·운반·보상 연결을 먼저 배운다. 규칙을 몰라서 실패한 것인지 상대와 겨뤄서 실패한 것인지 구분하기 쉽다.',
 'cost':'별도 경로와 경계 처리가 필요하다. 연습 보상이 가장 효율적이면 경쟁으로 이동할 동기가 사라진다.',
 'abuse':'연습 보상을 계정 진행에 묶고 거래 불가 기본 보상으로 제한한다. 보호 상태로 일반 희귀 알을 운반하거나 경계 밖을 공격하는 혼합 경로를 막는다.',
 'burden':'중간 이상: 경로·졸업·경계·보상을 함께 시험한다. 짧은 1인 시제품에서는 큰 안전 구역보다 작은 연습 회차를 권한다.'}}
FIELDS=('diagnosis','choice_reason','abuse_response','test_decision','revise_when')

def context(profile):
 p=normalize_profile(profile);plan=make_plan(p)
 if p['style']=='cooperative':
  fit='현재는 협동·자산 손실 없음이다. 환경 사망·운반 취소 후 재도전으로 해석하고 PvP 약탈을 새로 넣지 않는다. 기본 펫 보존을 우선한다. 공동 기여를 운반 거리만으로 보상하면 제자리 왕복으로 부풀릴 수 있어 회차 완료·참여 자격·개인 첫 진행을 구분한다.'
 elif p['loss']=='none':
  fit='경쟁이어도 자산 손실 없음이다. 기록 경쟁 패배로 기본 펫·잔액을 차감하지 않는다. 환경 운반 실패와 점수 패배를 구분한다.'
 elif p['loss']=='established':
  fit='성장 자산까지 손실 선택은 유지한다. A안은 귀속 기본 펫만 예외로 보존하는 수정 제안임을 명시한다. 운반 알만 손실로 자동 변경했다고 하지 않는다. 예외를 원치 않으면 C안에서 첫 성장 경험을 분리하는 안과 비용을 비교한다.'
 else:
  fit='운반 중 알만 손실이다. 부화한 기본 펫·누적 재화를 차감하면 조건 위반이다. 실패 뒤 다음 시도에 필요한 접근·이동·기본 수입이 남는지 확인한다.'
 if p['team']=='solo' and p['weeks']<=2:fit+=' 짧은 1인 목표에서는 A안의 최소 소유·지급 구분부터 권한다. B의 저장·동시 요청과 C의 별도 경로 비용을 비교한다.'
 fit+=(' 결제 제외: 재도전을 결제·광고 시청으로 막거나 유료 부활을 추가하지 않는다.' if p['monetization']=='off' else ' 외형만 검토하므로 손실 복구·부활·보호를 성능 상품으로 팔지 않는다.')
 return p,plan,fit

def focused_brief(profile):
 p,plan,fit=context(profile)
 selected='practice' if p['loss']=='established' else 'anchor'
 if selected=='practice':
  reason='성장 자산 손실의 긴장을 유지하려는 조건에서는 C안으로 첫 학습만 분리하는 안을 권한다. A안은 기본 펫 손실 예외를 새로 정해야 하고 B안은 이미 잃은 성장 가치를 복원하지 못한다. 별도 연습 회차·경계 비용을 감수하는 선택이다.'
  abuse='연습 보호를 유지한 채 일반 희귀 알을 운반하거나 연습 보상을 반복 수령하면 성장·약탈 경쟁을 우회한다. 서버에서 연습 보상 ID·계정 졸업 상태·경로 경계를 구분하고 공개 경쟁 대상은 보호 구간으로 들이지 않는다.'
  change='연습에서는 성공하지만 공개 경로 진입 직후 다시 퇴장한다면 연습을 더 길게 늘리기보다 실제 경쟁 격차를 확인한다. 성장 자산 손실로 회복이 막히는 관찰이 남으면 기본 펫 예외인 A안을 사용자와 비교한다.'
 else:
  reason='첫 버전은 A안으로 기본 펫과 첫 수입을 먼저 보존할 것을 권한다. B안의 실패 판별·재지급과 C안의 별도 경로보다 기존 소유 구분에 집중한다. 모든 성장 자산을 지키는 긴장은 약해지고 기본 수입만 기다리는 부작용도 남는다.'
  if p['style']=='cooperative':reason='협동 조건에서는 A안으로 개인의 첫 펫·수입을 남겨 공동 운반 실패에도 진행이 사라지지 않게 한다. B안의 실패 지원보다 기본 성장 경로를 단순하게 만들고 C안의 별도 공간 비용을 줄인다. 기여 표시가 없으면 남이 다 하고 나는 구경하는 문제가 남는다.'
  if p['loss']=='established':reason+=' 성장 자산 손실 선택 전체를 바꾸는 것이 아니라 귀속 기본 펫만 예외로 보존하자는 수정 제안이다.'
  abuse='계정 최초 보상 기록이 사망·재접속 때 초기화되면 기본 펫을 반복 획득할 수 있다. 최초 보상 ID와 보유 기록을 함께 확인하고 기본 펫은 거래·복제에서 제외한다. 저장이 불명확할 때 성공으로 간주해 다시 지급하지 않는다.'
  change='기본 수입이 남는데도 재도전하지 않으면 보상을 늘리기 전에 조작·경로 안내를 확인한다. 길을 이해하지 못하는 관찰이 반복되면 C안의 작은 연습 회차를 비교한다. 기본 수입만 기다리면 운반 보상의 의미부터 조정한다.'
 return {'choice_id':selected,
 'diagnosis':'첫 알 손실이 부화·첫 수입보다 앞서면 다음 시도의 재원과 목표를 이해하기 전에 진행이 끊길 수 있다. 이는 우리 설계 가설이다. 실제 원작 이탈 원인으로 단정하지 않고 조작 실패·대기·접속 종료라는 다른 설명을 나눠 확인한다.',
 'choice_reason':reason,'abuse_response':abuse,
 'test_decision':'첫 손실을 관찰한 사람 전체를 분모로 같은 세션 재획득 시도를 기록하고 퇴장도 남긴다. 재도전하지 않는 이유가 재원 소실인지 경로·조작인지 관찰한다. 성공까지 시간·미완료·중복 지급을 나눠 보고 즉시 D1 개선이라고 결론내리지 않는다.',
 'revise_when':change}


def prepare_loss(profile=None):
 p,plan,fit=context(profile);brief=focused_brief(p)
 system="""검토한 Roblox 설계 사례를 한국어로 정리한다. 아래 JSON의 choice_id와 다섯 키를 그대로 유지한다.
각 값은 역할이 다르다: diagnosis=인과 가설과 다른 설명, choice_reason=현재 조건의 선택 이유와 대가,
abuse_response=악용 경로와 대응, test_decision=분모와 관찰 방법, revise_when=추천을 바꿀 관찰 결과.
각 설명은 2~3문장으로 유지하고 다른 항목의 문장으로 바꾸거나 반복하지 않는다. 실제로 측정·플레이·검증했다고 말하지 않는다.
원작 정책·숫자·API를 지어내지 않는다. 협동에 PvP 약탈, 손실 없음에 자산 차감, 결제 제외에 유료 복구를 새로 넣지 않는다.
JSON 객체 하나만 출력한다. 코드·서문·추가 키 없이 입력의 구체적인 명사·조건·반례·분모를 보존한다."""
 return {'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':TASK,'intent':TASK,'guide_id':'base',
 'reference_place_ids':[107778070777162],'question':QUESTION,'sources':SOURCES,'design_profile':p,'decision_plan':plan,
 'max_tokens':1536,'messages':[{'role':'system','content':system},{'role':'user','content':'조건: '+plan['summary']+'\n주의: '+fit+'\n검토한 사례 JSON:\n'+json.dumps(brief,ensure_ascii=False,separators=(',',':'))}]}

def parse_loss(text,profile):
 text=re.sub(r'^```(?:json)?\s*|\s*```$','',text.strip()).strip();obj=json.loads(text)
 if not isinstance(obj,dict) or set(obj)!=set(FIELDS)|{'choice_id'} or obj.get('choice_id') not in OPTIONS:raise ValueError('손실 분석의 필수 항목 또는 대안 선택이 맞지 않습니다.')
 for k in FIELDS:
  if not isinstance(obj[k],str) or not 55<=len(obj[k])<=450:raise ValueError('손실 분석 설명의 길이·형식을 확인하세요.')
 if obj['choice_id']!=focused_brief(profile)['choice_id']:raise ValueError('검토한 추천안을 임의 변경했습니다.')
 if len(set(obj[k] for k in FIELDS))!=len(FIELDS):raise ValueError('손실 분석이 반복됐습니다.')
 text=' '.join(obj[k] for k in FIELDS)
 if re.search(r'```|\d[\d,.]*\s*(?:%|퍼센트)|(?:실제로|이미|직접).{0,12}(?:확인했|검증했|통과했|플레이했)|(?:테스트|시험).{0,6}통과',text):raise ValueError('미측정 수치·수행 주장이 있습니다.')
 validate_conditioned({'cosmetic_option':obj['choice_reason'],'timing_test':obj['abuse_response'],'decision':obj['revise_when']},'bm',profile)
 return obj

def implementation_prompt(profile,choice):
 p,plan,fit=context(profile);o=OPTIONS[choice]
 return ('우리 시제품 설계 요청. 원작의 검증된 구현이나 완성 코드가 아니다.\n조건: '+plan['summary']+'\n선택안: '+o['name']+'\n규칙: '+o['rule']+'\n제약: '+fit+
 '\n서버가 가진 알 ID·소유자·운반 회차·상태 버전으로 획득/귀환/실패를 결정하라. Client는 의도만 보내며 금액·보상 여부·소유권을 정하지 못한다.'+
 '\nAVAILABLE→CARRIED→DELIVERED 또는 LOST 중 회차별 종결은 하나만 허용하라. 요청 재전송은 상태·보상을 바꾸지 않는다. 종료 때도 같은 실패 정책을 적용한다.'+
 '\n최초 귀속 보상의 지급 기록과 보유 상태를 함께 설계하라. 저장 결과가 불명확하면 성공으로 가정해 재지급하지 말고 조회·복구 경로를 정하라. 세션 간 소유권 이전은 이번 범위에서 제외한다.'+
 '\n성공/사망/퇴장/중복/동시 귀환과 손실/저장 실패/재접속을 표로 먼저 작성하고 배치와 최소 구현 순서를 제안하라. 구현·Studio 실행을 했다고 하지 말고 실행할 시험을 적어라.')

def render_loss(obj,profile):
 p,plan,fit=context(profile);chosen=OPTIONS[obj['choice_id']]
 parts=['## 첫 알 손실 뒤 재도전 · 한 질문 깊게 보기','### 지금 내릴 결정',chosen['name'],obj['choice_reason'],
 '**현재 조건**: '+plan['summary'],'**조건 해석**: '+fit,'### 왜 이 지점이 중요한가',obj['diagnosis'],
 '### 근거와 아직 모르는 것',FACTS+' 아래 세 안은 원작 규칙이 아닌 우리 시제품 설계다.']
 for key,o in OPTIONS.items():
  parts+=['### '+o['name']+(' · 이번 추천' if key==obj['choice_id'] else ''),'**규칙**: '+o['rule'],'**얻는 것**: '+o['gain'],'**잃는 것**: '+o['cost'],'**악용과 대응**: '+o['abuse'],'**구현 부담**: '+o['burden']]
 parts+=['### 이 추천도 실패하는 경우',obj['abuse_response'],'### 무엇을 보면 결정을 바꿀까',obj['test_decision'],obj['revise_when'],
 '**비교 방법**: 첫 손실 처리만 바꾸고 알 확률·부화 시간·수입·강화 가격은 고정한다. 신규/기존 이용자와 입력 기기를 나눠 기록한다. 작은 시연은 동작 확인이며 인과 효과 검증이 아니다.',
 '**측정 정의**: 같은 세션의 재획득 시도 인원 ÷ 첫 손실 관찰 인원. 퇴장한 사람도 분모에 남긴다. 성공까지 시간은 미완료·퇴장도 따로 기록한다. 성공자 평균만으로 개선이라 판단하지 않는다. D1은 다음 날 실제 복귀를 별도로 확인한다.',
 '**기록 위치**: Studio에서는 로컬 로그로 상태 전이를 확인한다. Roblox Analytics 퍼널 이벤트는 게시된 게임의 서버에서 전송한다. Studio 전송 성공으로 보고하지 않는다. 손실·재시도 원시 사건도 남기고 자동 누적된 퍼널 이전 단계를 실제 완료 증거로 쓰지 않는다.',
 '### 구현 전에 확인할 실패 경로',
 '- 같은 알을 둘이 동시 획득: 한 명만 운반자.\n- 귀환과 사망이 겹침: 회차 종결은 DELIVERED/LOST 하나, 보상 최대 한 번.\n- 요청 재전송·재접속: 계정의 귀속 기본 보상이 늘어나지 않음.\n- 저장 실패·지연: 지급 성공으로 단정하지 않고 상태를 복구.\n- 일부러 실패 반복: 희귀 알·현금이 생성되지 않고 기본 성장 경로만 남음.',
 '### 개발 에이전트에게 전달할 요청문',implementation_prompt(p,obj['choice_id']),
 '### 다음으로 확보할 관찰','새 계정의 첫 운반→부화→첫 수입 화면과 순서를 기록한다. 경쟁 시작 시점·손실 대상·사망/퇴장 뒤 남는 자산·재접속 뒤 보호 여부를 구분한다. 타인의 화면이면 신규 이용자라고 추정하지 않는다. 현재 이 관찰이 없어 원작 복구 정책은 결론내리지 않는다.',
 '대안 선택·규칙·시험 항목은 작성한 설계 자료이며 Qwen은 조건에 맞춰 검색한 사례 초안을 정리한다. 모델이 세 안을 독립적으로 연구·검증한 결과는 아니다. Studio 구현·이용자 실험·새 LoRA 학습 결과가 아니다.']
 return '\n\n'.join(parts)
