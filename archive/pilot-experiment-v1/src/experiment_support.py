"""Question-only development evaluation and strict version/group checks, no GPU imports."""
import hashlib
import json
from pathlib import Path

def read_eval_questions(path):
    from prompts import SYSTEM_PROMPT
    rows=[]
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if not line.strip(): continue
        raw=json.loads(line)
        messages=raw.get('messages')
        if not isinstance(messages,list) or len(messages)!=1 or messages[0].get('role')!='user':
            raise ValueError('Evaluation input must contain exactly one user question; no answer/rubric in messages')
        if not isinstance(messages[0].get('content'),str) or not messages[0]['content'].strip():
            raise ValueError('Empty evaluation question')
        rows.append({'messages':[{'role':'system','content':SYSTEM_PROMPT},dict(messages[0])]})
    return rows

def evaluation_messages(record):
    messages=[dict(m) for m in record['messages']]
    if messages and messages[-1]['role']=='assistant': messages.pop()
    if not messages or messages[-1]['role']!='user':
        raise ValueError('Evaluation must end with a user question')
    return messages

def verify_split_manifest(data_dir,splits):
    from prepare_data import fingerprint
    from collections import Counter
    root=Path(data_dir)
    manifest=json.loads((root/'split_manifest.json').read_text(encoding='utf-8'))
    groups={}
    for name,rows in splits.items():
        raw=(root/(name+'.jsonl')).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=manifest['file_sha256'][name]:
            raise ValueError('Split bytes changed after freeze: '+name)
        entries=[r for r in manifest['records'] if r['split']==name]
        if Counter(fingerprint(r) for r in rows)!=Counter(r['content_hash'] for r in entries):
            raise ValueError('Normalized split differs from manifest: '+name)
        for record in entries:
            group=record['source_group_id']
            if group in groups and groups[group]!=name: raise ValueError('Source group crosses split: '+group)
            groups[group]=name
    if len(splits['eval'])!=20: raise ValueError('Expected 20 fixed development questions')
    return manifest
