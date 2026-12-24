# -*- coding: utf-8 -*-
"""Dung danh sach canh (selects) va recap: do nhip nhac, ke hoach tu dong, ghep thanh timeline chung
cho ca CapCut lan MP4."""
import json, os, subprocess, time
import numpy as np
from . import config, color

ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}


# ------------------------------------------------------------------ nhip nhac
def beats(music):
    """Tra ve (bpm, [thoi diem beat]) bang onset-envelope + tu tuong quan (khong can librosa)."""
    sr, hop = 22050, 512
    r = subprocess.run([config.FFMPEG, "-v", "error", "-i", music, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, **config.NO_WIN)
    x = np.frombuffer(r.stdout, np.float32)
    if len(x) < sr * 3:
        return 120.0, [], len(x) / sr if len(x) else 0
    dur = len(x) / sr
    n = len(x) // hop
    fr = x[:n * hop].reshape(n, hop) * np.hanning(hop)
    spec = np.abs(np.fft.rfft(fr, axis=1))
    spec = np.log1p(spec * 10)
    flux = np.maximum(0, np.diff(spec, axis=0)).sum(1)
    flux = np.concatenate([[0], flux])
    flux = flux - np.convolve(flux, np.ones(16) / 16, "same")
    flux = np.maximum(flux, 0)
    fps = sr / hop
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)
    # uu tien quanh 120bpm (nhac su kien)
    lags = np.arange(lo, hi)
    w = np.exp(-0.5 * (np.log2((60 * fps / lags) / 120.0) / 0.9) ** 2)
    lag = int(lags[np.argmax(ac[lo:hi] * w)])
    bpm = 60 * fps / lag
    # chon pha tot nhat
    best, ph = -1, 0
    for p in range(lag):
        s = flux[p::lag].sum()
        if s > best:
            best, ph = s, p
    bt = list(np.arange(ph, n, lag) / fps)
    return round(float(bpm), 1), [round(float(b), 3) for b in bt], dur


def snap(t, grid):
    if not grid:
        return t
    i = int(np.argmin(np.abs(np.array(grid) - t)))
    return grid[i]


# ------------------------------------------------------------------ chon canh
def kept(st):
    """Canh duoc giu: final (nguoi/Claude chot) uu tien, neu chua chot thi theo auto 'pick'."""
    out = []
    manual = st.get("settings", {}).get("select_mode", "manual") == "manual"
    used = {c["id"] for c in st["clips"] if c.get("use", True) is not False}
    for c in st["candidates"]:
        if (c.get("status") == "manual") != manual or c["clip"] not in used:
            continue  # chi lay doan cua che do dang chon (thu cong / Claude), clip dang tick
        f = c.get("final")
        if f is True or (f is None and c["status"] == "pick"):
            out.append(c)
    return sorted(out, key=lambda c: c["time"])


def clip_map(st):
    return {c["id"]: c for c in st["clips"]}


def camera_lut(st, clip):
    if not st["settings"].get("delog", True):
        return None
    if "clip_lut" in clip:  # LUT rieng cua clip (dat o o cua clip trong muc Mau & LUT)
        return clip["clip_lut"] or None
    cam = st["cameras"].get(clip.get("cam_key"), {})
    if cam.get("delog") and cam.get("lut"):
        return cam["lut"]
    return None


def clip_bitrate(c):
    """Toc do bit goc (Mbps) cua clip."""
    b = c.get("bitrate")
    if b and float(b) > 0:
        return round(float(b), 1)
    if c.get("size") and c.get("duration") and float(c["duration"]) > 0:
        return round(float(c["size"]) * 8.0 / float(c["duration"]) / 1_000_000.0, 1)
    return 0.0


def selects_timeline(st):
    cm = clip_map(st)
    items = []
    for c in kept(st):
        cl = cm[c["clip"]]
        a, b = c.get("in_f", c["in"]), c.get("out_f", c["out"])
        ew, eh = color.eff_dims(cl)
        items.append({"kind": "video", "cand": c["id"], "path": cl["path"], "src_in": a, "dur": round(b - a, 3),
                      "width": ew, "height": eh, "raw_width": cl["width"], "raw_height": cl["height"],
                      "rot": color.norm_rot(cl.get("user_rot")), "audio_fill": color.norm_audio_fill(cl.get("audio_fill")),
                      "duration": cl["duration"],
                      "fps": cl.get("fps") or 30, "bitrate": clip_bitrate(cl),
                      "lut": camera_lut(st, cl), "volume": 1.0, "audio": "source", "has_audio": cl["has_audio"],
                      "label": c.get("label", "")})
    return items


