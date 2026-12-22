#!/usr/bin/env bash
# Chay nhanh Quick Delog tu ma nguon tren macOS (giong run.bat tren Windows).
set -e
cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
  echo "Dang cai uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

if [[ ! -x ".venv/bin/python" ]]; then
  echo "Dang cai moi truong Python 3.11 lan dau..."
  uv venv --python 3.11 .venv
  uv pip install --python .venv/bin/python fastapi "uvicorn[standard]" opencv-python-headless numpy pillow anthropic
fi

(sleep 2 && open "http://127.0.0.1:8787") &
exec .venv/bin/python -X utf8 -m uvicorn app.server:app --host 127.0.0.1 --port 8787
