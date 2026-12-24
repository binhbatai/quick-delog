# -*- coding: utf-8 -*-
"""Xuat MP4/MOV bang ffmpeg voi tuy chon giong bang Export cua CapCut."""
import os, tempfile
from . import config, color, proxy as proxymod

SHORT = {"480p": 480, "720p": 720, "1080p": 1080, "2K": 1440, "4K": 2160}
# Mbps tai 30fps, ti le 16:9: (thap, de xuat, cao)
RATE = {"480p": (2, 4, 6), "720p": (5, 8, 12), "1080p": (8, 14, 20), "2K": (16, 24, 35), "4K": (30, 45, 70)}


def dims(resolution, aspect):
    s = SHORT.get(resolution, 1080)
    ev = lambda x: int(round(x / 2)) * 2
    return {"16:9": (ev(s * 16 / 9), s), "9:16": (s, ev(s * 16 / 9)), "1:1": (s, s),
            "4:5": (s, ev(s * 5 / 4))}.get(aspect, (ev(s * 16 / 9), s))


def out_size(item, resolution):
    """Kich thuoc giu dung ti le clip nguon. resolution 'source' = giu nguyen do phan giai goc."""
    w, h = int(item.get("width") or 1920), int(item.get("height") or 1080)
    ev = lambda x: max(2, int(round(x / 2)) * 2)
    if resolution not in SHORT:
        return ev(w), ev(h)
    s = min(SHORT[resolution], min(w, h))  # khong phong to qua goc
    return (ev(s * w / h), s) if w >= h else (s, ev(s * h / w))


def fps_str(f):
    f = float(f)
    for a, b in ((23.976, "24000/1001"), (29.97, "30000/1001"), (59.94, "60000/1001"), (119.88, "120000/1001")):
        if abs(f - a) < 0.02:
            return b
    return f"{f:g}"


def bitrate(ex, short=None, items=None):
    if str(ex.get("bitrate", "")).replace(".", "").isdigit():
        return float(ex["bitrate"])
    if ex.get("bitrate") == "source":
        src_br = ex.get("source_bitrate") or 0
        if not src_br and items:
            brs = [float(i.get("bitrate") or 0) for i in items if i.get("kind") == "video"]
            src_br = max(brs) if brs else 0
        if src_br > 0:
            return round(max(1.0, min(200.0, float(src_br))), 1)
    res = ex.get("resolution", "1080p")
    if res not in RATE:  # 'source' -> lay muc gan nhat theo canh ngan
        res = min(SHORT, key=lambda k: abs(SHORT[k] - (short or 1080)))
    lo, mid, hi = RATE[res]
    b = {"low": lo, "recommended": mid, "high": hi}.get(ex.get("bitrate", "recommended"), mid)
    try:
        f = float(ex.get("fps_val") or ex.get("fps", 30))
    except (TypeError, ValueError):
        f = 30
    return round(b * max(1.0, f / 30) ** 0.7, 1)


def _esc(p):
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def _font():
    return config.find_font(bold=True)


