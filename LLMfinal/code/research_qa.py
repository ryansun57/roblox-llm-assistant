"""Research answers only: no personal production profile or condition mutation."""
import json
from egg_research import POINTS,prepare_deep,render_deep,parse_deep
from egg_loss_case import prepare_loss,focused_brief,OPTIONS,FACTS,parse_loss
from focused_cases import prepare_case,brief,CASES,parse_case

def prepare_research(raw):
    task=raw.get('analysis_task');question=raw.get('question','')
    if not isinstance(question,str) or not 0<len(question.strip())<=1600:
        raise ValueError('질문은 1~1600자로 입력해 주세요.')
    if task in POINTS:
        p=prepare_deep(task);seed=dict(POINTS[task])
    elif task=='first_loss':
        p=prepare_loss();seed=focused_brief(None)
        seed['choice_reason']='첫 성장 재원을 보존하는 안, 첫 실패 뒤 한 번만 재도전을 지원하는 안, 연습 경로를 분리하는 안을 비교한다. 기본 성장 재원 보존은 실패 뒤 재시도할 발판을 남기지만 손실의 긴장을 줄이고 수동 수입만 기다리게 할 수 있다. 어느 안이 좋은지는 실제 실패 원인을 관찰한 뒤 결정해야 한다.'
    elif task in CASES:
        p=prepare_case(task,None);seed=brief(task,None)
    else:raise ValueError('지원하는 연구 질문을 확인하세요.')
    base_system=p['messages'][0]['content']
    if task in POINTS:base_system=base_system.split('\n이번 사용자 조건:')[0]
    base_system='\n'.join(line for line in base_system.splitlines() if not line.startswith('조건의 기간') and not line.startswith('원작 정책'))
    p.pop('design_profile',None);p.pop('decision_plan',None)
    p.update(research_qa=True,question=question)
    p['messages']=[{'role':'system','content':
        base_system+'\nSteal An Egg의 공개 자료와 검토된 설계 초안을 바탕으로 질문에 답한다. '
        '입력 JSON의 키와 의미를 유지해 한국어 문장을 정리하고 JSON 객체 하나만 출력한다. '
        '공식 사실, 설계 제안, 미확인을 구분한다. 장점과 대가, 악용과 검증 방법을 보존한다. '
        '개발 인원·기간·결제·손실 조건을 저장하거나 변경하는 기능은 없다. 개인 제작 조건을 반영했다고 말하지 않는다. '
        '게임이나 Studio를 수정·실행·검증했다고 말하지 않는다. 새 수치·원작 규칙을 지어내지 않는다. '
        '각 문자열은 입력의 구체적 설명을 유지하며 2~3문장으로 작성한다. diagnosis에는 가설과 다른 원인을 구분하는 문장을 유지한다. '
        'JSON 객체 하나만 반환하고 첫 문자는 { 이다. key를 번역하거나 항목을 목록으로 바꾸지 않는다.'},
        {'role':'user','content':'질문: '+question+'\n관련 연구 초안:\n'+json.dumps(seed,ensure_ascii=False,separators=(',',':'))}]
    return p

def parse_research(text,task):
    if task in POINTS:return parse_deep(text,task)
    import re
    obj=json.loads(re.sub(r'^```(?:json)?\s*|\s*```$','',text.strip()).strip())
    if not isinstance(obj,dict) or 'diagnosis' not in obj:raise ValueError('연구 설명 항목이 누락됐습니다.')
    # The uncertainty statement is reference material, not a generated diagnosis.
    # Keep it fixed; validate all model-written explanation fields as before.
    seed=focused_brief(None) if task=='first_loss' else brief(task,None)
    obj['diagnosis']=seed['diagnosis']
    value=json.dumps(obj,ensure_ascii=False)
    return parse_loss(value,None) if task=='first_loss' else parse_case(value,task,None)

def render_research(obj,task):
    if task in POINTS:return render_deep(obj,task)
    if task=='first_loss':
        title='첫 알을 잃은 뒤에도 다시 도전하게 하려면?';evidence=FACTS
        options=[(o['name'],o['rule'],o['cost']) for o in OPTIONS.values()]
    else:
        c=CASES[task];title=c['title'];evidence=c['evidence']
        options=[(o[0],o[1],o[3]) for o in c['options'].values()]
    parts=['## '+title,obj['diagnosis'],'### 검토할 방향',obj['choice_reason'],
        '### 공개 자료와 확인하지 못한 부분',evidence,'### 대안 비교']
    for name,rule,cost in options:parts+=['**'+name+'**',rule,'대가: '+cost]
    parts+=['### 악용과 실패에 대비하기',obj['abuse_response'],
        '### 어떻게 확인할까',obj['test_decision'],'### 판단을 바꿀 근거',obj['revise_when'],
        '원인 가설과 대안은 사전 검토 자료이며, Qwen은 선택 이유·위험·검증 방법을 정리합니다. 제안의 효과와 Studio 실행은 검증하지 않았습니다.']
    return '\n\n'.join(parts)
