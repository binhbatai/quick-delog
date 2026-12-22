# -*- coding: utf-8 -*-
"""Cai dat chung cua app (khong theo su kien): giao dien, ngon ngu, ket noi Claude.
Luu o EventCut/app_settings.json tren may nay. API key chi luu tren may, khong bao gio tra ve giao dien."""
import json, os, shutil, threading
from . import config

PATH = os.path.join(config.DATA_DIR, "app_settings.json")
_lock = threading.Lock()

MODELS = [  # (id, nhan hien thi)
    ("claude-opus-5-5", "Claude Opus 5.5 — chọn cảnh tốt nhất"),
    ("claude-sonnet-5-5", "Claude Sonnet 5.5 — nhanh, rẻ hơn"),
    ("claude-haiku-5-5", "Claude Haiku 5.5 — rẻ nhất"),
]


def claude_cli():
    """Duong dan lenh `claude` (Claude Code CLI) neu may co cai."""
    p = shutil.which("claude")
    if p:
        return p
    cands = (
        os.path.expanduser("~/.local/bin/claude"),
        "/opt/homebrew/bin/claude",
        "/usr/local/bin/claude",
    ) if config.IS_MAC else (
        os.path.expandvars(r"%USERPROFILE%\.local\bin\claude.exe"),
        os.path.expandvars(r"%APPDATA%\npm\claude.cmd"),
    )
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def agy_cli():
    """Duong dan lenh `agy` (Antigravity CLI) neu may co cai."""
    p = shutil.which("agy")
    if p:
        return p
    cands = (
        os.path.expanduser("~/.local/bin/agy"),
        "/opt/homebrew/bin/agy",
        "/usr/local/bin/agy",
        "/Applications/Antigravity.app/Contents/Resources/app/bin/agy",
    ) if config.IS_MAC else (
        os.path.expandvars(r"%USERPROFILE%\.local\bin\agy.exe"),
        os.path.expandvars(r"%APPDATA%\npm\agy.cmd"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\antigravity\bin\agy.cmd"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\antigravity\bin\agy.exe"),
    )
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def antigravity_app():
    """Duong dan ung dung Antigravity Desktop neu may co cai."""
    cands = (
        "/Applications/Antigravity.app",
        os.path.expanduser("~/Applications/Antigravity.app"),
    ) if config.IS_MAC else (
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\antigravity\Antigravity.exe"),
        os.path.expandvars(r"%PROGRAMFILES%\Antigravity\Antigravity.exe"),
    )
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def defaults():
    return {"theme": "crimson", "lang": "vi", "font": "normal",
            "claude": {"mode": "off", "api_key": "", "model": "claude-opus-5-5", "code_auto": False, "agy_auto": False}}


def load():
    d = defaults()
    if os.path.exists(PATH):
        try:
            u = json.load(open(PATH, encoding="utf-8"))
            d.update({k: v for k, v in u.items() if k != "claude"})
            d["claude"].update(u.get("claude", {}))
        except (OSError, json.JSONDecodeError):
            pass
    if d.get("theme") == "hana":
        d["theme"] = "crimson"
    return d


def save(d):
    with _lock:
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        tmp = PATH + ".tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, PATH)


def public():
    """Ban gui cho giao dien: an API key."""
    d = load()
    k = d["claude"].get("api_key") or ""
    d["claude"] = dict(d["claude"], api_key="", has_key=bool(k),
                       key_hint=(k[:7] + "…" + k[-4:]) if len(k) > 14 else ("đã lưu" if k else ""),
                       env_key=bool(os.environ.get("ANTHROPIC_API_KEY")))
    d["claude_cli"] = claude_cli()
    d["agy_cli"] = agy_cli()
    d["antigravity_app"] = antigravity_app()
    d["models"] = [{"id": m, "label": l} for m, l in MODELS]
    return d


def update(body):
    d = load()
    for k in ("theme", "lang", "font"):
        if k in body:
            d[k] = body[k]
    c = body.get("claude") or {}
    for k in ("mode", "model", "code_auto", "agy_auto"):
        if k in c:
            d["claude"][k] = c[k]
    if c.get("api_key"):            # chi ghi khi nguoi dung nhap key moi
        d["claude"]["api_key"] = c["api_key"].strip()
    if c.get("clear_key"):
        d["claude"]["api_key"] = ""
    save(d)
    return public()
