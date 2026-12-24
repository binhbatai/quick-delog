# -*- coding: utf-8 -*-
"""Nhan dien log/gamma va de xuat LUT (uu tien LUT da import trong CapCut)."""
import os, re, subprocess
from . import config

# tu khoa trong metadata -> (gamma, nhan)
GAMMA_RULES = [
    (r"s-?log3", "slog3", "Sony S-Log3"),
    (r"s-?log2", "slog2", "Sony S-Log2"),
    (r"s-?cinetone|s-cinetone", "scinetone", "Sony S-Cinetone"),
    (r"hlg|arib-std-b67", "hlg", "HLG"),
    (r"c-?log\s*3|clog3", "clog3", "Canon C-Log3"),
    (r"c-?log\s*2|clog2", "clog2", "Canon C-Log2"),
    (r"c-?log", "clog", "Canon C-Log"),
    (r"v-?log", "vlog", "Panasonic V-Log"),
    (r"f-?log2", "flog2", "Fujifilm F-Log2"),
    (r"f-?log", "flog", "Fujifilm F-Log"),
    (r"n-?log", "nlog", "Nikon N-Log"),
    (r"d-?log\s*m|dlogm", "dlogm", "DJI D-Log M"),
    (r"d-?log", "dlog", "DJI D-Log"),
    (r"apple\s*log", "applelog", "Apple Log"),
    (r"logc|log-c|alexa", "logc", "ARRI LogC"),
]
LOG_GAMMAS = {"slog3", "slog2", "clog", "clog2", "clog3", "vlog", "flog", "flog2", "nlog", "dlog", "dlogm",
              "applelog", "logc"}

# gamma -> tu khoa ten file LUT (sap uu tien)
LUT_HINTS = {
    "slog3": [r"slog3.*(lc-?709|709)", r"sgamut3.*slog3", r"slog3"],
    "slog2": [r"slog2"],
    "clog": [r"c-?log(?!2|3)", r"canon"], "clog2": [r"c-?log2"], "clog3": [r"c-?log3"],
    "vlog": [r"v-?log"], "flog": [r"f-?log(?!2)"], "flog2": [r"f-?log2"], "nlog": [r"n-?log"],
    "dlog": [r"d-?log(?!.?m)"], "dlogm": [r"d-?log.?m"], "applelog": [r"apple.?log"],
    "logc": [r"logc|alexa"],
}


def detect_profile(meta_txt, vstream, tags):
    gamma_raw = ""
    m = re.search(r'CaptureGammaEquation[^>]*value="([^"]*)"', meta_txt or "")
    if m:
        gamma_raw = m.group(1)
    gamut = ""
    m = re.search(r'CaptureColorPrimaries[^>]*value="([^"]*)"', meta_txt or "")
    if m:
        gamut = m.group(1)
    hay = " ".join([gamma_raw, (vstream or {}).get("color_transfer", "") or "",
                    " ".join(str(v) for v in (tags or {}).values())]).lower()
    if not gamma_raw:
        # tim trong chuoi nhung (DJI/Apple/Panasonic...) - chi doan dau de tranh nham
        hay += " " + (meta_txt or "")[:300000].lower()
    for pat, g, label in GAMMA_RULES:
        if re.search(pat, hay):
            src = "xml" if gamma_raw else "metadata"
            return {"gamma": g, "gamut": gamut, "label": label + (f" / {gamut}" if gamut else ""),
                    "is_log": g in LOG_GAMMAS, "source": src}
    if gamma_raw:
        return {"gamma": gamma_raw.lower(), "gamut": gamut, "label": gamma_raw, "is_log": False, "source": "xml"}
    return {"gamma": "rec709", "gamut": gamut, "label": "Rec.709 / chua ro", "is_log": False, "source": "none"}


def lut_library():
    """Tat ca LUT .cube: LUT trong CapCut + LUT nguoi dung them + LUT cai san cua app."""
    out = []
    seen = set()
    for base, origin in ((config.CAPCUT_LUTS, "CapCut"), (config.USER_LUTS, "Của bạn"),
                         (config.BUILTIN_LUTS, "Mặc định")):
        if not os.path.isdir(base):
            continue
        for dp, _, fn in os.walk(base):
            for f in fn:
                if f.lower().endswith(".cube"):
                    p = os.path.join(dp, f).replace("\\", "/")
                    if p.lower() in seen:
                        continue
                    seen.add(p.lower())
                    out.append({"path": p, "name": os.path.splitext(f)[0], "origin": origin})
    order = {"Của bạn": 0, "CapCut": 1, "Mặc định": 2}
    out.sort(key=lambda x: (order.get(x["origin"], 9), x["name"].lower()))
    return out


