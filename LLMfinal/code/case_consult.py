"""Bounded follow-up interpretation; unknown utterances ask instead of guessing."""
import hashlib,json,re
from egg_profile import normalize_profile,LABELS
from egg_loss_case import prepare_loss,render_loss,focused_brief,QUESTION
from focused_cases import CASES,prepare_case,render_case

TOPICS={'first_loss','hatch_wait','growth_gap'}
VERSION='focused-consult-v1'

def state(raw):
 if raw is None:return None
 if not isinstance(raw,dict) or set(raw)!={'version','topic','profile','timebox'} or raw['version']!=VERSION or raw['topic'] not in TOPICS or raw['timebox'] not in ('selected_weeks','one_day'):raise ValueError('집중 상담 상태를 다시 선택해 주세요.')
 return {**raw,'profile':normalize_profile(raw['profile'])}

def prepare_consult(raw):
 previous=state(raw.get('case_state'));p=normalize_profile(raw.get('design_profile',previous['profile'] if previous else None));before=dict(p)
 question=raw.get('question','');requested=raw.get('case_topic')
 if not isinstance(question,str) or not 0<len(question.strip())<=1600:raise ValueError('상담 질문은 1~1600자로 입력해 주세요.')
 if requested is not None and requested not in TOPICS:raise ValueError('지원하는 집중 사례를 선택해 주세요.')
 topic=requested or (previous['topic'] if previous else 'first_loss');timebox=previous['timebox'] if previous else 'selected_weeks'
 n=re.sub(r'\s+','',question);known=bool(requested);changes=[]
 # These are explicit supported expressions, not a claim of general language understanding.
 if not requested:
  if re.search(r'부화|기다리|대기',n) and re.search(r'할일|심심|기다리|대기|부화',n):topic='hatch_wait';known=True
  elif re.search(r'고인물|성장격차|속도|너무빠',n):topic='growth_gap';known=True
  elif re.search(r'첫알|초보|신규',n) and re.search(r'손실|잃|빼앗|약탈|나가|이탈|복구',n):topic='first_loss';known=True
  if re.search(r'협동으로|협동중심|같이돕',n):p.update(style='cooperative',loss='none');known=True
  elif re.search(r'경쟁으로|경쟁중심',n):p['style']='competitive';known=True
  if re.search(r'혼자|1인',n):p['team']='solo';known=True
  elif re.search(r'팀으로|팀개발',n):p['team']='team';known=True
  if re.search(r'하루|(?<!\d)1일(?!\d)',n):timebox='one_day';known=True
  elif re.search(r'(?:일주일|한주|1주)',n):p['weeks']=1;timebox='selected_weeks';known=True
  elif match:=re.search(r'([248])주',n):p['weeks']=int(match[1]);timebox='selected_weeks';known=True
  if re.search(r'결제.*(?:빼|제외|없|안)|과금.*(?:빼|제외|없|안)',n):p['monetization']='off';known=True
  elif re.search(r'외형.*(?:결제|판매|하나|한종류)',n):p['monetization']='cosmetic';known=True
  if re.search(r'기본펫.*(?:잃|빼앗|뺏)|성장자산.*손실',n):
   known=True
   pet_clause=re.split(r'결제|과금|그리고|대신|외형|기간',re.search(r'(?:기본펫|성장자산).*',n)[0])[0]
   protected=bool(re.search(r'않|안|말|보존|지켜|싫|원치|원하지|없',pet_clause))
   if p['style']=='cooperative' and not protected:
    return clarification(previous,p,'현재는 협동·자산 손실 없음이야. 기본 펫을 잃는다는 게 환경 실패인지, 다른 사람에게 빼앗기는 경쟁으로 바꾸자는 뜻인지 알려줘. 조건은 바꾸지 않았어.')
   p['loss']='none' if p['style']=='cooperative' else (('none' if p['loss']=='none' else 'carried') if protected else 'established')
  elif re.search(r'운반.*알만|운반중만',n):p['loss']='carried';known=True
  elif re.search(r'손실없|자산.*지켜|아무것도.*잃지',n):p['loss']='none';known=True
  if any(token not in {'1일','1주','2주','4주','8주'} for token in re.findall(r'\d+(?:일|주)',n)):return clarification(previous,before,'지금 기간 변경은 하루 또는 1·2·4·8주를 지원해. 원하는 기간을 다시 골라줘. 기존 조건은 유지했어.')
 if not known:return clarification(previous,before,'어느 조건을 바꾸려는지 좁혀줘. 예: “기본 펫도 잃게 하고 싶어”, “혼자 하루 만에 만들려면?”, “부화 중 할 일이 없어”, “고인물이 너무 빨라”. 현재 분석 조건은 유지했어.')
 try:p=normalize_profile(p)
 except ValueError:return clarification(previous,before,'협동과 플레이어 자산 손실 조건이 충돌해. 협동을 유지할지 경쟁으로 바꿀지 알려줘. 기존 조건은 유지했어.')
 old_time=previous['timebox'] if previous else 'selected_weeks'
 for k in p:
  if p[k]!=before[k]:changes.append((str(before[k])+'주 → '+str(p[k])+'주') if k=='weeks' else LABELS[k][before[k]]+' → '+LABELS[k][p[k]])
 if timebox!=old_time:changes.append('집중 상담 목표: '+('하루' if timebox=='one_day' else str(p['weeks'])+'주'))
 if previous and topic!=previous['topic']:changes.append('분석 주제 변경: '+title(previous['topic'])+' → '+title(topic))
 prepared=prepare_loss(p) if topic=='first_loss' else prepare_case(topic,p)
 if timebox=='one_day':
  content=prepared['messages'][1]['content'];start=content.index('{');seed=json.loads(content[start:])
  seed['choice_reason']+=' 하루 목표에서는 이 안 전체를 완성하지 않는다. 획득·운반·한 종결의 로컬 시연과 규칙 문서까지만 우선하고 저장·결제·매칭은 후속으로 둔다.'
  seed['revise_when']+=' 하루 안에 상태 종결을 재현하지 못하면 맵·외형을 늘리지 않고 획득과 귀환 한 경로로 더 줄인다.'
  prepared['messages'][1]['content']=content[:start]+'하루 목표의 검토 초안:\n'+json.dumps(seed,ensure_ascii=False,separators=(',',':'))
  plan=prepared['decision_plan'];plan['focus_timebox']='one_day';plan['schedule_note']='하루는 이번 집중 상담의 목표다. 전체 게임·저장·결제 구현 완료를 보장하지 않는다.'
  plan['plan_id']=hashlib.sha256((plan['plan_id']+'|one_day').encode()).hexdigest()[:16]
 prepared.update(case_state={'version':VERSION,'topic':topic,'profile':p,'timebox':timebox},case_changes=changes,
   case_followup=bool(previous and not requested and topic==previous['topic']),case_question=question)
 return prepared

