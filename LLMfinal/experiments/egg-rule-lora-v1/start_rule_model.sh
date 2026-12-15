#!/usr/bin/env bash
set -euo pipefail
session=egg-rule-model-v1
if ! tmux has-session -t "$session" 2>/dev/null; then
  tmux new-session -d -s "$session" bash -lc 'source /opt/miniforge3/etc/profile.d/conda.sh && conda activate /home/YOUR_USER/.conda/envs/roblox-pd && CUDA_VISIBLE_DEVICES=0 python -u /home/YOUR_USER/roblox-pd/egg-rule-lora-v1/rule_model_server.py >> /home/YOUR_USER/roblox-pd/egg-rule-lora-v1/model.log 2>&1'
fi
for attempt in $(seq 1 90); do
  if python3 -c 'import json,urllib.request; assert json.load(urllib.request.urlopen("http://127.0.0.1:8080/health",timeout=2)).get("rule_adapter_active") is True' 2>/dev/null; then exit 0; fi
  if ! tmux has-session -t "$session" 2>/dev/null; then exit 1; fi
  sleep 2
done
exit 1
