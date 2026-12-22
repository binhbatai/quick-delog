# -*- coding: utf-8 -*-
"""Khoi dong server cho ban cai dat (chay bang pythonw, khong cua so).
Nhat ky ghi vao logs/server.log canh thu muc app."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("QUICKDELOG_DATA") or (
    os.path.expanduser("~/Movies/Quick Delog") if (sys.platform == "darwin" and ".app/" in ROOT) else ROOT
)
os.makedirs(os.path.join(DATA, "logs"), exist_ok=True)
os.makedirs(os.path.join(DATA, "luts"), exist_ok=True)
os.makedirs(os.path.join(DATA, "projects"), exist_ok=True)
_log = open(os.path.join(DATA, "logs", "server.log"), "a", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = _log
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import uvicorn  # noqa: E402

if __name__ == "__main__":
    port = int(os.environ.get("QUICKDELOG_PORT", "8787"))
    uvicorn.run("app.server:app", host="127.0.0.1", port=port, log_level="warning")
