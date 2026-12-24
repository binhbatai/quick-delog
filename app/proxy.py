# -*- coding: utf-8 -*-
"""Tao proxy 540p bang NVENC (fallback libx264), co the 'nuong' LUT de xem dung mau."""
import os, subprocess
from . import config, color

_HW = None
_ON_PROC = None
_OFF_PROC = None
_IS_CANCEL = None


class JobCancelled(RuntimeError):
    pass


def set_hooks(on_proc, off_proc, is_cancel):
    global _ON_PROC, _OFF_PROC, _IS_CANCEL
    _ON_PROC, _OFF_PROC, _IS_CANCEL = on_proc, off_proc, is_cancel


def hw():
    global _HW
    if _HW is None:
        _HW = config.hw_accel()
    return _HW


def nvenc():
    return hw() != "cpu"


def run_ffmpeg(args, duration, on_progress=None):
    """Chay ffmpeg voi -progress, goi on_progress(0..1). Ho tro huy ngang."""
    if _IS_CANCEL and _IS_CANCEL():
        raise JobCancelled("Đã dừng theo yêu cầu.")
    cmd = [config.FFMPEG, "-hide_banner", "-v", "error", "-y", "-progress", "pipe:1", "-nostats"] + args
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="replace", **config.NO_WIN)
    if _ON_PROC:
        _ON_PROC(p)
    try:
        for line in p.stdout:
            if _IS_CANCEL and _IS_CANCEL():
                p.kill()
                raise JobCancelled("Đã dừng theo yêu cầu.")
            if line.startswith("out_time_us=") and duration and on_progress:
                try:
                    on_progress(min(1.0, int(line.split("=")[1]) / 1e6 / duration))
                except ValueError:
                    pass
        err = p.stderr.read()
        p.wait()
        if _IS_CANCEL and _IS_CANCEL():
            raise JobCancelled("Đã dừng theo yêu cầu.")
        if p.returncode != 0:
            raise RuntimeError(err.strip()[-800:])
    finally:
        if _OFF_PROC:
            _OFF_PROC(p)


def enforce_cap(keep_project=None, cap_gb=None):
    """Tong proxy (moi su kien) > cap -> xoa proxy cu nhat, uu tien su kien khac truoc.
    Khong dung toi proxy cua su kien dang lam. Tra ve (so file xoa, GB giai phong, GB con lai)."""
    import glob
    cap = (cap_gb or config.PROXY_CAP_GB) * 1024 ** 3
    files = []
    for f in glob.glob(os.path.join(config.PROJECTS, "*", "proxies", "*.mp4")):
        try:
            st = os.stat(f)
        except OSError:
            continue
        proj = os.path.basename(os.path.dirname(os.path.dirname(f)))
        files.append((proj == keep_project, st.st_mtime, st.st_size, f))
    total = sum(x[2] for x in files)
    freed, n = 0, 0
    for is_cur, _, size, f in sorted(files):       # su kien khac truoc, cu nhat truoc
        if total <= cap or is_cur:
            break
        try:
            os.remove(f)
            total -= size; freed += size; n += 1
        except OSError:
            pass
    return n, freed / 1024 ** 3, total / 1024 ** 3


def make_proxy(clip, out_path, lut=None, on_progress=None):
    # thu nho TRUOC roi moi xoay & ap LUT: nhanh ~2.5 lan so voi xu ly tren khung 4K; proxy toi da 30p
    long_side = int(round(config.PROXY_H * 16 / 9 / 2) * 2)  # 960px canh dai -> 960x540 hoac 540x960
    vf = [f"scale={long_side}:{long_side}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=bicubic"]
    rf = color.ff_rot_filter(clip.get("user_rot"))
    if rf:
        vf.append(rf)
    if lut:
        vf.append(color.ff_lut_filter(lut))
    if (clip.get("fps") or 30) > 31:
        vf.append("fps=30000/1001" if abs(clip["fps"] - 59.94) < 0.1 else "fps=30")
    vf.append("format=yuv420p")
    acc = hw()
    if acc == "nvenc":
        venc = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "26", "-b:v", "0"]
    elif acc == "videotoolbox":
        venc = ["-c:v", "h264_videotoolbox", "-q:v", "65", "-allow_sw", "1"]
    else:
        venc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "24"]
    af_args = []
    af = color.ff_audio_fill_filter(clip.get("audio_fill"))
    if af and clip.get("has_audio", True):
        af_args = ["-af", af]
    part = out_path + ".part.mp4"
    args = ["-i", clip["path"], "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(vf),
            *venc, "-g", "15", *af_args, "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-movflags", "+faststart",
            part]
    try:
        run_ffmpeg(args, clip["duration"], on_progress)
        os.replace(part, out_path)
    except Exception:
        if os.path.exists(part):
            try:
                os.remove(part)
            except OSError:
                pass
        raise
    return out_path
