"""Download official tokenizer metadata and Luau syntax tools into .tools only."""
import hashlib
import json
from pathlib import Path
import platform
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'RobloxPD-local-validation/1.0'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    manifest = []
    for size in ('3B', '7B'):
        model = f'unsloth/Qwen2.5-Coder-{size}-Instruct-bnb-4bit'
        revision = json.loads(fetch(f'https://huggingface.co/api/models/{model}'))['sha']
        directory = ROOT / '.tools' / f'qwen-{size.lower()}-tokenizer'
        directory.mkdir(parents=True, exist_ok=True)
        for filename in ('tokenizer.json', 'tokenizer_config.json'):
            url = f'https://huggingface.co/{model}/resolve/{revision}/{filename}'
            content = fetch(url)
            (directory / filename).write_bytes(content)
            manifest.append({'url': url, 'path': str((directory / filename).relative_to(ROOT)),
                             'sha256': hashlib.sha256(content).hexdigest()})
        print(f'Downloaded {model} tokenizer at {revision}', flush=True)
    release = json.loads(fetch('https://api.github.com/repos/luau-lang/luau/releases/latest'))
    filename = 'luau-windows.zip' if platform.system() == 'Windows' else 'luau-ubuntu.zip'
    asset = next(a for a in release['assets'] if a['name'] == filename)
    content = fetch(asset['browser_download_url'])
    digest = hashlib.sha256(content).hexdigest()
    if asset.get('digest') and asset['digest'] != 'sha256:' + digest:
        raise ValueError('Official release digest mismatch')
    archive = ROOT / '.tools' / filename
    archive.write_bytes(content)
    directory = ROOT / '.tools/luau'
    directory.mkdir(parents=True, exist_ok=True)
    # Extract explicitly named binaries only, with no archive path traversal.
    allowed = {'luau.exe', 'luau-compile.exe', 'luau-analyze.exe', 'luau', 'luau-compile', 'luau-analyze'}
    with zipfile.ZipFile(archive) as handle:
        for member in handle.infolist():
            basename = Path(member.filename).name
            if basename in allowed:
                target = directory / basename
                target.write_bytes(handle.read(member))
                if platform.system() != 'Windows':
                    target.chmod(0o755)
    manifest.append({'url': asset['browser_download_url'], 'release': release['tag_name'],
                     'sha256': digest, 'upstream_digest_checked': bool(asset.get('digest'))})
    (ROOT / '.tools/download_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('Downloaded official Luau tools:', release['tag_name'])


if __name__ == '__main__':
    main()
