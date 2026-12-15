"""Two connected authored design cases, with bounded Qwen editing."""
import json,re
from egg_profile import normalize_profile,make_plan,validate_conditioned
from egg_loss_case import FIELDS,SOURCES

CASES={
 'hatch_wait':{'title':'부화 대기 중 할 일이 없다면?',
 'evidence':'원작 설명에는 부화와 펫 수입이 연결되고 공개 상품에는 알 성장·즉시 부화가 있다. 그러나 실제 첫 부화 시간·접속을 종료해도 성장하는지·대기 중 이탈 원인은 확인하지 않았다.',
 'options':{
  'first_short':('첫 알만 짧게, 다음 알은 별도 검토','첫 알의 운반→부화→수입 연결을 먼저 보여준다. 모든 알을 즉시 부화시키는 것은 아니다.','보상의 의미를 빨리 배운다.','첫 알과 후반 알의 대기 규칙을 구분해야 하며 예상 시간을 숨기면 이후 대기를 불공정하게 느낄 수 있다.','클라이언트 시계나 재접속으로 부화 시각을 당기지 못하게 서버 완료 시각·수령 ID를 확인한다.'),
  'parallel':('기다리는 동안 의미 있는 다른 행동','대기 중 다음 운반 경로·펫 배치 중 하나를 선택하고 부화 완료 신호로 돌아오게 한다.','접속 중 선택을 남기고 다음 보상에 준비할 수 있다.','목록만 늘리면 바쁨만 생긴다. 자동 수입과 운반까지 겹치면 복귀 신호를 놓치거나 일감을 강요받을 수 있다.','다른 활동 보상과 부화 수령을 별도 ID로 처리하고 반복 클릭으로 같은 보상을 받지 못하게 한다.'),
  'offline':('접속 종료 후 돌아와 수령','서버에 완료 시각을 저장해 재접속 시 부화 상태를 복구하는 안이다.','플레이 시간을 붙잡지 않고 복귀 목표를 만들 수 있다.','저장·복구 비용이 커지고 첫 경험에는 게임을 배우기 전에 나갈 이유를 줄 수 있다. 오프라인 성장은 원작 확인 사실이 아니다.','기기 시각 대신 저장된 서버 시각을 쓰고 저장 실패·이중 접속·수령 중 종료를 시험한다.')},
 'tests':['완료 직전·직후 수령 요청 반복: 펫은 한 번만 지급','수령과 접속 종료가 겹침: 완료 시각·수령 상태 복구','대기 표시와 실제 완료 상태 불일치: 화면을 서버 상태로 갱신','다른 활동 중 완료: 신호를 놓쳐도 수령 권리 유지'],
 'measure':'첫 알 운반 완료 인원 중 부화·첫 수입까지 도달한 인원을 구분한다. 대기 중 퇴장과 다른 활동 완료도 기록한다. 성공한 사람의 평균 대기만 비교하지 않고 미완료도 남긴다. 대기 길이와 보상 확률·수입을 동시에 바꾸지 않는다.',
 'prompt':'알마다 서버 완료 시각과 수령 ID를 정의하라. 클라이언트 타이머는 표시용으로만 쓰고 완료·수령을 결정하지 못하게 하라. 정상 완료/반복 수령/완료 직전 종료/재접속/저장 실패를 표로 작성하라. 오프라인 성장은 선택한 범위일 때만 설계하고 실제 구현·시험을 했다고 하지 마라.'},
 'growth_gap':{'title':'성장한 이용자의 속도가 너무 빠르다면?',
 'evidence':'원작 설명은 러닝머신 속도 훈련과 알 약탈을 안내한다. 실제 속도 공식·상한·약탈 판정·신규 보호·매칭은 공개 설명만으로 확인하지 못했다. 성장 격차가 이탈의 원인이라는 가설도 검증 전이다.',
 'options':{
  'round_cap':('경쟁 회차에만 공통 속도 범위','성장 속도는 개인 진행에 남기고, 같은 목표로 겨루는 회차에서만 공통 속도 범위로 비교한다.','성장 수치와 조작·경로 선택의 영향을 구분하기 쉽다.','강화한 속도를 경쟁에 못 쓰면 성장 가치가 약해진다. 갑자기 느려지는 이유와 적용 경계를 안내해야 한다.','클라이언트가 회차 이탈·재진입으로 상한을 피하지 못하게 서버 회차 상태와 적용 속도를 확인한다.'),
  'route_choice':('위험과 보상이 다른 경로','느려도 접근 가능한 기본 경로와 선택형 위험 경로를 나누고 기본 진행을 보장한다.','친구를 다른 서버로 나누지 않으면서 경로 선택을 남긴다.','빠른 이용자가 안전 경로까지 독점하면 해결되지 않는다. 숨은 최적 경로가 하나뿐이면 선택은 형식이 된다.','진입 캠핑·짧은 경로 왕복 독점과 보호 구간에서 일반 희귀 알 운반을 시험한다.'),
  'matching':('성장 단계별 상대 구분','성장 단계가 가까운 이용자끼리 경쟁하는 안이다.','수치 격차를 줄인 상대와 겨룰 수 있다.','친구가 갈리고 인원이 적으면 대기·빈 회차가 늘어난다. 표시 레벨만 같아도 실제 속도·장비는 다를 수 있다.','일부러 성장 수치를 낮춰 초보 그룹에 들어오거나 파티를 이용하는 경우를 검토한다.')},
 'tests':['같은 경로·같은 속도로 초보/숙련 조작 차이부터 비교','경쟁 진입·퇴장·사망·재접속 후 속도 적용 복구','빠른 이용자의 안전 경로 독점과 초보의 재시도 가능 여부','협동에서는 뒤처진 이용자의 기여와 목표 완료 참여 확인'],
 'measure':'신규·성장 이용자의 같은 경로 귀환 성공·실패 후 재시도와 다음 강화까지 시간을 나눈다. 공통 속도에서도 실패하면 조작·경로 문제를 먼저 본다. 서버 지연과 입력 기기도 구분하며 실패 전부를 성장 격차 탓으로 돌리지 않는다.',
 'prompt':'개인 성장 속도와 경쟁 회차 적용 속도를 별도 상태로 설계하라. 실제 수치와 상한은 가정값이라고 표시하고 서버가 회차·경계·원래 속도 복구를 결정하게 하라. 진입/퇴장/사망/재접속/파티/입력 기기 차이의 시험표를 먼저 작성하라. 별도 매칭은 선택한 안일 때만 포함하라.'}}

