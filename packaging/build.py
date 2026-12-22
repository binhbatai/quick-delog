# -*- coding: utf-8 -*-
"""Dong goi Quick Delog thanh 1 file Setup.exe (kem Python + ffmpeg).
Chay:  .venv\\Scripts\\python.exe packaging\\build.py
Ket qua: packaging\\dist\\QuickDelog_Setup_VerBeta.exe"""
import glob, os, shutil, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.join(HERE, "build")
STAGE = os.path.join(BUILD, "QuickDelog")
DIST = os.path.join(HERE, "dist")
OUT = os.path.join(DIST, "QuickDelog_Setup_VerBeta.exe")
NET = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319"
CSC = os.path.join(NET, "csc.exe")
DEPS = ["fastapi", "uvicorn[standard]", "opencv-python-headless", "numpy", "pillow", "anthropic"]
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc")


def step(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def uv_python():
    base = os.path.join(os.environ.get("APPDATA", ""), "uv", "python")
    c = sorted(d for d in glob.glob(os.path.join(base, "cpython-3.11.*-windows-x86_64-none")) if os.path.isdir(d))
    if c:
        return c[-1]
    r = subprocess.run(["uv", "python", "find", "--managed-python", "--no-project", "3.11"], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip() and os.path.exists(r.stdout.strip()):
        return os.path.dirname(os.path.abspath(r.stdout.strip()))
    sys.exit("Khong thay Python 3.11 cua uv (uv python install 3.11)")


def make_icon():
    from PIL import Image
    ico = os.path.join(BUILD, "quickdelog.ico")
    pre = os.path.join(HERE, "logo1024.png")
    if os.path.exists(pre):
        Image.open(pre).convert("RGBA").save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        return ico
    png = os.path.join(BUILD, "logo256.png")
    html = os.path.join(BUILD, "icon.html")
    svg = os.path.join(ROOT, "app", "static", "logo.svg").replace("\\", "/")
    open(html, "w").write(f'<html><body style="margin:0;background:transparent"><img src="file:///{svg}" width="256" height="256"></body></html>')
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}",
                    "--user-data-dir=" + os.path.join(BUILD, "edgeprof"),
                    "--window-size=256,256", "--default-background-color=00000000", "file:///" + html.replace("\\", "/")],
                   check=True, capture_output=True, timeout=60)
    for _ in range(60):  # Edge ghi file hoi tre
        if os.path.exists(png) and os.path.getsize(png) > 1000:
            break
        time.sleep(0.5)
    time.sleep(1)
    Image.open(png).convert("RGBA").save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return ico


def csc(src, out, ico, extra=()):
    refs = ["System.dll", "System.Core.dll", "System.Drawing.dll", "System.Windows.Forms.dll",
            "System.IO.Compression.dll", "System.IO.Compression.FileSystem.dll"]
    cmd = [CSC, "/nologo", "/target:winexe", "/optimize+", "/platform:anycpu", "/codepage:65001",
           f"/win32icon:{ico}", f"/out:{out}"] + [f"/r:{os.path.join(NET, r)}" for r in refs] + list(extra) + [src]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)


UNINSTALL = r'''@echo off
chcp 65001 >nul
title Go cai dat Quick Delog
echo Go cai dat Quick Delog khoi %~dp0
choice /M "Tiep tuc"
if errorlevel 2 exit /b
powershell -NoProfile -Command "try{Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8787/api/quit -Body '{}' -ContentType 'application/json' -TimeoutSec 3 | Out-Null}catch{}"
timeout /t 2 /nobreak >nul
del "%USERPROFILE%\Desktop\Quick Delog.lnk" 2>nul
rmdir /s /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Quick Delog" 2>nul
cd /d "%~dp0.."
rmdir /s /q "%~dp0app" "%~dp0python" "%~dp0ffmpeg" "%~dp0assets" "%~dp0skill" 2>nul
del "%~dp0Quick Delog.exe" 2>nul
echo.
echo Da go app. Thu muc projects (proxy, du an) va app_settings.json van giu lai tai %~dp0
echo Neu khong can nua, hay tu xoa thu muc do.
pause
(goto) 2>nul & del "%~f0"
'''

