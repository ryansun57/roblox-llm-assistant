"""Offline structural audit, real tokenizer length check, and optional Luau syntax compilation."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from train import ROOT, load_splits, encode_record, write_json
from evaluate import metrics


class LocalQwenTokenizer:
    def __init__(self, directory):
        # Optional project-private check dependencies; never used for GPU training.
        local_packages = ROOT / '.tools/python'
        if local_packages.is_dir():
            sys.path.insert(0, str(local_packages))
        from jinja2 import Environment
        from tokenizers import Tokenizer
        self.tokenizer = Tokenizer.from_file(str(directory / 'tokenizer.json'))
        config = json.loads((directory / 'tokenizer_config.json').read_text(encoding='utf-8'))
        env = Environment(trim_blocks=True, lstrip_blocks=True)
        def raise_exception(message):
            raise ValueError(message)
        env.globals['raise_exception'] = raise_exception
        self.template = env.from_string(config['chat_template'])
        self.config = config

    def apply_chat_template(self, messages, tokenize=True, add_generation_prompt=False, return_dict=False):
        rendered = self.template.render(messages=messages, add_generation_prompt=add_generation_prompt,
                                        bos_token=self.config.get('bos_token'), eos_token=self.config.get('eos_token'))
        return self.tokenizer.encode(rendered, add_special_tokens=False).ids if tokenize else rendered


def audit(data_dir, tokenizer_dir=None, compiler=None, max_length=4096, use_transformers=False):
    splits = load_splits(data_dir)
    report = {'counts': {k: len(v) for k, v in splits.items()}, 'errors': [],
              'tokenizer_checked': bool(tokenizer_dir), 'syntax_compiler_checked': bool(compiler),
              'roblox_engine_execution_checked': False, 'code_blocks': 0}
    if use_transformers:
        if not tokenizer_dir:
            raise ValueError('--transformers-tokenizer requires --tokenizer-dir')
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_dir.resolve()), local_files_only=True)
        report['tokenizer_engine'] = 'transformers.AutoTokenizer'
    else:
        tokenizer = LocalQwenTokenizer(tokenizer_dir) if tokenizer_dir else None
        report['tokenizer_engine'] = 'tokenizers + upstream Jinja template' if tokenizer_dir else None
    if tokenizer_dir:
        report['tokenizer_files'] = {name: hashlib.sha256((tokenizer_dir / name).read_bytes()).hexdigest()
                                     for name in ('tokenizer.json', 'tokenizer_config.json')}
    lengths = []
    checked = set()
    for name, rows in splits.items():
        for index, row in enumerate(rows, 1):
            answer = row['messages'][-1]['content']
            if metrics(answer) != {'sections_ok': True, 'luau_block': True}:
                report['errors'].append(f'{name}:{index}: response format')
            if tokenizer:
                try:
                    encoded = encode_record(row, tokenizer, max_length)
                    lengths.append(len(encoded['input_ids']))
                except ValueError as exc:
                    report['errors'].append(f'{name}:{index}: {exc}')
            for block in re.findall(r'```luau\s*\n(.*?)```', answer, re.DOTALL):
                report['code_blocks'] += 1
                checked.add(block)
    if compiler:
        # The four canonical source pairs are compared with every emitted code block.
        canonical = set()
        for path in sorted((ROOT / 'examples/luau').rglob('*.luau')):
            canonical.add(path.read_text(encoding='utf-8').strip())
            result = subprocess.run([str(compiler.resolve()), '--text', str(path.resolve())],
                                    capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode:
                report['errors'].append(f'{path}: {result.stderr}')
        if {b.strip() for b in checked} != canonical:
            report['errors'].append('Dataset code blocks differ from compiled canonical examples')
    report['unique_code_blocks'] = len(checked)
    if lengths:
        report['tokens'] = {'max': max(lengths), 'min': min(lengths),
                            'mean': round(sum(lengths)/len(lengths), 1), 'limit': max_length}
    report['status'] = 'passed' if not report['errors'] else 'failed'
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data/processed')
    parser.add_argument('--tokenizer-dir', type=Path)
    parser.add_argument('--transformers-tokenizer', action='store_true', help='Use locally installed Transformers; no model weights loaded')
    parser.add_argument('--luau-compile', type=Path)
    parser.add_argument('--max-seq-length', type=int, default=4096)
    parser.add_argument('--report', type=Path, default=ROOT / 'outputs/dataset_audit.json')
    args = parser.parse_args()
    result = audit(args.data_dir, args.tokenizer_dir, args.luau_compile, args.max_seq_length, args.transformers_tokenizer)
    write_json(args.report, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result['status'] == 'passed' else 2)
