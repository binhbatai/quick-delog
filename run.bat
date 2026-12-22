@echo off
chcp 65001 >nul
title Quick Delog
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Dang cai moi truong lan dau...
  uv venv --python 3.11 .venv
  uv pip install --python .venv\Scripts\python.exe fastapi "uvicorn[standard]" opencv-python-headless numpy pillow anthropic
)
.venv\Scripts\python.exe -c "import anthropic" 2>nul || uv pip install --python .venv\Scripts\python.exe anthropic
if not exist "assets\capcut_seed.json" .venv\Scripts\python.exe -X utf8 tools\make_seed.py
start "" http://127.0.0.1:8787
.venv\Scripts\python.exe -X utf8 -m uvicorn app.server:app --host 127.0.0.1 --port 8787