def brief(task,profile):
 p=normalize_profile(profile);c=CASES[task]
 selected='first_short' if task=='hatch_wait' else 'round_cap'
 if task=='hatch_wait':
  diagnosis='운반을 끝냈는데 부화·첫 수입을 보기 전에 멈추면 내가 왜 알을 가져왔는지 배우기 전에 기다림만 경험할 수 있다. 대기 자체와 완료 신호를 놓친 경우를 구분하고 원작 이탈 원인으로 단정하지 않는다.'
  reason='첫 버전은 첫 알만 짧게 부화시키는 안을 권한다. 대기 중 활동을 새로 만들거나 오프라인 저장부터 붙이는 비용보다 운반·펫·수입 연결을 먼저 확인한다. 이후 알의 대기를 없애는 결정은 아니며 첫 알과 다른 규칙을 미리 보여줘야 한다.'
  change='완료해도 알아채지 못하면 시간을 더 줄이기 전에 완료 신호와 수령 동선을 수정한다. 첫 수입을 이해한 뒤 대기에 이탈이 몰리면 의미 있는 병행 행동 한 가지를 비교한다. 단순 클릭 일감을 추가하는 것은 대안이 아니다.'
 else:
  diagnosis='빠른 이용자의 귀환 성공이 높아도 속도·경로 숙련·입력 기기·서버 지연이 함께 다를 수 있다. 공통 속도와 같은 경로에서 먼저 비교해 격차가 조작 문제인지 성장 수치 문제인지 나누는 것이 우리 검증 가설이다.'
  reason='첫 버전은 경쟁 회차에서만 공통 속도 범위를 비교할 것을 권한다. 성장별 매칭보다 친구를 나누지 않고 한 경로에서 시험할 수 있다. 대신 강화한 속도를 겨루기에 못 쓰는 대가가 있어 개인 진행에서의 강화 가치를 따로 남겨야 한다.'
  change='공통 속도에서도 초보가 실패하면 상한을 더 낮추기보다 경로·회피 기회·안내를 확인한다. 조작은 가능한데 성장 속도 가치가 사라졌다는 관찰이 남으면 위험 경로를 나누는 안을 비교한다. 인원이 적은 단계에서 매칭을 먼저 붙이지 않는다.'
  if p['style']=='cooperative':
   selected='route_choice';reason='협동 조건에서는 상대를 이기도록 속도를 맞추기보다 느린 사람도 완수할 수 있는 기본 경로와 역할을 먼저 권한다. 경쟁 회차 상한과 성장별 매칭부터 넣을 이유는 약하다. 빠른 사람만 운반을 끝내면 다른 사람은 구경하게 되므로 개인 기여를 남겨야 한다.'
   change='느린 사람도 도착하지만 기여가 없으면 속도를 바꾸기 전에 역할·기여 표시를 확인한다. 같은 경로에서 빠른 사람의 독점이 반복되면 공동 목표 완료 조건을 수정한다. 협동을 PvP 약탈로 바꿔 해결하지 않는다.'
 o=c['options'][selected]
 return {'choice_id':selected,'diagnosis':diagnosis,'choice_reason':reason,
 'abuse_response':o[4]+' 정상 이용자의 늦은 요청과 악용을 구분하고, 한 번의 이상 신호만으로 영구 제재를 정하지 않는다.',
 'test_decision':c['measure'],'revise_when':change}

