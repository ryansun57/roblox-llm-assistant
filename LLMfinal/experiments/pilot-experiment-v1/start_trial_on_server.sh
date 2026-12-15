#!/usr/bin/env bash
set -euo pipefail
trial_dir="$HOME/roblox-pd/pilot-experiment-v1"
archive="$HOME/roblox-pilot-experiment-v1.zip"
session="roblox-pd-exp2"
if [ -e "$trial_dir" ]; then
    echo "Existing experiment directory preserved: $trial_dir"
    if [ -f "$trial_dir/pipeline_status.json" ]; then cat "$trial_dir/pipeline_status.json"; fi
    exit 2
fi
command -v tmux >/dev/null
if tmux has-session -t "$session" 2>/dev/null; then
    echo "Existing tmux session preserved: $session"
    exit 2
fi
# Confirm archive hashes before unpacking to a new isolated directory.
python3 - "$archive" "$trial_dir" <<'PY'
import hashlib,json,sys,zipfile
from pathlib import Path
archive,dest=Path(sys.argv[1]),Path(sys.argv[2])
with zipfile.ZipFile(archive) as z:
    manifest=json.loads(z.read('PACKAGE_MANIFEST.json'))
    allowed={r['path'] for r in manifest['files']}|{'PACKAGE_MANIFEST.json'}
    if set(z.namelist())!=allowed: raise SystemExit('Unexpected archive entries')
    for row in manifest['files']:
        rel=Path(row['path'])
        if rel.is_absolute() or '..' in rel.parts: raise SystemExit('Unsafe archive path')
        blob=z.read(row['path'])
        if len(blob)!=row['bytes'] or hashlib.sha256(blob).hexdigest()!=row['sha256']:
            raise SystemExit('Archive checksum mismatch: '+row['path'])
    dest.mkdir(parents=True,exist_ok=False)
    z.extractall(dest)
print('Verified and extracted:',dest)
PY
source /opt/miniforge3/etc/profile.d/conda.sh
conda activate "$HOME/.conda/envs/roblox-pd"
cd "$trial_dir"
python -m unittest -v
python src/train.py --check-data
python check_experiment.py --tokenizer "$HOME/roblox-pd/outputs/lora_adapter" --report server_preflight.json
CUDA_VISIBLE_DEVICES=0 python - <<'PY'
import torch
assert torch.cuda.is_available(), 'CUDA unavailable'
free,total=torch.cuda.mem_get_info(0)
print('GPU:',torch.cuda.get_device_name(0),'free GiB:',round(free/1024**3,2))
assert free>=6*1024**3, 'Less than 6 GiB free; stop instead of starting an overloaded trial'
PY
tmux new-session -d -s "$session" bash -lc 'source /opt/miniforge3/etc/profile.d/conda.sh && conda activate /home/YOUR_USER/.conda/envs/roblox-pd && cd /home/YOUR_USER/roblox-pd/pilot-experiment-v1 && CUDA_VISIBLE_DEVICES=0 python -u run_pipeline.py'
echo "STARTED tmux session: $session"
echo "Logs: $trial_dir/experiment.log"
echo "Status: $trial_dir/pipeline_status.json"
sleep 5
if [ -f pipeline_status.json ]; then cat pipeline_status.json; fi
if [ -f experiment.log ]; then tail -n 25 experiment.log; fi
