"""Launch a local GGUF with llama.cpp. No school-server connection is used."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def command(args):
    return [str(args.llama_cli), '--model', str(args.model.resolve()), '--ctx-size', str(args.ctx_size),
            '--n-gpu-layers', str(args.gpu_layers), '--system-prompt-file', str(args.system_prompt.resolve()),
            '--conversation'] + (['--prompt', args.prompt] if args.prompt else [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--llama-cli', default=shutil.which('llama-cli') or 'llama-cli')
    parser.add_argument('--model', type=Path, default=ROOT / 'outputs/roblox-pd-llm.gguf')
    parser.add_argument('--system-prompt', type=Path, default=ROOT / 'config/local_system_prompt.txt')
    parser.add_argument('--ctx-size', type=int, default=4096)
    parser.add_argument('--gpu-layers', type=int, default=0, help='0 uses CPU; increase only if local GPU memory allows')
    parser.add_argument('--prompt')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.ctx_size < 512 or args.gpu_layers < 0:
        parser.error('Invalid context size or GPU layer count')
    argv = command(args)
    if args.dry_run:
        print(subprocess.list2cmdline(argv))
        return
    if not args.model.is_file():
        parser.error(f'GGUF not found: {args.model}. Copy the exported model from school first.')
    if not args.system_prompt.is_file():
        parser.error('System prompt file not found')
    with args.model.open('rb') as handle:
        if handle.read(4) != b'GGUF':
            parser.error('Invalid GGUF file')
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    try:
        result = subprocess.run(argv, env=env)
    except FileNotFoundError:
        parser.error('llama-cli executable not found. Install llama.cpp and pass --llama-cli with its path.')
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
