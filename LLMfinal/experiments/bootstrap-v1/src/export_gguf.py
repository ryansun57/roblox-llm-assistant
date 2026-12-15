"""Merge a trained Unsloth adapter and export a standalone Q4_K_M GGUF on Ubuntu."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import uuid

from train import ROOT, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adapter', type=Path, default=ROOT / 'outputs/lora_adapter')
    parser.add_argument('--output', type=Path, default=ROOT / 'outputs/roblox-pd-llm.gguf')
    parser.add_argument('--maximum-memory-usage', type=float, default=0.5)
    args = parser.parse_args()
    if not 0 < args.maximum_memory_usage <= 0.9:
        parser.error('--maximum-memory-usage must be in (0, 0.9]')
    if args.output.exists():
        raise ValueError(f'Output already exists: {args.output}; choose another --output')
    manifest = json.loads((args.adapter / 'training_manifest.json').read_text(encoding='utf-8'))
    if manifest.get('status') != 'complete':
        raise ValueError('A completed training manifest is required')
    from unsloth import FastLanguageModel
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('Run export on the Ubuntu CUDA server; use the resulting GGUF locally')
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=str(args.adapter.resolve()), max_seq_length=manifest['max_seq_length'],
        dtype=None, load_in_4bit=True, device_map={'': torch.cuda.current_device()})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    build_dir = args.output.parent / ('gguf_build_' + uuid.uuid4().hex[:10])
    # Official Unsloth export merges LoRA into 16-bit weights internally, then runs
    # llama.cpp conversion/quantization. Do not merge directly into 4-bit weights.
    model.save_pretrained_gguf(str(build_dir.resolve()), tokenizer,
                              quantization_method='q4_k_m',
                              maximum_memory_usage=args.maximum_memory_usage)
    candidates = [p for p in build_dir.rglob('*.gguf') if 'q4_k_m' in p.name.lower()]
    if len(candidates) != 1:
        raise RuntimeError(f'Expected one Q4_K_M GGUF, found {candidates}. Build files preserved in {build_dir}')
    generated = candidates[0]
    with generated.open('rb') as handle:
        if handle.read(4) != b'GGUF':
            raise RuntimeError(f'Invalid GGUF header: {generated}')
    generated.replace(args.output)
    # GGUF chat templates do not automatically enforce a custom system message.
    args.output.with_suffix('.system.txt').write_text(manifest['system_prompt'], encoding='utf-8')
    write_json(args.output.with_suffix('.export.json'), {
        'base_model': manifest['base_model'], 'adapter': str(args.adapter.resolve()),
        'quantization': 'q4_k_m', 'output': str(args.output.resolve()),
        'bytes': args.output.stat().st_size, 'build_directory': str(build_dir.resolve()),
        'note': 'Pass the companion .system.txt as the system prompt in your GGUF runtime.'})
    print(f'Saved {args.output.resolve()} ({args.output.stat().st_size/1024**3:.2f} GiB)')


if __name__ == '__main__':
    main()
