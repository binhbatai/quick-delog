# -*- coding: utf-8 -*-
"""Phan tich proxy: do rung, do net, phoi sang, chuyen canh -> cac 'khoanh khac' (candidate).
Gom nhom canh giong nhau, chon canh tot nhat moi nhom. Tao contact sheet cho Claude xem."""
import math, os, subprocess, time
import numpy as np
import cv2
from . import config

FPS = config.ANALYZE_FPS
W = config.ANALYZE_W


# ------------------------------------------------------------------ doc khung
def _dims(clip):
    w, h = clip["width"] or 16, clip["height"] or 9
    return W, max(2, int(round(W * h / w / 2)) * 2)


def read_frames(proxy, clip):
    w, h = _dims(clip)
    cmd = [config.FFMPEG, "-v", "error", "-i", proxy, "-vf", f"fps={FPS},scale={w}:{h}",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **config.NO_WIN)
    size = w * h * 3
    while True:
        b = p.stdout.read(size)
        if len(b) < size:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def read_audio_db(proxy, step=1.0 / FPS):
    r = subprocess.run([config.FFMPEG, "-v", "error", "-i", proxy, "-vn", "-ac", "1", "-ar", "8000",
                        "-f", "s16le", "-"], capture_output=True, **config.NO_WIN)
    if not r.stdout:
        return np.zeros(0)
    a = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
    n = int(8000 * step)
    k = len(a) // n
    if k == 0:
        return np.zeros(0)
    rms = np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1) + 1e-10)
    return 20 * np.log10(rms)


# ------------------------------------------------------------------ chi so
def _hist(hsv):
    h = cv2.calcHist([hsv], [0, 1], None, [16, 4], [0, 180, 0, 256])
    return cv2.normalize(h, h).flatten()


