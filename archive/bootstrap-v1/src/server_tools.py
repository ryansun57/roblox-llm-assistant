"""Campus-only Ubuntu preflight and logged tmux launch; no remote connection is opened."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess

from train import ROOT, load_splits, write_json


def now():
    return datetime.now(timezone.utc).isoformat()


def preflight(storage):
    print('Host:', socket.gethostname(), 'OS:', platform.platform(), 'Project:', ROOT)
    if platform.system() != 'Linux':
        raise ValueError('Run this on the school Ubuntu server, while on campus')
    storage = storage.resolve()
    usage = shutil.disk_usage(storage)
    print('Selected storage:', storage, 'free GiB:', round(usage.free / 1024**3, 2))
    subprocess.run(['df', '-h'], check=True)
    subprocess.run(['nvidia-smi'], check=True)
    subprocess.run(['nvidia-smi', '--query-gpu=index,name,memory.total,memory.free', '--format=csv'], check=True)
    if not os.access(storage, os.W_OK):
        raise ValueError('Selected storage is not writable')
    if usage.free < 30 * 1024**3:
        raise ValueError('Selected filesystem has less than 30 GiB free; choose another --storage path')
    print('Check user quota and scratch retention separately; df does not show your quota.')
    print('Use only your allocated GPU. If the school uses Slurm/PBS, launch within its allocation.')
    print('Dataset:', {k: len(v) for k, v in load_splits(ROOT / 'data/processed').items()})


def run_logged(args):
    args.output_dir.mkdir(parents=True, exist_ok=True)
    status_path = args.output_dir / 'job_status.json'
    log_path = args.output_dir / 'training.log'
    train_args = ['--output-dir', str(args.output_dir), '--max-seq-length', str(args.max_seq_length)]
    if args.resume_checkpoint:
        train_args += ['--resume-from-checkpoint', str(args.resume_checkpoint)]
    commands = [('train', [sys_python(), str(ROOT / 'src/train.py'), *train_args])]
    if args.pipeline:
        commands += [('evaluate', [sys_python(), str(ROOT / 'src/evaluate.py'), '--adapter', str(args.output_dir / 'lora_adapter'),
                                  '--output-dir', str(args.output_dir), '--max-seq-length', str(max(4096, args.max_seq_length))]),
                     ('export', [sys_python(), str(ROOT / 'src/export_gguf.py'), '--adapter', str(args.output_dir / 'lora_adapter'),
                                 '--output', str(args.output_dir / 'roblox-pd-llm.gguf')])]
    state = {'host': socket.gethostname(), 'started_at': now(), 'status': 'running',
             'log': str(log_path), 'output_dir': str(args.output_dir), 'stages': [],
             'cuda_visible_devices': os.environ.get('CUDA_VISIBLE_DEVICES', 'not set')}
    with log_path.open('a', encoding='utf-8') as log:
        try:
            for stage, argv in commands:
                state['stage'] = stage
                write_json(status_path, state)
                log.write(f'\n[{now()}] Starting {stage}\n')
                log.flush()
                process = subprocess.Popen(argv, cwd=ROOT, env=dict(os.environ, PYTHONUNBUFFERED='1'),
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                           text=True, encoding='utf-8', errors='replace')
                for line in process.stdout:
                    log.write(line)
                    log.flush()
                    print(line, end='', flush=True)
                code = process.wait()
                state['stages'].append({'name': stage, 'returncode': code})
                if code:
                    raise RuntimeError(f'{stage} failed with exit code {code}')
            state['status'] = 'complete'
        except Exception as exc:
            state['status'] = 'failed'
            state['error'] = str(exc)
            log.write(f'FAILED: {exc}\n')
        finally:
            state['ended_at'] = now()
            write_json(status_path, state)
    return 0 if state['status'] == 'complete' else 1


def sys_python():
    import sys
    return sys.executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['preflight', 'start', 'status', '_run'])
    parser.add_argument('--storage', type=Path, default=ROOT)
    parser.add_argument('--session', default='roblox-pd')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--max-seq-length', type=int, default=2048)
    parser.add_argument('--resume-checkpoint', type=Path)
    parser.add_argument('--pipeline', action='store_true', help='After training, also evaluate and export GGUF')
    args = parser.parse_args()
    args.output_dir = args.output_dir.resolve()
    if args.action == 'preflight':
        preflight(args.storage)
    elif args.action == 'status':
        print((args.output_dir / 'job_status.json').read_text(encoding='utf-8'))
    elif args.action == '_run':
        raise SystemExit(run_logged(args))
    elif args.action == 'start':
        if platform.system() != 'Linux':
            parser.error('Start tmux only on the school Ubuntu server')
        if not args.session or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in args.session):
            parser.error('Use letters/digits/hyphen/underscore in the session name')
        python = ROOT / '.venv-gpu/bin/python'
        if not python.is_file():
            parser.error('Create the server .venv-gpu first (see docs/CAMPUS_WORKFLOW.md)')
        if not shutil.which('tmux'):
            parser.error('tmux is not installed on the server')
        subprocess.run([str(python), str(ROOT / 'src/train.py'), '--check-data'], check=True)
        if subprocess.run(['tmux', 'has-session', '-t', args.session], capture_output=True).returncode == 0:
            parser.error('tmux session already exists; attach instead of starting another training job')
        if ((shutil.which('sbatch') and not os.environ.get('SLURM_JOB_ID'))
                or (shutil.which('qsub') and not os.environ.get('PBS_JOBID'))):
            parser.error('Scheduler detected. Obtain a GPU allocation and launch inside it; tmux does not allocate GPUs.')
        # An already-running tmux server may retain an old CUDA/cache environment.
        # Pass these explicitly to the new session instead of relying on inheritance.
        assignments = [f'{key}={os.environ[key]}' for key in
                       ('CUDA_VISIBLE_DEVICES', 'HF_HOME', 'HF_HUB_CACHE', 'HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE')
                       if key in os.environ]
        command = ['tmux', 'new-session', '-d', '-s', args.session, '-c', str(ROOT), 'env', *assignments,
                   str(python), str(Path(__file__).resolve()), '_run', '--output-dir', str(args.output_dir),
                   '--max-seq-length', str(args.max_seq_length)]
        if args.pipeline: command += ['--pipeline']
        if args.resume_checkpoint: command += ['--resume-checkpoint', str(args.resume_checkpoint.resolve())]
        subprocess.run(command, check=True)
        print(f'Started server tmux session {args.session}. Attach: tmux attach -t {args.session}')
        print(f'Log: {args.output_dir / "training.log"}; inspect first loss before leaving campus.')


if __name__ == '__main__':
    main()
