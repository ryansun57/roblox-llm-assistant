#!/usr/bin/env bash
set -euo pipefail
task_dir="$HOME/roblox-pd/buildmate-model-v01"
session="buildmate-model-v01"
if python3 - <<'PY'
import json,urllib.request
try:
    with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2) as r:
        d=json.load(r)
    raise SystemExit(0 if d.get('app')=='buildmate-v01' else 1)
except Exception:
    raise SystemExit(1)
PY
then
    echo MODEL_ALREADY_READY
    exit 0
fi
if tmux has-session -t "$session" 2>/dev/null; then
    echo "Existing model session found; waiting for health."
else
    source /opt/miniforge3/etc/profile.d/conda.sh
    conda activate "$HOME/.conda/envs/roblox-pd"
    python - "$task_dir" <<'PY'
import socket,sys
from pathlib import Path
assert (Path.home()/'roblox-pd/pilot-experiment-v1/outputs/lora_adapter/training_manifest.json').is_file(), 'Missing pilot adapter'
s=socket.socket()
try:s.bind(('127.0.0.1',8080))
finally:s.close()
PY
    tmux new-session -d -s "$session" bash -lc 'source /opt/miniforge3/etc/profile.d/conda.sh && conda activate /home/YOUR_USER/.conda/envs/roblox-pd && CUDA_VISIBLE_DEVICES=0 python -u /home/YOUR_USER/roblox-pd/buildmate-model-v01/remote_model_server.py >> /home/YOUR_USER/roblox-pd/buildmate-model-v01/model.log 2>&1'
fi
for attempt in $(seq 1 60); do
    if python3 - <<'PY'
import json,urllib.request
try:
    with urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=2) as r:d=json.load(r)
    raise SystemExit(0 if d.get('app')=='buildmate-v01' else 1)
except Exception:raise SystemExit(1)
PY
    then echo MODEL_READY; exit 0; fi
    if ! tmux has-session -t "$session" 2>/dev/null; then tail -n 35 "$task_dir/model.log"; exit 1; fi
    sleep 2
done
echo "Model startup timed out; inspect model.log before retrying."
tail -n 25 "$task_dir/model.log"
exit 1