def render(tl, ex, out_path, proxies=None, on_progress=None, workdir=None):
    """tl: {items, texts, duck, music, total}. ex: cai dat xuat. proxies: {path_goc: (proxy_path, lut_da_nuong)}"""
    if ex.get("size"):
        W, H = ex["size"]
    elif ex.get("resolution") == "source":
        v0 = next((i for i in tl["items"] if i.get("kind") == "video"), None)
        if v0:
            sw, sh = out_size(v0, "source")
            asp = ex.get("aspect")
            ev = lambda x: max(2, int(round(x / 2)) * 2)
            s = min(sw, sh)
            if asp in ("16:9", "9:16", "1:1", "4:5"):
                W, H = {"16:9": (ev(s * 16 / 9), s), "9:16": (s, ev(s * 16 / 9)),
                        "1:1": (s, s), "4:5": (s, ev(s * 5 / 4))}[asp]
                if abs((sw / sh) - (W / H)) < 0.03:
                    W, H = sw, sh
            else:
                W, H = sw, sh
        else:
            W, H = dims("1080p", ex.get("aspect", "16:9"))
    else:
        W, H = dims(ex.get("resolution", "1080p"), ex.get("aspect", "16:9"))
    fit = ex.get("fit", "crop")
    fv = ex.get("fps", 30)
    if fv in ("source", None, ""):
        fv = next((i.get("fps") for i in tl["items"] if i.get("fps")), 30)
    ex = dict(ex, fps_val=float(fv))
    F = fps_str(fv)
    use_proxy = ex.get("quality_source") == "proxy" and proxies
    inputs, fl = [], []
    k = 0
    for it in tl["items"]:
        d = it["dur"]
        if it["kind"] == "video":
            src, lut = it["path"], it.get("lut")
            rot = color.norm_rot(it.get("rot"))
            afill = color.norm_audio_fill(it.get("audio_fill"))
            if use_proxy and it["path"] in proxies:
                pr = proxies[it["path"]]
                p_path = pr[0]
                p_lut = pr[1] if len(pr) > 1 else False
                p_rot = color.norm_rot(pr[2]) if len(pr) > 2 else 0
                p_afill = color.norm_audio_fill(pr[3]) if len(pr) > 3 else ""
                if os.path.exists(p_path) and p_rot in (0, rot) and p_afill in ("", afill):
                    src = p_path
                    if p_lut:
                        lut = None
                    if p_rot == rot:
                        rot = 0
                    if p_afill == afill:
                        afill = ""
            inputs += ["-ss", f"{it['src_in']:.3f}", "-t", f"{d + 0.1:.3f}", "-i", src]
            # xoay truoc scale/crop de dung ti le khung hinh, sau do thu nho roi moi ap LUT
            chain = []
            rf = color.ff_rot_filter(rot)
            if rf:
                chain.append(rf)
            if fit == "pad":
                chain += [f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=bicubic",
                          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"]
            else:
                chain += [f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic", f"crop={W}:{H}"]
            if lut:
                chain.append(color.ff_lut_filter(lut))
        else:
            inputs += ["-loop", "1", "-t", f"{d + 0.1:.3f}", "-i", it["path"]]
            sc = it.get("scale", 1.0)
            chain = [f"scale={int(W * sc)}:{int(H * sc)}:force_original_aspect_ratio=decrease",
                     f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"]
        chain += ["setsar=1", f"fps={F}", "format=yuv420p", "tpad=stop_mode=clone:stop_duration=1",
                  f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]
        fl.append(f"[{k}:v]" + ",".join(chain) + f"[v{k}]")
        if it["kind"] == "video" and it.get("has_audio") and it.get("volume", 0) > 0:
            achain = ["aresample=48000", "aformat=channel_layouts=stereo"]
            pan = color.ff_audio_fill_pan(afill)
            if pan:
                achain.append(pan)
            achain += [f"volume={it['volume']}", "apad", f"atrim=duration={d:.3f}", "asetpts=PTS-STARTPTS"]
            fl.append(f"[{k}:a]" + ",".join(achain) + f"[a{k}]")
        else:
            fl.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f}[a{k}]")
        k += 1
    n = k
    if n == 0:
        raise RuntimeError("Timeline trong - chua co canh nao duoc chon.")
    fl.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")

    # chu (tieu de / chu thich)
    vlast = "vc"
    wd = workdir or tempfile.mkdtemp(prefix="eventcut_")
    font = _esc(_font())
    for i, tx in enumerate(tl.get("texts", [])):
        a, b = tx["start"], tx["start"] + tx["dur"]
        cy = H / 2 - tx.get("y", 0) * H / 2
        big = max(20, int(min(W, H) * tx.get("size", 12) / 190))
        for j, (txt, sz, dy) in enumerate(((tx.get("text", ""), big, 0),
                                            (tx.get("sub", ""), int(big * 0.55), big * 0.75))):
            if not txt:
                continue
            tf = os.path.join(wd, f"text_{i}_{j}.txt")
            open(tf, "w", encoding="utf-8").write(txt)
            y0 = cy - (big * 0.6 if tx.get("sub") else big / 2) + dy
            fl.append(f"[{vlast}]drawtext=fontfile='{font}':textfile='{_esc(tf)}':fontsize={sz}:fontcolor=white:"
                      f"shadowcolor=black@0.6:shadowx=3:shadowy=3:x=(w-tw)/2:y={y0:.0f}:"
                      f"enable='between(t,{a:.2f},{b:.2f})'[t{i}{j}]")
            vlast = f"t{i}{j}"

    total = tl["total"]
    alast = "ac"
    if tl.get("music"):
        inputs += ["-stream_loop", "-1", "-i", tl["music"]]
        m = n
        if tl.get("duck"):
            cond = "+".join(f"between(t,{a:.2f},{a + d:.2f})" for a, d in tl["duck"])
            vol = f"volume='if({cond},{config.MUSIC_DUCK},{config.MUSIC_VOL})':eval=frame"
        else:
            vol = f"volume={config.MUSIC_VOL}"
        fl.append(f"[{m}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={total:.3f},{vol},"
                  f"afade=t=out:st={max(0, total - 2):.2f}:d=2[mu]")
        fl.append("[ac][mu]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[am]")
        alast = "am"

    script = os.path.join(wd, "filter.txt")
    open(script, "w", encoding="utf-8").write(";\n".join(fl))
    codec = ex.get("codec", "h264")
    acc = proxymod.hw()
    if acc == "nvenc":
        enc = {"h264": "h264_nvenc", "hevc": "hevc_nvenc", "av1": "av1_nvenc"}.get(codec, "h264_nvenc")
    elif acc == "videotoolbox":
        enc = {"h264": "h264_videotoolbox", "hevc": "hevc_videotoolbox", "av1": "libsvtav1"}.get(codec, "h264_videotoolbox")
    else:
        enc = {"h264": "libx264", "hevc": "libx265", "av1": "libsvtav1"}.get(codec, "libx264")
    br = bitrate(ex, min(W, H), tl["items"])
    venc = ["-c:v", enc, "-b:v", f"{br}M", "-maxrate", f"{br * 1.5:.1f}M", "-bufsize", f"{br * 2:.1f}M"]
    if "nvenc" in enc:
        venc += ["-preset", "p5", "-rc", "vbr"]
    elif "videotoolbox" in enc:
        venc += ["-allow_sw", "1"]
    if enc in ("hevc_nvenc", "hevc_videotoolbox", "libx265"):
        venc += ["-tag:v", "hvc1"]
    args = inputs + ["-/filter_complex", script, "-map", f"[{vlast}]", "-map", f"[{alast}]", *venc,
                     "-r", f"{F}", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.3f}",
                     out_path]
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    proxymod.run_ffmpeg(args, total, on_progress)
    return out_path
