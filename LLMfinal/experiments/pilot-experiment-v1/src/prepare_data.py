"""Validate JSONL, deduplicate conversation content, reserve 20 eval, split rest 9:1.

Accepts {messages: [{role, content}, ...]} or {instruction, input?, output}.
Requires at least 22 valid unique records to keep all three splits nonempty.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import unicodedata

from prompts import REQUIRED_SECTIONS, SYSTEM_PROMPT

ROOT = Path(__file__).resolve().parents[1]


def normalize_record(record):
    if not isinstance(record, dict):
        raise ValueError('record must be a JSON object')
    if 'messages' in record:
        messages = record['messages']
    else:
        instruction, answer = record.get('instruction'), record.get('output')
        extra = record.get('input', '')
        if not isinstance(instruction, str) or not isinstance(answer, str) or not isinstance(extra, str):
            raise ValueError('expected messages or string instruction/input/output')
        messages = [{'role': 'user', 'content': instruction + ('\n' + extra if extra else '')},
                    {'role': 'assistant', 'content': answer}]
    if not isinstance(messages, list) or not messages:
        raise ValueError('messages must be a nonempty list')
    clean = []
    for message in messages:
        if not isinstance(message, dict) or message.get('role') not in ('system', 'user', 'assistant'):
            raise ValueError('unsupported message role or shape')
        content = message.get('content')
        if not isinstance(content, str) or not content.strip():
            raise ValueError('message content must be a nonempty string')
        clean.append({'role': message['role'], 'content': content})
    dialogue = [m for m in clean if m['role'] != 'system']
    if any(m['role'] == 'system' for m in clean[1:]):
        raise ValueError('system message must be first')
    if len(dialogue) < 2 or len(dialogue) % 2 or any(
        m['role'] != ('user' if i % 2 == 0 else 'assistant') for i, m in enumerate(dialogue)
    ):
        raise ValueError('expected alternating user/assistant turns ending with assistant')
    for message in dialogue:
        if message['role'] != 'assistant':
            continue
        answer = message['content']
        # Require actual heading lines, once each, in order, with nonempty bodies.
        matches = []
        for section in REQUIRED_SECTIONS:
            found = list(re.finditer(r'^\s*(?:#{1,6}\s*)?' + re.escape(section) + r'[^\S\n]*$', answer, re.MULTILINE))
            if len(found) != 1:
                raise ValueError(f'expected exactly one heading: {section}')
            matches.append(found[0])
        if [m.start() for m in matches] != sorted(m.start() for m in matches):
            raise ValueError('sections are out of order')
        for i, match in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(answer)
            if not answer[match.end():end].strip():
                raise ValueError('empty section body')
    return {'messages': [{'role': 'system', 'content': SYSTEM_PROMPT}] + dialogue}


def fingerprint(record):
    content = [(m['role'], ' '.join(unicodedata.normalize('NFKC', m['content']).split()))
               for m in record['messages'] if m['role'] != 'system']
    return hashlib.sha256(json.dumps(content, ensure_ascii=False).encode('utf-8')).hexdigest()


def prepare(source, output_dir, seed=42):
    if not source.is_file():
        raise ValueError(f'Input not found: {source}. Create real training examples first.')
    output_dir.mkdir(parents=True, exist_ok=True)
    records, rejected, seen = [], [], set()
    duplicates = blank = total = 0
    with source.open(encoding='utf-8-sig') as handle:
        for line_number, line in enumerate(handle, 1):
            total += 1
            if not line.strip():
                blank += 1
                continue
            try:
                record = normalize_record(json.loads(line))
                key = fingerprint(record)
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                records.append(record)
            except (ValueError, TypeError) as exc:
                rejected.append({'line': line_number, 'reason': str(exc)})
    report = {'input': str(source.resolve()), 'seed': seed, 'lines': total,
              'blank_lines': blank, 'valid_unique': len(records), 'duplicates': duplicates,
              'invalid': len(rejected), 'rejected': rejected, 'status': 'insufficient_data'}
    if len(records) >= 22:
        targets = [output_dir / (name + '.jsonl') for name in ('train', 'val', 'eval')]
        if source.resolve() in [path.resolve() for path in targets]:
            raise ValueError('Input must not be a split output path')
        random.Random(seed).shuffle(records)
        evaluation, remaining = records[:20], records[20:]
        n_val = max(1, int(len(remaining) * 0.1 + 0.5))
        splits = {'eval': evaluation, 'val': remaining[:n_val], 'train': remaining[n_val:]}
        for name, rows in splits.items():
            path = output_dir / (name + '.jsonl')
            temporary = path.with_suffix('.jsonl.tmp')
            temporary.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
            temporary.replace(path)
        report.update(status='ok', counts={name: len(rows) for name, rows in splits.items()})
    (output_dir / 'prepare_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if report['status'] != 'ok':
        raise ValueError(f'Need at least 22 valid unique examples; found {len(records)}. Splits were not written. See prepare_report.json.')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'data/processed/all_data.jsonl')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'data/processed')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.input, args.output_dir, args.seed), ensure_ascii=True))
    except (ValueError, OSError) as exc:
        parser.exit(2, str(exc) + '\n')


if __name__ == '__main__':
    main()
