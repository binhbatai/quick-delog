# -*- coding: utf-8 -*-
"""Luu/doc trang thai mot du an su kien (projects/<ten>/project.json)."""
import json, os, re, threading, time, unicodedata
from . import config

_lock = threading.RLock()


def slug(name):
    s = unicodedata.normalize("NFC", name).strip()
    s = re.sub(r'[<>:"/\\|?*]+', "-", s)
    return s or time.strftime("su-kien-%Y%m%d-%H%M")


def pdir(name, *sub):
    p = os.path.join(config.PROJECTS, name, *sub)
    return p


def new(name, sources):
    name = slug(name)
    d = pdir(name)
    for s in ("proxies", "frames", "sheets", "looks", "claude", "renders"):
        os.makedirs(os.path.join(d, s), exist_ok=True)
    st = load(name) if os.path.exists(os.path.join(d, "project.json")) else {
        "name": name, "created": time.strftime("%Y-%m-%d %H:%M"), "sources": [],
        "clips": [], "cameras": {}, "candidates": [], "settings": {
            "delog": True, "proxy_with_lut": True,
        }, "recap": {"duration": 60, "aspect": "16:9", "music": "", "logo": "",
                      "title": name, "subtitle": "", "beat_sync": True},
        "export": {"resolution": "source", "fps": "source", "bitrate": "source", "codec": "h264",
                   "format": "mp4", "aspect": "16:9", "quality_source": "original"},
    }
    for s in sources:
        if s and s not in st["sources"]:
            st["sources"].append(s)
    save(st)
    return st


def load(name):
    with _lock:
        with open(pdir(name, "project.json"), encoding="utf-8") as f:
            return json.load(f)


def save(st):
    with _lock:
        p = pdir(st["name"], "project.json")
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)


def update(name, fn):
    """Doc-sua-ghi an toan giua cac luong."""
    with _lock:
        st = load(name)
        fn(st)
        save(st)
        return st


def list_all():
    if not os.path.isdir(config.PROJECTS):
        return []
    out = []
    for n in os.listdir(config.PROJECTS):
        if os.path.exists(pdir(n, "project.json")):
            out.append((os.path.getmtime(pdir(n, "project.json")), n))
    return [n for _, n in sorted(out, reverse=True)]