def title(topic):return {'first_loss':'첫 손실·재도전','hatch_wait':'부화 대기','growth_gap':'성장 격차'}[topic]

def clarification(previous,profile,message):
 return {'case_clarification':message,'case_state':previous,'design_profile':profile,'mode':'type_analysis','intent':'case_clarification'}

def render_consult(obj,prepared):
 topic=prepared['analysis_task'];p=prepared['design_profile'];st=prepared['case_state']
 if prepared['case_followup']:
  parts=['## 기존 설계에서 바뀌는 점',*['- '+s for s in prepared['case_changes']]]
  if not prepared['case_changes']:parts+=['조건은 유지하고 이번 질문에 연결되는 판단을 다시 확인한다.']
  parts+=['### 수정한 추천과 대가',obj['choice_reason'],'### 새로 확인할 악용·실패',obj['abuse_response'],
   '### 유지할 관찰과 판단',obj['test_decision'],'### 이 안을 다시 바꿀 때',obj['revise_when'],
   '**유지한 조건**: '+prepared['decision_plan']['summary']]
  result='\n\n'.join(parts)
 else:result=render_loss(obj,p) if topic=='first_loss' else render_case(obj,topic,p)
 if st['timebox']=='one_day':result+='\n\n### 하루 목표로 줄일 범위\n전체 게임 완성이 아니라 획득→운반→성공 또는 실패 한 종결을 로컬에서 시연하는 것이 우선이다. 영속 저장·결제·별도 매칭은 이번 완료 범위에서 제외하고 미검증으로 기록한다. 일반 기간 선택은 '+str(p['weeks'])+'주로 남아 있으며 집중 상담만 하루 범위로 검토 중이다.'
 result+='\n\n작성한 사례·조건 해석 규칙을 Qwen이 정리한 제안이다. 임의의 질문을 완벽히 이해하거나 실제 게임·Studio를 실행한 결과는 아니다.'
 return result