def _signature(bgr):
    g = cv2.cvtColor(cv2.resize(bgr, (32, 18), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = (g - g.mean()) / (g.std() + 1e-6)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hh = _hist(hsv)
    v = np.concatenate([g.flatten() / math.sqrt(g.size), hh * 0.8])
    return (v / (np.linalg.norm(v) + 1e-9)).astype(np.float32)


def _smooth(x, k):
    if len(x) < 2 or k <= 1:
        return x
    k = min(k, len(x))
    ker = np.ones(k) / k
    pad = np.pad(x, (k // 2, k - 1 - k // 2), mode="edge")
    return np.convolve(pad, ker, mode="valid")


def analyze_clip(clip, proxy, frames_dir, on_progress=None):
    win = None
    prev_g = None
    sharp, lum, hi, lo, dx, dy, resp, cut = [], [], [], [], [], [], [], []
    hists, keep_frames = [], []
    total = max(1, int(clip["duration"] * FPS))
    for i, fr in enumerate(read_frames(proxy, clip)):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        gf = g.astype(np.float32)
        if win is None:
            win = cv2.createHanningWindow(g.shape[::-1], cv2.CV_32F)
        sharp.append(cv2.Laplacian(g, cv2.CV_64F).var())
        l = gf / 255.0
        lum.append(float(l.mean()))
        hi.append(float((l > 0.97).mean()))
        lo.append(float((l < 0.03).mean()))
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        hh = _hist(hsv)
        if prev_g is not None:
            (sx, sy), r = cv2.phaseCorrelate(prev_g, gf, win)
            dx.append(sx); dy.append(sy); resp.append(r)
            cut.append(cv2.compareHist(hists[-1], hh, cv2.HISTCMP_BHATTACHARYYA))
        else:
            dx.append(0.0); dy.append(0.0); resp.append(1.0); cut.append(0.0)
        hists.append(hh)
        keep_frames.append(cv2.resize(fr, (W, fr.shape[0])) if fr.shape[1] != W else fr)
        prev_g = gf
        if on_progress and i % 20 == 0:
            on_progress(min(0.95, i / total))
    n = len(sharp)
    if n < 4:
        return {"metrics": None, "candidates": []}
    sharp = np.array(sharp); lum = np.array(lum); hi = np.array(hi); lo = np.array(lo)
    dx = np.array(dx); dy = np.array(dy); resp = np.array(resp); cut = np.array(cut)

    # rung = phan dao dong nhanh cua van toc; lia = van toc trung binh
    k = max(3, FPS + 1)
    sdx, sdy = _smooth(dx, k), _smooth(dy, k)
    jitter = np.hypot(dx - sdx, dy - sdy)
    jitter[resp < 0.04] = np.maximum(jitter[resp < 0.04], 6.0)  # mat bam -> coi nhu rung/chuyen dong manh
    shake = _smooth(jitter, FPS)
    pan = _smooth(np.hypot(sdx, sdy), FPS)

    p90 = np.percentile(sharp, 90) + 1e-6
    sharp_n = np.clip(0.5 * np.minimum(1, sharp / 150.0) + 0.5 * np.minimum(1, sharp / p90), 0, 1)
    shake_n = np.clip(shake / 4.0, 0, 1)
    pan_n = np.clip(pan / 12.0, 0, 1)
    expo = np.clip(1 - np.maximum(0, np.abs(lum - 0.45) - 0.25) * 3 - hi * 3 - lo * 2, 0, 1)
    q = 0.35 * sharp_n + 0.35 * (1 - shake_n) + 0.15 * expo + 0.15 * (1 - pan_n)
    usable = (shake_n < 0.5) & (sharp_n > 0.3) & (expo > 0.35) & (pan_n < 0.8)

    audio = read_audio_db(proxy)
    if len(audio) < n:
        audio = np.pad(audio, (0, n - len(audio)), constant_values=-90) if len(audio) else np.full(n, -90.0)
    audio = audio[:n]
    a_med = float(np.median(audio))

    # ---- chia doan theo noi dung (cat canh / lia sang chu the khac)
    segs, a = [], 0
    ref = hists[0]
    for i in range(1, n):
        drift = cv2.compareHist(ref, hists[i], cv2.HISTCMP_BHATTACHARYYA)
        if (cut[i] > 0.45 or drift > 0.55) and i - a >= 2 * FPS:
            segs.append((a, i)); a = i; ref = hists[i]
    segs.append((a, n))

    # ---- tim doan dung duoc trong moi segment
    cands = []
    min_len = int(1.5 * FPS)
    for si, (a, b) in enumerate(segs):
        runs, s = [], None
        u = usable[a:b].copy()
        # lap lo hong 1 khung
        for j in range(1, len(u) - 1):
            if not u[j] and u[j - 1] and u[j + 1]:
                u[j] = True
        for j, ok in enumerate(list(u) + [False]):
            if ok and s is None:
                s = j
            elif not ok and s is not None:
                if j - s >= min_len:
                    runs.append((a + s, a + j))
                s = None
        if not runs:
            # khong co doan dat: van ghi lai 1 candidate bi loai de Claude biet
            j = a + int(np.argmax(q[a:b]))
            r0, r1 = max(a, j - FPS), min(b, j + FPS)
            reason = ("rung" if shake_n[a:b].mean() > 0.5 else "mo" if sharp_n[a:b].mean() < 0.3
                      else "phoi sang" if expo[a:b].mean() < 0.35 else "lia nhanh")
            cands.append(_cand(clip, si, r0, r1, a, b, q, shake_n, sharp_n, expo, pan_n, audio, a_med,
                               keep_frames, frames_dir, reject=reason))
            continue
        runs.sort(key=lambda r: -(q[r[0]:r[1]].sum()))
        taken = []
        for r0, r1 in runs[:3]:
            if taken and (r1 - r0) < 2 * FPS:
                continue
            # cat toi da 12s quanh vung chat luong cao nhat
            mx = 12 * FPS
            if r1 - r0 > mx:
                cs = np.convolve(q[r0:r1], np.ones(mx), "valid")
                o = int(np.argmax(cs)); r0, r1 = r0 + o, r0 + o + mx
            taken.append((r0, r1))
        for r0, r1 in taken:
            cands.append(_cand(clip, si, r0, r1, a, b, q, shake_n, sharp_n, expo, pan_n, audio, a_med,
                               keep_frames, frames_dir))

    # nhan xet dau clip rung
    head = int(min(n, 3 * FPS))
    metrics = {
        "shaky_head": bool(shake_n[:head].mean() > 0.45 and shake_n[head:].mean() < shake_n[:head].mean()),
        "mean_quality": round(float(q.mean()), 3), "segments": len(segs),
        "quality_series": [round(float(x), 2) for x in q[::FPS]],   # 1 gia tri / giay
        "shake_series": [round(float(x), 2) for x in shake_n[::FPS]],
        "audio_series": [round(float(x), 1) for x in audio[::FPS]],
    }
    return {"metrics": metrics, "candidates": cands}


def _cand(clip, si, r0, r1, a, b, q, shake_n, sharp_n, expo, pan_n, audio, a_med, frames, fdir, reject=None):
    lid = f"{clip['id']}_{si}_{r0}"
    pics = []
    for k, idx in enumerate((r0, (r0 + r1) // 2, max(r0, r1 - 1))):
        fn = f"{lid}_{k}.jpg"
        cv2.imwrite(os.path.join(fdir, fn), frames[idx], [cv2.IMWRITE_JPEG_QUALITY, 82])
        pics.append(fn)
    dur = (r1 - r0) / FPS
    mq = float(q[r0:r1].mean())
    score = mq * (0.85 + 0.15 * min(1.0, dur / 4.0))
    ad = audio[r0:r1]
    return {
        "lid": lid, "clip": clip["id"], "seg": si,
        "in": round(r0 / FPS, 2), "out": round(r1 / FPS, 2),
        "seg_in": round(a / FPS, 2), "seg_out": round(b / FPS, 2),
        "time": clip["start"] + r0 / FPS,
        "quality": round(mq, 3), "score": round(score if not reject else score * 0.3, 3),
        "shake": round(float(shake_n[r0:r1].mean()), 2), "sharp": round(float(sharp_n[r0:r1].mean()), 2),
        "exposure": round(float(expo[r0:r1].mean()), 2), "pan": round(float(pan_n[r0:r1].mean()), 2),
        "audio_db": round(float(ad.mean()), 1) if len(ad) else -90,
        "loud": bool(len(ad) and ad.max() > a_med + 12),
        "frames": pics, "sig": _signature(frames[(r0 + r1) // 2]).tolist(),
        "status": "reject" if reject else "pick", "reason": reject or "", "dup_of": None,
        "label": "", "note": "",
    }


# ------------------------------------------------------------------ gom nhom
def cluster(cands, sim=0.90, window=15 * 60):
    """Union-find: canh giong nhau (chu ky anh) quay gan nhau ve thoi gian -> 1 nhom; giu canh diem cao nhat."""
    n = len(cands)
    par = list(range(n))

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    order = sorted(range(n), key=lambda i: cands[i]["time"])
    S = np.array([cands[i]["sig"] for i in range(n)], np.float32) if n else np.zeros((0, 1))
    for ii, i in enumerate(order):
        for j in order[ii + 1:]:
            if cands[j]["time"] - cands[i]["time"] > window:
                break
            if float(S[i] @ S[j]) >= sim:
                par[f(i)] = f(j)
    groups = {}
    for i in range(n):
        groups.setdefault(f(i), []).append(i)
    gid = 0
    for members in sorted(groups.values(), key=lambda m: min(cands[i]["time"] for i in m)):
        gid += 1
        ok = [i for i in members if cands[i]["status"] != "reject"]
        best = max(ok, key=lambda i: cands[i]["score"]) if ok else None
        for i in members:
            c = cands[i]
            c["group"] = gid
            c["group_size"] = len(members)
            if c["status"] == "reject":
                continue
            if i == best:
                c["status"], c["dup_of"] = "pick", None
            else:
                c["status"], c["dup_of"] = "dup", None  # gan id sau khi danh so
                c["_best"] = best
    return cands


def finalize(cands):
    """cluster + danh so + gan dup_of."""
    cluster(cands)
    lids = [c["lid"] for c in cands]
    cands.sort(key=lambda c: c["time"])
    lid2id = {}
    for k, c in enumerate(cands, 1):
        c["id"] = f"C{k:03d}"
        lid2id[c["lid"]] = c["id"]
    for c in cands:
        if "_best" in c:
            c["dup_of"] = lid2id[lids[c.pop("_best")]]
    return cands


# ------------------------------------------------------------------ contact sheet
def _font(size):
    from PIL import ImageFont
    f = config.find_font(bold=False)
    if os.path.exists(f):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def contact_sheets(cands, clips, frames_dir, out_dir, per_sheet=24, cols=3):
    """Moi o: 3 khung (dau/giua/cuoi) + nhan id, gio, thoi luong, diem, trang thai."""
    from PIL import Image, ImageDraw
    for f in os.listdir(out_dir):
        if f.startswith("sheet_"):
            os.remove(os.path.join(out_dir, f))
    tw, th = 200, 113
    lab = 46
    cw, ch = tw * 3 + 12, th + lab + 10
    font, small = _font(17), _font(14)
    col = {"pick": (46, 160, 67), "dup": (210, 160, 20), "reject": (200, 50, 50), "keep": (46, 160, 67)}
    cmap = {c["id"]: c for c in clips} if isinstance(clips, list) else clips
    paths = []
    for si in range(0, len(cands), per_sheet):
        chunk = cands[si:si + per_sheet]
        rows = math.ceil(len(chunk) / cols)
        img = Image.new("RGB", (cols * cw, rows * ch), (18, 18, 20))
        d = ImageDraw.Draw(img)
        for k, c in enumerate(chunk):
            x, y = (k % cols) * cw, (k // cols) * ch
            st = c.get("status", "pick")
            d.rectangle([x + 2, y + 2, x + cw - 3, y + ch - 3], outline=col.get(st, (120, 120, 120)), width=3)
            for j, fn in enumerate(c["frames"]):
                try:
                    im = Image.open(os.path.join(frames_dir, fn)).convert("RGB")
                    im.thumbnail((tw, th))
                    img.paste(im, (x + 6 + j * tw, y + 6 + (th - im.height) // 2))
                except OSError:
                    pass
            hh = time.strftime("%H:%M:%S", time.localtime(c["time"]))
            cl = cmap.get(c["clip"], {})
            tag = {"pick": "CHON", "dup": f"TRUNG~{c.get('dup_of')}", "reject": f"LOAI:{c.get('reason')}"}.get(st, st)
            d.text((x + 8, y + th + 9), f"{c['id']}  {hh}  {c['out'] - c['in']:.1f}s  q{c['quality']:.2f}",
                   fill=(255, 255, 255), font=font)
            d.text((x + 8, y + th + 28), f"{tag}  |  {cl.get('name', '')[:22]}  {'LOUD' if c.get('loud') else ''}",
                   fill=col.get(st, (200, 200, 200)), font=small)
        p = os.path.join(out_dir, f"sheet_{si // per_sheet + 1:02d}.jpg")
        img.save(p, quality=85)
        paths.append(p)
    return paths