def prepare_case(task,profile):
 p=normalize_profile(profile);plan=make_plan(p);b=brief(task,p)
 system='''검토한 Roblox 사례를 한국어로 정리한다. JSON의 choice_id와 다섯 키를 그대로 유지한다.
diagnosis는 가설과 다른 원인, choice_reason은 선택 이유와 대가, abuse_response는 악용 대응,
test_decision은 관찰과 비교, revise_when은 추천 변경 기준이다. 항목 간 같은 설명을 반복하지 않는다.
조건의 기간은 예정 목표다. 개발자가 이미 제작·달성·완료했다고 쓰지 않는다. diagnosis는 개발 진행 보고가 아니라 플레이어 행동의 원인 가설이며 입력의 다른 원인 구분을 반드시 유지한다.
각 값은 2~3문장으로 구체적인 조건을 보존한다. 원작 실제 규칙·시간·효과·측정·테스트 통과를 지어내지 않는다.
JSON 객체 하나만 출력한다. 추가 키·코드·서문 없이 입력의 뜻을 유지한다.'''
 return {'mode':'type_analysis','analysis_type':'steal_egg_deep','analysis_task':task,'intent':task,'guide_id':'base',
 'reference_place_ids':[107778070777162],'question':CASES[task]['title'],'sources':SOURCES,'design_profile':p,'decision_plan':plan,
 'max_tokens':1536,'messages':[{'role':'system','content':system},{'role':'user','content':'다음 JSON 문자열을 검토한 뜻 그대로 정리하라. diagnosis를 전체 요약이나 개발 진행 보고로 바꾸지 말고 원문 가설을 유지하라.\n'+json.dumps(b,ensure_ascii=False,separators=(',',':'))}]}

def parse_case(text,task,profile):
 obj=json.loads(re.sub(r'^```(?:json)?\s*|\s*```$','',text.strip()).strip())
 if not isinstance(obj,dict) or set(obj)!=set(FIELDS)|{'choice_id'} or obj.get('choice_id')!=brief(task,profile)['choice_id']:raise ValueError('집중 사례의 항목·선택이 맞지 않습니다.')
 if any(not isinstance(obj[k],str) or not 55<=len(obj[k])<=450 for k in FIELDS):raise ValueError('집중 사례의 설명이 누락되거나 너무 깁니다.')
 if re.search(r'달성했|제작했|개발했|완료했',obj['diagnosis']):raise ValueError('진단에 수행하지 않은 개발 진행을 썼습니다. 입력의 원인 가설과 다른 설명을 그대로 보존하세요.')
 if not re.search(r'구분|가설|원인|단정|나눠|신호',obj['diagnosis']):raise ValueError('diagnosis에서 원인 가설과 다른 원인의 구분이 빠졌습니다. 해당 입력 문자열을 그대로 유지하세요.')
 if len(set(obj[k] for k in FIELDS))!=len(FIELDS):raise ValueError('집중 사례가 반복됐습니다.')
 if re.search(r'\d[\d,.]*\s*(?:%|퍼센트)|(?:직접|이미|실제로).{0,12}(?:검증했|확인했|플레이했)|(?:테스트|시험).{0,6}통과',' '.join(obj[k] for k in FIELDS)):raise ValueError('미측정 수치·수행 주장이 있습니다.')
 validate_conditioned({'cosmetic_option':obj['choice_reason'],'timing_test':obj['abuse_response'],'decision':obj['revise_when']},'bm',profile)
 return obj

def render_case(obj,task,profile):
 c=CASES[task];p=make_plan(profile);chosen=c['options'][obj['choice_id']]
 parts=['## '+c['title'],'### 이번 추천',chosen[0],obj['choice_reason'],'**조건**: '+p['summary'],
 '### 원인 가설과 확인 범위',obj['diagnosis'],c['evidence']+' 아래 대안은 우리 시제품 제안이다.']
 for key,o in c['options'].items():parts+=['### '+o[0]+(' · 추천' if key==obj['choice_id'] else ''),'**규칙**: '+o[1],'**얻는 것**: '+o[2],'**대가**: '+o[3],'**악용·실패 대응**: '+o[4]]
 parts+=['### 선택안을 검증하는 방법',obj['abuse_response'],obj['test_decision'],'### 추천을 바꿀 조건',obj['revise_when'],
 '### 구현 실패 경로',*['- '+t for t in c['tests']],
 '### 개발 에이전트에게 전달할 요청문','우리 시제품 제안이며 원작 구현이 아니다. 조건: '+p['summary']+'\n선택안: '+chosen[0]+'\n'+c['prompt'],
 '대안·선정 기준은 작성한 자료이며 Qwen이 관련 초안을 정리한다. 원작 직접 관찰·이용자 효과 측정·Studio 실행·새 LoRA 학습 결과가 아니다.']
 return '\n\n'.join(parts)
