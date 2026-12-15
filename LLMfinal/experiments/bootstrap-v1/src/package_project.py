"""Create/check a checksummed transfer ZIP. Excludes environments, caches and credentials."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def build(output, mode='school', run_dir=None):
    output = output.resolve()
    if output.exists():
        raise ValueError(f'Archive already exists: {output}; choose another --output')
    files = set()
    for directory in ('src', 'scripts', 'tests', 'data', 'examples', 'config', 'docs'):
        files.update(p for p in (ROOT / directory).rglob('*') if p.is_file()
                     and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.zip')
                     and not any(part.startswith('.') for part in p.relative_to(ROOT).parts))
    for name in ('README.md', 'PROJECT_STATUS.md', 'requirements-gpu.txt', 'requirements-local-check.txt', '.gitignore'):
        path = ROOT / name
        if path.is_file(): files.add(path)
    for name in ('dataset_build_report.json', 'dataset_audit_3b.json', 'dataset_audit_7b.json',
                 'tokenizer_transformers_check.json', 'validation_tool_sources.json', 'dataset_review.md', 'laptop_validation.json'):
        path = ROOT / 'outputs' / name
        if path.is_file(): files.add(path)
    entries = [(path, path.relative_to(ROOT).as_posix()) for path in files]
    if mode == 'return':
        run_dir = (run_dir or ROOT / 'outputs').resolve()
        required = ['roblox-pd-llm.gguf', 'roblox-pd-llm.system.txt', 'roblox-pd-llm.export.json',
                    'training_manifest.json', 'eval_report.md', 'eval_metrics.json', 'eval_generations.json',
                    'loss_curve.png', 'loss_history.json']
        for name in required:
            path = run_dir / name
            if not path.is_file(): raise ValueError(f'Missing trained artifact: {path}')
            entries.append((path, 'outputs/' + name))
        adapter = run_dir / 'lora_adapter'
        if not (adapter / 'adapter_config.json').is_file():
            raise ValueError('Missing LoRA adapter config')
        entries += [(p, 'outputs/lora_adapter/' + p.relative_to(adapter).as_posix())
                    for p in adapter.rglob('*') if p.is_file()]
    names = [name for _, name in entries]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate archive paths')
    manifest = {'mode': mode, 'school_access': 'campus_only',
                'files': [{'path': name, 'bytes': p.stat().st_size, 'sha256': digest(p)}
                          for p, name in sorted(entries, key=lambda v: v[1])]}
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        for path, name in sorted(entries, key=lambda v: v[1]): archive.write(path, name)
        archive.writestr('PACKAGE_MANIFEST.json', json.dumps(manifest, ensure_ascii=False, indent=2))
    verify(output)
    output.with_suffix(output.suffix + '.sha256').write_text(digest(output) + '  ' + output.name + '\n', encoding='utf-8')
    return manifest


def verify(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)): raise ValueError('Duplicate ZIP entries')
        manifest = json.loads(archive.read('PACKAGE_MANIFEST.json'))
        expected = {item['path'] for item in manifest['files']} | {'PACKAGE_MANIFEST.json'}
        if set(names) != expected: raise ValueError('Archive content/manifest mismatch')
        for item in manifest['files']:
            name = PurePosixPath(item['path'])
            if name.is_absolute() or '..' in name.parts or '\\' in item['path'] or ':' in item['path']:
                raise ValueError('Unsafe archive path')
            result = hashlib.sha256()
            size = 0
            with archive.open(item['path']) as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                    result.update(chunk)
                    size += len(chunk)
            if result.hexdigest() != item['sha256'] or size != item['bytes']:
                raise ValueError(f'Checksum mismatch: {name}')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['school', 'return'], default='school')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'outputs/roblox-pd-school.zip')
    parser.add_argument('--verify', type=Path)
    args = parser.parse_args()
    result = verify(args.verify) if args.verify else build(args.output, args.mode, args.run_dir)
    print(json.dumps({'status': 'verified', 'mode': result['mode'], 'files': len(result['files'])}))
