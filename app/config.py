# -*- coding: utf-8 -*-
"""Duong dan va hang so dung chung cho Quick Delog (Windows + macOS)."""
import os, glob, shutil, subprocess, sys

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"
NO_WIN = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WIN else {}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Tren macOS chay tu .app bundle (/Applications/Quick Delog.app) -> luu du lieu o ~/Movies/Quick Delog
DATA_DIR = os.environ.get("QUICKDELOG_DATA") or (
    os.path.expanduser("~/Movies/Quick Delog") if (IS_MAC and ".app/" in ROOT) else ROOT
)
PROJECTS = os.path.join(DATA_DIR, "projects")
ASSETS = os.path.join(ROOT, "assets")
BUILTIN_LUTS = os.path.join(ASSETS, "builtin_luts")  # LUT Rec.709 cai san kem app
USER_LUTS = os.path.join(DATA_DIR, "luts")          # bo them LUT .cube cua ban vao day


def _find_bin(name):
    exe = name + (".exe" if IS_WIN else "")
    for d in (os.path.join(ROOT, "ffmpeg"), os.path.join(DATA_DIR, ".runtime", "ffmpeg")):
        p = os.path.join(d, exe)
        if os.path.exists(p):
            return p
    found = shutil.which(name)
    if found:
        return found
    if IS_MAC:
        for d in ("/opt/homebrew/bin", "/usr/local/bin"):
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    return name


FFMPEG = _find_bin("ffmpeg")
FFPROBE = _find_bin("ffprobe")

if IS_MAC:
    LOCAL = os.path.expanduser("~/Movies")
    CAPCUT_USER = os.path.join(LOCAL, "CapCut", "User Data")
else:
    LOCAL = os.environ.get("LOCALAPPDATA", "")
    CAPCUT_USER = os.path.join(LOCAL, "CapCut", "User Data")

CAPCUT_DRAFTS = os.path.join(CAPCUT_USER, "Projects", "com.lveditor.draft")
CAPCUT_LUTS = os.path.join(CAPCUT_USER, "Resources", "Lut")

VIDEO_EXT = {".mp4", ".mov", ".mxf", ".m4v", ".mts", ".avi", ".mkv", ".lrf"}
VIDEO_EXT.discard(".lrf")  # file preview DJI, khong phai footage
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}

# Phan tich
ANALYZE_FPS = 4          # khung/giay khi phan tich proxy
ANALYZE_W = 256          # do rong khung phan tich
PROXY_H = 540            # chieu cao proxy (giu ti le)
PROXY_CAP_GB = 30        # tong proxy vuot muc nay -> tu xoa proxy cu nhat (tao lai duoc)

# Mix theo thoi quen recap (memory: nhac 0.70 / duck 0.17 / giong ~1.5)
MUSIC_VOL = 0.70
MUSIC_DUCK = 0.17
VOICE_GAIN = 1.5


def capcut_app_dir():
    """Thu muc ung dung CapCut moi nhat (Windows: Apps/<ver>, macOS: /Applications/CapCut.app/Contents)."""
    if IS_MAC:
        for p in ("/Applications/CapCut.app/Contents", os.path.expanduser("~/Applications/CapCut.app/Contents")):
            if os.path.isdir(os.path.join(p, "Resources")):
                return p
        return None
    vers = glob.glob(os.path.join(LOCAL, "CapCut", "Apps", "*", "Resources"))
    if not vers:
        return None
    def key(p):
        v = os.path.basename(os.path.dirname(p))
        try:
            return tuple(int(x) for x in v.split("."))
        except ValueError:
            return (0,)
    return os.path.dirname(max(vers, key=key))


def find_font(bold=True):
    """Tim font co san tren he thong (Windows / macOS)."""
    if IS_MAC:
        cands = (
            "/Library/Fonts/Montserrat-ExtraBold.ttf",
            "/Library/Fonts/Montserrat-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ) if bold else (
            "/Library/Fonts/Montserrat-SemiBold.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        )
    else:
        cands = (
            "C:/Windows/Fonts/Montserrat-ExtraBold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ) if bold else (
            "C:/Windows/Fonts/Montserrat-SemiBold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/arial.ttf",
        )
    for f in cands:
        if os.path.exists(f):
            return f
    return cands[-1]


def _ffmpeg_encoders():
    try:
        return subprocess.run([FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True, **NO_WIN).stdout
    except Exception:
        return ""


def hw_accel():
    """Tra ve 'nvenc' (Windows GPU), 'videotoolbox' (macOS Apple Silicon/Intel), hoac 'cpu'."""
    out = _ffmpeg_encoders()
    if IS_MAC and "h264_videotoolbox" in out:
        return "videotoolbox"
    if "h264_nvenc" in out:
        return "nvenc"
    return "cpu"


_GPU_NAME = None


def gpu_name():
    """Ten Card GPU that cua may (VD: 'NVIDIA GeForce RTX 3060', 'Apple M3 Pro') hoac '' neu dung CPU."""
    global _GPU_NAME
    if _GPU_NAME is not None:
        return _GPU_NAME
    acc = hw_accel()
    name = ""
    if acc == "nvenc":
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                               capture_output=True, text=True, timeout=3, **NO_WIN)
            if r.returncode == 0 and r.stdout.strip():
                name = r.stdout.strip().splitlines()[0].strip()
        except Exception:
            pass
        name = name or "NVIDIA NVENC"
    elif acc == "videotoolbox":
        try:
            r = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                               capture_output=True, text=True, timeout=3)
            if r.returncode == 0 and r.stdout.strip():
                name = r.stdout.strip()
        except Exception:
            pass
        name = name or "Apple VideoToolbox"
    _GPU_NAME = name
    return _GPU_NAME


def nvenc_ok():
    return hw_accel() != "cpu"


APP_NAME = "Quick Delog"
APP_VERSION = "0.9.4"
APP_VERSION_LABEL = "Ver Beta"
APP_AUTHOR = "Media Thái Bình"
GITHUB_REPO = "binhbatai/quick-delog"
