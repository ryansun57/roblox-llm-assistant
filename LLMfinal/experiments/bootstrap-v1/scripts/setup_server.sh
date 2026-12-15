#!/usr/bin/env bash
# Run only on the school Ubuntu server. Uses no sudo/global pip installation.
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"
if [[ "$(uname -s)" != Linux ]]; then
    echo "Run on the Ubuntu GPU server, not Windows." >&2
    exit 2
fi
command -v python3.11 >/dev/null || { echo "Python 3.11 is required; use the school's supported module/environment." >&2; exit 2; }
if [[ ! -x .venv-gpu/bin/python ]]; then
    python3.11 -m venv .venv-gpu
fi
.venv-gpu/bin/python -m pip install --upgrade pip
# Optional: set TORCH_INDEX_URL to the official CUDA wheel index selected for
# the school's driver (https://pytorch.org/get-started/locally/).
if [[ -n "${TORCH_INDEX_URL:-}" ]]; then
    .venv-gpu/bin/python -m pip install torch --index-url "$TORCH_INDEX_URL"
fi
.venv-gpu/bin/python -m pip install -r requirements-gpu.txt
.venv-gpu/bin/python -m pip check
.venv-gpu/bin/python -c 'import torch; print(torch.__version__, torch.version.cuda); assert torch.cuda.is_available(), "CUDA is not available; fix the driver/PyTorch match before training"'
mkdir -p outputs
.venv-gpu/bin/python -m pip freeze > outputs/requirements-gpu-resolved.txt
.venv-gpu/bin/python src/train.py --check-data
echo "Server environment ready. Activate: source .venv-gpu/bin/activate"
