"""Single-GPU Unsloth QLoRA training. Run from any directory; --help needs no ML packages."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path

from prepare_data import normalize_record, fingerprint
from experiment_support import read_eval_questions, verify_split_manifest
from prompts import SYSTEM_PROMPT

ROOT = Path(__file__).resolve().parents[1]
MODEL_7B = 'unsloth/Qwen2.5-Coder-7B-Instruct-bnb-4bit'
MODEL_3B = 'unsloth/Qwen2.5-Coder-3B-Instruct-bnb-4bit'


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def prompt_key(record):
    # Compare every user turn, ignoring system text and reference answers.
    import unicodedata
    users = [' '.join(unicodedata.normalize('NFKC', m['content']).split())
             for m in record['messages'] if m['role'] == 'user']
    return hashlib.sha256(json.dumps(users, ensure_ascii=False).encode()).hexdigest()


def read_records(path):
    rows = []
    with path.open(encoding='utf-8-sig') as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                rows.append(normalize_record(json.loads(line)))
            except (ValueError, TypeError) as exc:
                raise ValueError(f'{path}:{line_no}: {exc}') from exc
    if not rows:
        raise ValueError(f'Empty dataset: {path}')
    return rows


def load_splits(data_dir):
    splits = {name: (read_eval_questions(data_dir / f'{name}.jsonl') if name == 'eval' else read_records(data_dir / f'{name}.jsonl')) for name in ('train', 'val', 'eval')}
    if len(splits['eval']) != 20:
        raise ValueError('eval.jsonl must contain exactly 20 records')
    keys = {name: {prompt_key(r) for r in rows} for name, rows in splits.items()}
    if len(keys['eval']) != 20:
        raise ValueError('Evaluation questions must be unique')
    for a, b in (('train', 'val'), ('train', 'eval'), ('val', 'eval')):
        if keys[a] & keys[b]:
            raise ValueError(f'Question leakage between {a} and {b}; regroup/rebuild the splits')
    verify_split_manifest(data_dir, splits)
    return splits


def choose_model(total_bytes):
    # Nominal 8/16 GiB cards may reserve a small amount of memory for firmware.
    nominal_gib = round(total_bytes / 1024 ** 3)
    if nominal_gib >= 16:
        return MODEL_7B
    if nominal_gib >= 8:
        return MODEL_3B  # 13–15 GiB also use the smaller model.
    raise ValueError('At least an approximately 8 GiB CUDA GPU is required')


def encode_record(record, tokenizer, max_length):
    messages = record['messages']
    ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=False, return_dict=False)
    if len(ids) > max_length:
        raise ValueError(f'Example has {len(ids)} tokens, exceeds --max-seq-length {max_length}. '
                         'Shorten the example or increase the limit; no silent truncation is performed.')
    labels = [-100] * len(ids)
    for index, message in enumerate(messages):
        if message['role'] != 'assistant':
            continue
        prefix = tokenizer.apply_chat_template(messages[:index], tokenize=True, add_generation_prompt=True, return_dict=False)
        through = tokenizer.apply_chat_template(messages[:index + 1], tokenize=True, add_generation_prompt=False, return_dict=False)
        if ids[:len(prefix)] != prefix or ids[:len(through)] != through:
            raise ValueError('Chat template is not prefix-stable; cannot safely mask assistant tokens')
        labels[len(prefix):len(through)] = ids[len(prefix):len(through)]
    if not any(label != -100 for label in labels):
        raise ValueError('No assistant tokens available for training')
    return {'input_ids': ids, 'attention_mask': [1] * len(ids), 'labels': labels}


def plot_loss(history, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axis = plt.subplots(figsize=(8, 4.5))
    for key, label in (('loss', 'Train'), ('eval_loss', 'Validation')):
        points = [(entry['step'], entry[key]) for entry in history if key in entry]
        if points:
            axis.plot(*zip(*points), marker='o', markersize=3, label=label)
    axis.set(xlabel='Optimizer step', ylabel='Assistant-token cross entropy', title='QLoRA loss')
    axis.grid(alpha=0.25)
    axis.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--max-seq-length', type=int, default=2048)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--check-data', action='store_true', help='Validate all splits without loading a GPU/model')
    parser.add_argument('--resume-from-checkpoint', type=Path, help='Resume an interrupted run with unchanged data/config')
    args = parser.parse_args()
    if args.max_seq_length < 128:
        parser.error('--max-seq-length must be at least 128')
    splits = load_splits(args.data_dir)
    print('Validated splits:', {k: len(v) for k, v in splits.items()}, flush=True)
    if args.check_data:
        return
    previous = None
    if args.resume_from_checkpoint:
        if not (args.resume_from_checkpoint / 'trainer_state.json').is_file():
            raise ValueError('Checkpoint must contain trainer_state.json')
        previous = json.loads((args.output_dir / 'training_manifest.json').read_text(encoding='utf-8'))
        for name, rows in splits.items():
            if sorted(fingerprint(r) for r in rows) != previous['split_content_hashes'][name]:
                raise ValueError('Checkpoint resume requires exactly the same data. Use a fresh output directory for revised data.')
        if (args.seed != previous['seed'] or args.max_seq_length != previous['max_seq_length']
                or SYSTEM_PROMPT != previous['system_prompt']):
            raise ValueError('Checkpoint resume requires the same seed, context and system prompt')
    if int(os.environ.get('WORLD_SIZE', '1')) != 1:
        raise ValueError('Use python, not torchrun; select one GPU with CUDA_VISIBLE_DEVICES')
    # Unsloth must patch the framework BEFORE transformers/peft imports.
    from unsloth import FastLanguageModel, is_bfloat16_supported
    import torch
    from datasets import Dataset
    from transformers import Trainer, TrainingArguments, DataCollatorForSeq2Seq, set_seed
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA GPU unavailable. Run on the Ubuntu NVIDIA GPU server.')
    device = torch.cuda.current_device()
    free_bytes, total_bytes = torch.cuda.mem_get_info(device)
    base_model = choose_model(total_bytes)
    if previous and base_model != previous['base_model']:
        raise ValueError('Resume requires the original model size/GPU tier')
    print(f'GPU: {torch.cuda.get_device_name(device)}; total/free GiB: '
          f'{total_bytes/1024**3:.2f}/{free_bytes/1024**3:.2f}; model: {base_model}', flush=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    adapter_dir = args.output_dir / 'lora_adapter'
    if adapter_dir.exists() and any(adapter_dir.iterdir()):
        raise ValueError(f'Adapter directory already contains files: {adapter_dir}. Choose a new --output-dir.')
    checkpoints = args.output_dir / 'checkpoints'
    if not args.resume_from_checkpoint and checkpoints.exists() and any(checkpoints.iterdir()):
        raise ValueError('Existing checkpoints found. Use --resume-from-checkpoint or a fresh --output-dir.')
    set_seed(args.seed)
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=base_model, max_seq_length=args.max_seq_length,
        dtype=None, load_in_4bit=True, device_map={'': device})
    model = FastLanguageModel.get_peft_model(
        model, r=16, target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj'],
        lora_alpha=16, lora_dropout=0, bias='none',
        use_gradient_checkpointing='unsloth', random_state=args.seed)
    datasets = {name: Dataset.from_list([encode_record(r, tokenizer, args.max_seq_length) for r in splits[name]])
                for name in ('train', 'val')}
    bf16 = is_bfloat16_supported()
    config = TrainingArguments(
        output_dir=str(args.output_dir / 'checkpoints'), num_train_epochs=3,
        per_device_train_batch_size=1, per_device_eval_batch_size=1,
        gradient_accumulation_steps=8, learning_rate=2e-4, warmup_steps=1,
        lr_scheduler_type='linear', weight_decay=0.01, optim='adamw_8bit',
        bf16=bf16, fp16=not bf16, gradient_checkpointing=True,
        logging_steps=1, eval_strategy='epoch', save_strategy='epoch',
        save_total_limit=2, prediction_loss_only=True, label_names=['labels'],
        load_best_model_at_end=True, metric_for_best_model='eval_loss', greater_is_better=False,
        seed=args.seed, data_seed=args.seed, report_to='none')
    trainer = Trainer(model=model, processing_class=tokenizer, args=config,
                      train_dataset=datasets['train'], eval_dataset=datasets['val'],
                      data_collator=DataCollatorForSeq2Seq(tokenizer, pad_to_multiple_of=8, label_pad_token_id=-100))
    manifest = {'base_model': base_model, 'epochs': 3, 'seed': args.seed,
                'max_seq_length': args.max_seq_length, 'system_prompt': SYSTEM_PROMPT,
                'gpu': torch.cuda.get_device_name(device), 'total_vram_bytes': total_bytes,
                'split_prompt_hashes': {k: sorted(prompt_key(r) for r in v) for k, v in splits.items()},
                'split_content_hashes': {k: sorted(fingerprint(r) for r in v) for k, v in splits.items()},
                'versions': {pkg: importlib.metadata.version(pkg) for pkg in
                             ('unsloth', 'torch', 'transformers', 'peft', 'datasets')},
                'status': 'training'}
    card = args.data_dir / 'dataset_card.json'
    if card.is_file():
        manifest['dataset_card'] = json.loads(card.read_text(encoding='utf-8'))
    write_json(args.output_dir / 'training_manifest.json', manifest)
    trainer.train(resume_from_checkpoint=str(args.resume_from_checkpoint.resolve()) if args.resume_from_checkpoint else None)
    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    write_json(args.output_dir / 'loss_history.json', trainer.state.log_history)
    plot_loss(trainer.state.log_history, args.output_dir / 'loss_curve.png')
    manifest['status'] = 'complete'
    manifest['adapter_selection'] = 'lowest validation loss among epoch checkpoints'
    write_json(adapter_dir / 'training_manifest.json', manifest)
    write_json(args.output_dir / 'training_manifest.json', manifest)
    print(f'Saved adapter: {adapter_dir}; loss plot: {args.output_dir / "loss_curve.png"}')


if __name__ == '__main__':
    main()
