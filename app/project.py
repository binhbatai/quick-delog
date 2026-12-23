# -*- coding: utf-8 -*-
"""Luu/doc trang thai mot du an su kien (projects/<ten>/project.json)."""
import json, os, re, shutil, threading, time, unicodedata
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


def rename(old_name, new_name):
    new_name = slug(new_name)
    if not new_name:
        raise ValueError("Tên sự kiện không hợp lệ.")
    if new_name == old_name:
        return old_name
    old_dir = pdir(old_name)
    new_dir = pdir(new_name)
    if not os.path.isdir(old_dir):
        raise FileNotFoundError("Không tìm thấy sự kiện.")
    if os.path.exists(new_dir):
        raise ValueError(f"Sự kiện '{new_name}' đã tồn tại.")
    with _lock:
        os.rename(old_dir, new_dir)
        st = load(new_name)
        st["name"] = new_name
        if st.get("recap", {}).get("title") == old_name:
            st["recap"]["title"] = new_name
        for c in st.get("clips", []):
            if c.get("proxy") and old_dir in c["proxy"]:
                c["proxy"] = c["proxy"].replace(old_dir, new_dir, 1)
        save(st)
    return new_name


def delete(name):
    d = pdir(name)
    if not os.path.isdir(d):
        raise FileNotFoundError("Không tìm thấy sự kiện.")
    with _lock:
        shutil.rmtree(d)
    return True