README = """Quick Delog — Ver Beta
BY MEDIA THÁI BÌNH

Mở app: bấm đúp "Quick Delog" ngoài Desktop (hoặc Quick Delog.exe trong thư mục này).
App chạy trong trình duyệt tại http://127.0.0.1:8787 — tắt bằng Cài đặt → Tắt Quick Delog.

Thư mục:
  projects\\   dự án, proxy, file xuất (có thể rất lớn)
  luts\\       bỏ thêm LUT .cube riêng vào đây
  logs\\       nhật ký khi có lỗi
Gỡ app: Start Menu → Quick Delog → Gỡ cài đặt Quick Delog.
"""


def main():
    os.makedirs(BUILD, exist_ok=True)
    for x in os.listdir(BUILD):  # don thu muc build (khong xoa chinh no)
        p = os.path.join(BUILD, x)
        shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    os.makedirs(STAGE)
    os.makedirs(DIST, exist_ok=True)

    step("Chep code app")
    shutil.copytree(os.path.join(ROOT, "app"), os.path.join(STAGE, "app"), ignore=SKIP)
    for d in ("assets", "skill"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(STAGE, d), ignore=SKIP)
    os.makedirs(os.path.join(STAGE, "luts"))
    open(os.path.join(STAGE, "luts", "README.txt"), "w", encoding="utf-8").write("Bỏ file LUT .cube riêng vào đây.\n")
    open(os.path.join(STAGE, "README.txt"), "w", encoding="utf-8").write(README)
    open(os.path.join(STAGE, "Go cai dat.bat"), "w", encoding="utf-8").write(UNINSTALL.replace("\n", "\r\n"))

    step("Chep Python 3.11")
    py = os.path.join(STAGE, "python")
    shutil.copytree(uv_python(), py, ignore=shutil.ignore_patterns("__pycache__", "test", "idle_test", "idlelib", "ensurepip"))
    for f in glob.glob(os.path.join(py, "Lib", "EXTERNALLY-MANAGED")):
        os.remove(f)
    step("Cai thu vien: " + ", ".join(DEPS))
    subprocess.run(["uv", "pip", "install", "--python", os.path.join(py, "python.exe"), "--link-mode=copy",
                    "--no-progress", "--compile-bytecode"] + DEPS, check=True)

    step("Chep ffmpeg")
    ff_dir = os.environ.get("FFMPEG_DIR")
    if not ff_dir or not os.path.exists(os.path.join(ff_dir, "ffmpeg.exe")):
        ff = shutil.which("ffmpeg")
        if not ff:
            sys.exit("Khong tim thay ffmpeg.exe")
        ff_dir = os.path.dirname(ff)
    os.makedirs(os.path.join(STAGE, "ffmpeg"))
    for exe in ("ffmpeg.exe", "ffprobe.exe"):
        shutil.copy2(os.path.join(ff_dir, exe), os.path.join(STAGE, "ffmpeg", exe))
    lic = os.path.join(os.path.dirname(ff_dir), "LICENSE")
    if os.path.exists(lic):
        shutil.copy2(lic, os.path.join(STAGE, "ffmpeg", "LICENSE.txt"))

    step("Icon + Quick Delog.exe")
    ico = make_icon()
    csc(os.path.join(HERE, "launcher.cs"), os.path.join(STAGE, "Quick Delog.exe"), ico)

    step("Nen goi cai dat")
    payload = os.path.join(BUILD, "payload.zip")
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for dp, dn, fn in os.walk(STAGE):
            for f in fn:
                full = os.path.join(dp, f)
                z.write(full, os.path.relpath(full, STAGE).replace("\\", "/"))
    step("Bien dich Setup.exe")
    csc(os.path.join(HERE, "setup.cs"), OUT, ico, [f"/resource:{payload},payload.zip"])
    mb = os.path.getsize(OUT) / 1e6
    step(f"XONG: {OUT} ({mb:.0f} MB)")


if __name__ == "__main__":
    main()
