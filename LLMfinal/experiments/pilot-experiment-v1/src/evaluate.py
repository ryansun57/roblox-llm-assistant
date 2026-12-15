"""Compare the same pretrained model with LoRA disabled/enabled on 20 held-out questions."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import re

from prompts import REQUIRED_SECTIONS
from experiment_support import evaluation_messages
from train import ROOT, load_splits, prompt_key, fingerprint, write_json


def metrics(answer):
    # Ignore code fences when checking whether headings are actual prose headings.
    prose = re.sub(r'```[^\n]*\n.*?```', lambda m: re.sub(r'[^\n]', ' ', m.group()), answer, flags=re.DOTALL)
    found = [list(re.finditer(r'^[ \t]*(?:#{1,6}[ \t]*)?' + re.escape(s) + r'[ \t]*$', prose, re.MULTILINE))
             for s in REQUIRED_SECTIONS]
    valid = all(len(matches) == 1 for matches in found)
    if valid:
        headings = [matches[0] for matches in found]
        valid = [m.start() for m in headings] == sorted(m.start() for m in headings)
        valid = valid and all(answer[m.end():headings[i+1].start() if i < 3 else len(answer)].strip()
                              for i, m in enumerate(headings))
    blocks = re.findall(r'```(?:luau|lua)[ \t]*\r?\n(.*?)```', answer, flags=re.I | re.DOTALL)
    return {'sections_ok': bool(valid), 'luau_block': any(b.strip() for b in blocks)}


def generate(model, tokenizer, messages, max_new_tokens, context_length, torch):
    inputs = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                           return_tensors='pt', return_dict=True).to(model.device)
    if inputs['input_ids'].shape[-1] + max_new_tokens > context_length:
        raise ValueError('Prompt plus generation exceeds context length; reduce --max-new-tokens or use a larger training context')
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False,
                                use_cache=True, pad_token_id=tokenizer.pad_token_id,
                                eos_token_id=tokenizer.eos_token_id)
    tokens = output[0, inputs['input_ids'].shape[-1]:]
    return tokenizer.decode(tokens, skip_special_tokens=True), len(tokens) >= max_new_tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data')
    parser.add_argument('--adapter', type=Path, default=ROOT / 'outputs/lora_adapter')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--max-new-tokens', type=int, default=1536)
    parser.add_argument('--max-seq-length', type=int, default=4096, help='Evaluation context, including prompt and generated answer')
    args = parser.parse_args()
    if not 0 < args.max_new_tokens < args.max_seq_length:
        parser.error('Require 0 < --max-new-tokens < --max-seq-length')
    splits = load_splits(args.data_dir)
    manifest = json.loads((args.adapter / 'training_manifest.json').read_text(encoding='utf-8'))
    if manifest.get('status') != 'complete':
        raise ValueError('Training has not completed')
    # Do not allow editing the split files after training to relabel trained data as held-out.
    for name, rows in splits.items():
        if sorted(fingerprint(r) for r in rows) != manifest['split_content_hashes'][name]:
            raise ValueError(f'{name}.jsonl differs from the training manifest')
    from unsloth import FastLanguageModel
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA GPU required for this evaluation script')
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=str(args.adapter.resolve()), max_seq_length=args.max_seq_length,
        dtype=None, load_in_4bit=True, device_map={'': torch.cuda.current_device()})
    if not hasattr(model, 'disable_adapter'):
        raise ValueError('Expected a PEFT adapter model')
    FastLanguageModel.for_inference(model)
    model.eval()
    rows = []
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for index, record in enumerate(splits['eval'], 1):
        # Strip only the final reference answer. Keep earlier dialogue context, if present.
        messages = evaluation_messages(record)
        messages[0]['content'] = manifest['system_prompt']
        result = {'index': index, 'prompt_hash': prompt_key(record), 'messages': messages}
        for mode in ('base', 'finetuned'):
            # No second model in VRAM: disabling LoRA restores the exact pretrained weights.
            with model.disable_adapter() if mode == 'base' else nullcontext():
                answer, capped = generate(model, tokenizer, messages, args.max_new_tokens,
                                          args.max_seq_length, torch)
            result[mode] = {'answer': answer, **metrics(answer), 'hit_token_limit': capped}
        rows.append(result)
        write_json(args.output_dir / 'eval_generations.json', rows)
        print(f'Evaluated {index}/20', flush=True)
    summary = {mode: {key: sum(r[mode][key] for r in rows) / len(rows) * 100
                      for key in ('sections_ok', 'luau_block', 'hit_token_limit')}
               for mode in ('base', 'finetuned')}
    lines = ['# Roblox PD LLM 평가', '', f"기반 모델: `{manifest['base_model']}`", '',
             '동일한 20개 질문·한국어 시스템 프롬프트·greedy 생성 설정에서 LoRA 비활성/활성을 비교했습니다.',
             'Base는 파인튜닝 전 Instruct 체크포인트입니다. 정답 답변은 생성 입력에 포함하지 않았습니다.', '',
             '| 지표 | Base | Fine-tuned |', '|---|---:|---:|']
    for label, key in (('4개 섹션 형식 준수율', 'sections_ok'), ('Luau/Lua 코드 블록 포함률', 'luau_block'), ('토큰 한도 도달률', 'hit_token_limit')):
        lines.append(f"| {label} | {summary['base'][key]:.1f}% | {summary['finetuned'][key]:.1f}% |")
    lines += ['', '형식 지표는 섹션 제목의 순서·중복·내용 유무와 언어 태그가 lua/luau인 코드 블록을 검사합니다.',
              'Lua 태그는 Roblox 코드의 관용 표기로 인정합니다. 문법·서버 보안·게임성·한국어 품질을 자동 판정하지 않습니다.',
              '토큰 한도 도달 답변도 분모 20에 포함하며, 잘린 답변일 수 있습니다.', '',
              '이 평가는 새로 고정한 개발용 질문이며 독립 전문가 벤치마크가 아닙니다.', '', '## 대표 비교 5쌍', '', '평가 파일 순서의 1, 5, 9, 13, 17번째 사례를 고정 선택했습니다.', '']
    if manifest.get('dataset_card'):
        lines += ['데이터셋 참고: ' + manifest['dataset_card'].get('benchmark_note', ''), '']
    for i in (0, 4, 8, 12, 16):
        row = rows[i]
        lines += [f'### 사례 {i+1}', '', '질문:', '', row['messages'][-1]['content'], '']
        for mode, label in (('base', 'Base'), ('finetuned', 'Fine-tuned')):
            lines += [f'#### {label}', '', row[mode]['answer'], '']
    (args.output_dir / 'eval_report.md').write_text('\n'.join(lines), encoding='utf-8')
    write_json(args.output_dir / 'eval_metrics.json', {'count': len(rows), 'max_new_tokens': args.max_new_tokens,
                                                     'max_seq_length': args.max_seq_length, 'summary': summary})
    print(f'Saved {args.output_dir / "eval_report.md"}')


if __name__ == '__main__':
    main()