def suggest_lut(profile, lib=None):
    lib = lib if lib is not None else lut_library()
    g = (profile or {}).get("gamma")
    if not (profile or {}).get("is_log"):
        return None
    for pat in LUT_HINTS.get(g, []):
        hits = [l for l in lib if re.search(pat, l["name"].lower().replace("_", "-").replace(" ", ""))]
        if hits:
            # Sony: uu tien ban "LC-709" (khong TypeA) - tu nhien nhat cho su kien
            hits.sort(key=lambda l: (0 if re.search(r"lc-?709$", l["name"].lower()) else 1, len(l["name"])))
            return hits[0]["path"]
    return None


def heuristic_log_check(path, t=2.0):
    """Khong co metadata: lay 1 khung, do do tuong phan + bao hoa. Log thuong rat 'xam, nhat'."""
    import numpy as np
    r = subprocess.run([config.FFMPEG, "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1",
                        "-vf", "scale=320:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, **config.NO_WIN)
    if not r.stdout:
        return None
    a = np.frombuffer(r.stdout, np.uint8).astype(np.float32) / 255.0
    a = a.reshape(-1, 3)
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    p2, p98 = np.percentile(lum, [2, 98])
    sat = (a.max(1) - a.min(1)).mean()
    contrast = p98 - p2
    return {"contrast": round(float(contrast), 3), "saturation": round(float(sat), 3),
            "looks_log": bool(contrast < 0.55 and sat < 0.16 and p2 > 0.06)}


def norm_rot(rot):
    """Chuan hoa goc xoay nguoi dung ve 0 / 90 / 180 / 270 do (cung chieu kim dong ho)."""
    try:
        r = int(rot or 0) % 360
    except (TypeError, ValueError):
        return 0
    return r if r in (0, 90, 180, 270) else 0


def eff_dims(clip):
    """Kich thuoc hien thi thuc te sau khi ap goc xoay user_rot."""
    w, h = int(clip.get("width") or 0), int(clip.get("height") or 0)
    return (h, w) if norm_rot(clip.get("user_rot")) in (90, 270) else (w, h)


def ff_rot_filter(rot):
    """Bo loc xoay video cho ffmpeg (cung chieu kim dong ho)."""
    r = norm_rot(rot)
    if r == 90:
        return "transpose=1"
    if r == 180:
        return "transpose=1,transpose=1"
    if r == 270:
        return "transpose=2"
    return ""


def norm_audio_fill(mode):
    """Chuan hoa che do fill audio: '' (goc), 'l2r' (trai -> phai), 'r2l' (phai -> trai)."""
    return mode if mode in ("l2r", "r2l") else ""


def ff_audio_fill_pan(mode):
    """Bo loc pan fill kenh stereo (dat sau aformat=channel_layouts=stereo)."""
    m = norm_audio_fill(mode)
    if m == "l2r":
        return "pan=stereo|c0=c0|c1=c0"
    if m == "r2l":
        return "pan=stereo|c0=c1|c1=c1"
    return ""


def ff_audio_fill_filter(mode):
    """Chuoi filter audio day du cho -af khi chi co 1 kenh."""
    p = ff_audio_fill_pan(mode)
    return f"aformat=channel_layouts=stereo,{p}" if p else ""


def ff_lut_filter(lut_path):
    """Chuoi filter lut3d cho ffmpeg (escape duong dan Windows)."""
    p = lut_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    return f"lut3d=file='{p}':interp=tetrahedral"


def thumb(src, lut_path, out_jpg, dur=0, w=480, rot=0):
    """Anh nho 1 khung (da xoay + ap LUT) cho luoi chon clip."""
    t = max(0.0, min(dur * 0.4, dur - 0.5)) if dur else 1.0
    parts = []
    rf = ff_rot_filter(rot)
    if rf:
        parts.append(rf)
    parts.append(f"scale={w}:{w}:force_original_aspect_ratio=decrease:force_divisible_by=2")
    if lut_path:
        parts.append(ff_lut_filter(lut_path))
    subprocess.run([config.FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
                    "-vf", ",".join(parts), "-q:v", "3", out_jpg], capture_output=True, **config.NO_WIN)
    return os.path.exists(out_jpg)


def look_preview(src, lut_path, out_jpg, t=None, dur=0, split=True, w=640, rot=0):
    """Anh xem truoc LUT (ghep doi truoc/sau hoac toan khung sau LUT, da ap xoay)."""
    t = t if t is not None else max(0.0, min(dur * 0.4, dur - 0.5)) if dur else 1.0
    rf = ff_rot_filter(rot)
    sc = f"scale={w}:{w}:force_original_aspect_ratio=decrease:force_divisible_by=2"
    pre = (rf + "," + sc) if rf else sc
    if lut_path and split:
        vf = f"{pre},split[a][b];[b]{ff_lut_filter(lut_path)}[b2];[a][b2]hstack"
        cmd = [config.FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
               "-filter_complex", vf, "-q:v", "2", out_jpg]
    else:
        vf = pre + ("," + ff_lut_filter(lut_path) if lut_path else "")
        cmd = [config.FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
               "-vf", vf, "-q:v", "2", out_jpg]
    subprocess.run(cmd, capture_output=True, **config.NO_WIN)
    return os.path.exists(out_jpg)
