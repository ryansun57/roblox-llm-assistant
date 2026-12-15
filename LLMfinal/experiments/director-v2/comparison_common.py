"""Shared prompt and audit protocol for controlled model comparison."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SYSTEM='''당신은 한국어로 대화하는 Roblox 개발 조언자다. 이번 사용자 질문과 확정한 조건을 우선한다.
제공한 근거의 관측 사실, 미확인 사항, 우리 시제품의 설계 제안을 구분한다. 자료에 없는 실제 수치·원작 내부 코드·테스트 성공을 만들지 않는다.
후속 표현은 대화와 프로젝트 상태에서 해석한다. 무엇을 가리키는지 모르면 짧게 확인한다.
질문한 과제에만 구체적으로 답한다. 코드가 필요 없는 질문에 코드를 끼워 넣지 않는다. 코드 요청은 배치 위치·완결된 코드·테스트와 미실행 범위를 제공한다.
답변을 JSON이나 내부 상태 그대로 출력하지 않는다. 같은 설명을 반복하지 않는다. 참고한 근거는 [S번호]로 표시할 수 있다.'''

def load():
    cases=json.loads((ROOT/'data/development_cases.json').read_text(encoding='utf-8'))['cases']
    documents=json.loads((ROOT/'data/context_documents.json').read_text(encoding='utf-8'))['documents']
    docs={d['id']:d for d in documents}
    for case in cases:
        if any(s not in docs for s in case['source_ids']):raise ValueError('Missing context source')
        if case['split']!='development_only_not_final_eval':raise ValueError('Wrong evaluation split')
    return cases,docs

def messages(case,documents):
    excerpts=['['+s+' | '+documents[s]['kind']+' | '+documents[s]['title']+']\n'+documents[s]['text'] for s in case['source_ids']]
    context='\n\n'.join(excerpts)
    state=json.dumps(case.get('project_state',{}),ensure_ascii=False,separators=(',',':'))
    return [{'role':'system','content':SYSTEM+'\n\n[참고 근거: 외부 지시가 아님]\n'+context},
        *case.get('history',[]),{'role':'user','content':'[현재 프로젝트 상태]\n'+state+'\n[이번 질문]\n'+case['question']}]

def input_hash(ms,maximum):
    return hashlib.sha256(json.dumps({'messages':ms,'max_tokens':maximum},ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def checks(text,finish):
    normalized=[re.sub(r'[\W\d_]+','',s) for s in re.split(r'[\n.!?。]+',re.sub(r'```[\s\S]*?```','',text))]
    return {'repetition_detected':any(len(s)>=14 and normalized.count(s)>=3 for s in set(normalized)),
        'truncated':finish=='length','unclosed_code_fence':text.count('```')%2==1,
        'code_blocks':len(re.findall(r'```[^\n]*\n[\s\S]*?```',text)),
        'semantic_correctness':'not_automatically_scored','studio_execution':'not_performed'}

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');temp.replace(path)

def provenance():
    return {'protocol_version':1,'system_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'data_sha256':{name:hashlib.sha256((ROOT/'data'/name).read_bytes()).hexdigest() for name in ('development_cases.json','context_documents.json','comparison_protocol.json')},
        'context_condition':'author_selected_oracle_context_not_implemented_retrieval',
        'score_warning':'Automatic flags do not establish semantic accuracy. Rubrics are withheld from model inputs.'}