def auto_plan(st):
    """Ke hoach recap khong can Claude: rai deu theo thoi gian, uu tien diem cao + khoanh khac on ao."""
    r = st["recap"]
    target = float(r.get("duration", 60))
    shot = 2.0
    ks = kept(st)
    if not ks:
        return {"items": []}
    n = max(4, int(target / shot))
    if len(ks) > n:
        # chia thanh n o thoi gian, moi o lay canh diem cao nhat
        t0, t1 = ks[0]["time"], ks[-1]["time"] + 1
        buckets = [[] for _ in range(n)]
        for c in ks:
            buckets[min(n - 1, int((c["time"] - t0) / (t1 - t0) * n))].append(c)
        pick = [max(b, key=lambda c: c["score"] + (0.1 if c.get("loud") else 0)) for b in buckets if b]
    else:
        pick = ks
    # it canh -> keo dai moi canh (toi da 6s/canh) de gan dat thoi luong muc tieu
    shot = max(shot, min(6.0, target / len(pick)))
    items = []
    for c in pick:
        a0, b0 = c.get("in_f", c["in"]), c.get("out_f", c["out"])
        mid = (a0 + b0) / 2
        a = max(a0, mid - shot / 2)
        items.append({"cand": c["id"], "in": round(a, 2), "out": round(min(b0, a + shot), 2), "audio": "music"})
    return {"title": r.get("title", ""), "subtitle": r.get("subtitle", ""), "items": items, "source": "auto"}


def recap_timeline(st, plan):
    """Ghep ke hoach (Claude hoac auto) -> items + texts + duck; khop nhip nhac neu bat."""
    r = st["recap"]
    cm = clip_map(st)
    cands = {c["id"]: c for c in st["candidates"]}
    music = r.get("music") or ""
    grid = []
    if music and os.path.exists(music) and r.get("beat_sync", True):
        bpm, bt, mdur = beats(music)
        # luoi = moi beat (cat tren beat)
        grid = bt
    items, duck, texts = [], [], []
    t = 0.0
    for it in plan.get("items", []):
        c = cands.get(it.get("cand"))
        if not c:
            continue
        cl = cm[c["clip"]]
        a = float(it.get("in", c["in"]))
        b = float(it.get("out", c["out"]))
        a = max(0.0, min(a, cl["duration"] - 0.2)); b = max(a + 0.3, min(b, cl["duration"]))
        dur = b - a
        src_audio = it.get("audio") == "source"
        if grid and not src_audio:
            end = snap(t + dur, grid)
            if end - t < 0.5:  # qua ngan -> beat ke tiep
                nxt = [g for g in grid if g > t + 0.5]
                end = nxt[0] if nxt else t + dur
            dur = min(end - t, cl["duration"] - a)
        dur = round(dur, 3)
        if src_audio:
            duck.append((t, dur))
        ew, eh = color.eff_dims(cl)
        items.append({"kind": "video", "cand": c["id"], "path": cl["path"], "src_in": round(a, 3), "dur": dur,
                      "width": ew, "height": eh, "raw_width": cl["width"], "raw_height": cl["height"],
                      "rot": color.norm_rot(cl.get("user_rot")), "audio_fill": color.norm_audio_fill(cl.get("audio_fill")),
                      "duration": cl["duration"],
                      "fps": cl.get("fps") or 30, "bitrate": clip_bitrate(cl),
                      "lut": camera_lut(st, cl), "volume": config.VOICE_GAIN if src_audio else 0.0,
                      "audio": "source" if src_audio else "music", "has_audio": cl["has_audio"]})
        if it.get("text"):
            texts.append({"start": t, "dur": dur, "text": it["text"], "sub": it.get("sub", ""), "y": -0.7,
                          "size": 9, "size2": 6})
        t += dur
    title = plan.get("title") or r.get("title")
    if title and items:
        texts.insert(0, {"start": 0.0, "dur": min(3.5, t), "text": title,
                         "sub": plan.get("subtitle") or r.get("subtitle", ""), "y": 0.0, "size": 14, "size2": 7})
    logo = r.get("logo")
    if logo and os.path.exists(logo):
        items.append({"kind": "photo", "path": logo, "dur": 2.5, "width": 0, "height": 0, "scale": 0.6})
        t += 2.5
    return {"items": items, "texts": texts, "duck": duck, "music": music if music and os.path.exists(music) else None,
            "total": round(t, 3)}


def load_plan(st):
    from . import project
    p = project.pdir(st["name"], "claude", "recap_plan.json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return None
