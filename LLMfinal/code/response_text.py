"""Extract user-visible answer text and reject echoed internal prompt material."""
import json,re
INTERNAL=('observed_facts','design_hypotheses_not_measured','reference_type','minimal_reference','[참고 자료 JSON]','[이전 대화 맥락:')
def answer_text(text,question=''):
    text=text.strip()
    for _ in range(3):
        candidate=re.sub(r'^```(?:json)?\s*\n([\s\S]*?)\n```$',r'\1',text).strip()
        try:value=json.loads(candidate)
        except (ValueError,TypeError):break
        if isinstance(value,str):text=value;continue
        if isinstance(value,dict):
            value=next((value[k] for k in ('answer','response','content','text') if isinstance(value.get(k),str)),value)
            if isinstance(value,dict) and isinstance(value.get('message'),dict):value=value['message'].get('content')
            if isinstance(value,dict) and isinstance(value.get('choices'),list):value=value['choices'][0].get('message',{}).get('content') if value['choices'] else None
            if isinstance(value,str):text=value.strip();continue
        raise ValueError('JSON 메타데이터 대신 실제 답변이 필요합니다.')
    if any(marker in text for marker in INTERNAL):
        # A complete echoed input is not an answer; do not silently show or flatten its facts.
        raise ValueError('모델이 답변 대신 내부 참고 자료를 반복했습니다. 다시 질문해 주세요.')
    if not text:raise ValueError('실제 답변 내용이 비어 있습니다.')
    return text
