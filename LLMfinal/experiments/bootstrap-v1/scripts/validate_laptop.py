"""Repeatable CPU/local checks. --full uses cached official Qwen tokenizers and Luau compiler."""
from datetime import datetime, timezone
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args()
    commands = [
        [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
        [sys.executable, '-m', 'compileall', '-q', 'src', 'scripts', 'tests'],
        [sys.executable, 'src/train.py', '--check-data'],
        [sys.executable, 'src/local_chat.py', '--dry-run'],
    ]
    if args.full:
        compiler = ROOT / '.tools/luau' / ('luau-compile.exe' if platform.system() == 'Windows' else 'luau-compile')
        for size in ('3b', '7b'):
            command = [sys.executable, 'src/check_dataset.py', '--tokenizer-dir', f'.tools/qwen-{size}-tokenizer',
                       '--transformers-tokenizer', '--max-seq-length', '2048', '--report', f'outputs/dataset_audit_{size}.json']
            if size == '3b': command += ['--luau-compile', str(compiler)]
            commands.append(command)
    results = []
    for command in commands:
        print('Checking:', ' '.join(command[1:]), flush=True)
        result = subprocess.run(command, cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING='utf-8'),
                                capture_output=True, text=True, encoding='utf-8', errors='replace')
        results.append({'argv': command, 'returncode': result.returncode,
                        'output': (result.stdout + result.stderr)[-10000:]})
        if result.returncode:
            print(results[-1]['output'])
    report = {'status': 'passed' if all(r['returncode'] == 0 for r in results) else 'failed',
              'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'full': args.full,
              'roblox_engine_execution': False, 'gpu_training': False, 'gguf_inference': False,
              'checks': results}
    (ROOT / 'outputs/laptop_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Overall:', report['status'], flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
