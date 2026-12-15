"""Freeze a source-addition diagnostic. No answer targets are given to the model."""
import copy,json
from pathlib import Path
from comparison_common import write_json
ROOT=Path(__file__).resolve().parent
SELECTED={
 'val_facts_noexecution_t1':['K_EXECUTION_CAPABILITIES'],
 'val_code_missingobjects_t1':['K_WAIT'],
 'val_workflow_return_t1':['K_APP_PERSISTENCE'],
 'reg_ground_01':['S01'],
 'reg_build_03':['K_DATASTORE'],
}

def add_evidence(messages,documents):
    result=copy.deepcopy(messages)
    head='[현재 조건·참고 자료]\n';tail='\n[이번 질문]\n'
    content=result[-1]['content'];material,question=content[len(head):].split(tail,1)
    if not content.startswith(head):raise ValueError('Unexpected compact input')
    data=json.loads(material)
    data['추가_출처_자료']=documents
    result[-1]['content']=head+json.dumps(data,ensure_ascii=False,separators=(',',':'))+tail+question
    return result

def main():
    dest=ROOT/'grounding-v1/inputs.json'
    if dest.exists():raise RuntimeError('Frozen inputs preserved')
    old=json.loads((ROOT/'prompt-v2/inputs.json').read_text(encoding='utf-8'))
    docs=json.loads((ROOT/'prompt-v2/knowledge_next.json').read_text(encoding='utf-8'))['documents']
    docs+=json.loads((ROOT/'data/context_documents.json').read_text(encoding='utf-8'))['documents']
    byid={d['id']:d for d in docs};rows=[]
    for case in old['cases']:
        if case['id'] not in SELECTED:continue
        ms=case['variants']['compact'];selected=[byid[k] for k in SELECTED[case['id']]]
        rows.append({'id':case['id'],'question':case['question'],'max_tokens':384,
                     'source_ids':SELECTED[case['id']],
                     'variants':{'compact_control':ms,'grounded':add_evidence(ms,selected)}})
    if len(rows)!=5:raise ValueError('Expected five known failures')
    write_json(dest,{'status':'frozen_before_generation','cases':rows,
        'input_conditions':{'compact_control':'Frozen compact prompt from previous diagnostic',
            'grounded':'Same system, history, state, question and budget; append relevant official/verified application facts only'},
        'selection':'Post-hoc manual source selection for five known failures; not a retrieval benchmark or held-out final evaluation',
        'no_training':True,'no_site_change':True,'expected_generations':20})
    print('Frozen five cases, two evidence conditions, two adapter states: 20 generations.')

if __name__=='__main__':main()
