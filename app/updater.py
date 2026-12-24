# -*- coding: utf-8 -*-
"""Tu dong kiem tra va cap nhat Quick Delog tu GitHub Releases.
Ho tro 2 kieu:
  1. Cap nhat nhanh (quickdelog-patch.zip ~100KB): tai ve, sao luu app/, giai nen de, tu khoi dong lai.
  2. Bo cai day du (.exe cho Windows, arm64.dmg / x86_64.dmg cho macOS): tai ve va mo bo cai.
Khong bao gio dong vao thu muc projects/, luts/ hay app_settings.json."""
import json, os, platform, re, shutil, subprocess, sys, threading, time, urllib.error, urllib.request, zipfile
from . import config, jobs

STATE = {"running": False, "progress": 0.0, "msg": "", "error": "", "done": False,
         "kind": "", "version": "", "path": "", "restart": False}
_lock = threading.Lock()


def parse_ver(s):
    nums = [int(x) for x in re.findall(r"\d+", str(s or ""))]
    return tuple(nums[:4]) if nums else (0,)


def current_target():
    if config.IS_WIN:
        return "windows"
    if config.IS_MAC:
        arch = platform.machine().lower()
        return "macos_arm64" if arch in ("arm64", "aarch64") else "macos_x86_64"
    return "linux"


def _match_installer(assets, target):
    for a in assets:
        name = (a.get("name") or "").lower()
        if target == "windows" and name.endswith(".exe"):
            return a
        if target == "macos_arm64" and name.endswith(".dmg") and ("arm64" in name or "applesilicon" in name):
            return a
        if target == "macos_x86_64" and name.endswith(".dmg") and ("x86_64" in name or "intel" in name or "amd64" in name):
            return a
    if target in ("macos_arm64", "macos_x86_64"):
        for a in assets:
            name = (a.get("name") or "").lower()
            if name.endswith(".zip") and "macos" in name:
                return a
    return None


def _asset_info(a):
    if not a:
        return None
    return {"name": a.get("name", ""), "size": int(a.get("size") or 0),
            "url": a.get("browser_download_url", "")}


def check_update():
    repo = config.GITHUB_REPO
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"QuickDelog/{config.APP_VERSION}",
    })
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            rel = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"ok": True, "current": config.APP_VERSION, "latest": config.APP_VERSION,
                    "has_update": False, "no_release": True,
                    "url": f"https://github.com/{repo}/releases",
                    "msg": "Chưa có bản phát hành (Release) nào trên GitHub."}
        return {"ok": False, "msg": f"Lỗi GitHub API (HTTP {e.code}). Thử lại sau."}
    except Exception as e:
        return {"ok": False, "msg": f"Không kết nối được GitHub: {e}"}

    tag = rel.get("tag_name") or ""
    latest = tag.lstrip("vV") or config.APP_VERSION
    notes = (rel.get("body") or "").strip()
    assets = rel.get("assets") or []
    target = current_target()

    patch = next((a for a in assets if (a.get("name") or "").lower() == "quickdelog-patch.zip"), None)
    inst = _match_installer(assets, target)
    force_full = "[FULL_INSTALLER]" in notes.upper()
    has_update = parse_ver(latest) > parse_ver(config.APP_VERSION)
    can_hot = bool(patch) and not force_full and os.access(config.ROOT, os.W_OK)

    return {
        "ok": True,
        "repo": repo,
        "current": config.APP_VERSION,
        "latest": latest,
        "tag": tag,
        "name": rel.get("name") or tag,
        "notes": notes.replace("[FULL_INSTALLER]", "").strip(),
        "published_at": rel.get("published_at") or "",
        "url": rel.get("html_url") or f"https://github.com/{repo}/releases",
        "has_update": has_update,
        "target": target,
        "can_hot_update": can_hot,
        "patch_asset": _asset_info(patch),
        "installer_asset": _asset_info(inst),
    }


def _download(url, dest, on_progress=None):
    req = urllib.request.Request(url, headers={"User-Agent": f"QuickDelog/{config.APP_VERSION}"})
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)
            got += len(chunk)
            if total > 0 and on_progress:
                on_progress(min(1.0, got / total))
    os.replace(tmp, dest)
    return dest


def _safe_extract(zip_path, dest_dir):
    with zipfile.ZipFile(zip_path, "r") as z:
        for m in z.infolist():
            norm = os.path.normpath(m.filename)
            if norm.startswith("..") or os.path.isabs(norm):
                raise RuntimeError(f"Gói cập nhật không hợp lệ: {m.filename}")
        z.extractall(dest_dir)


def _prune_backups(upd_dir, keep=2):
    bks = sorted(
        (os.path.join(upd_dir, d) for d in os.listdir(upd_dir) if d.startswith("backup_")),
        key=lambda p: os.path.getmtime(p),
        reverse=True,
    )
    for old in bks[keep:]:
        shutil.rmtree(old, ignore_errors=True)


def _schedule_restart():
    """Khoi dong lai server Quick Delog sau 1.2s roi tat tien trinh cu."""
    port = os.environ.get("QUICKDELOG_PORT", "8787")
    launch_py = os.path.join(config.ROOT, "app", "launch.py")
    if os.path.basename(sys.argv[0]).lower() == "launch.py":
        cmd = [sys.executable, "-X", "utf8", launch_py]
    else:
        cmd = [sys.executable, "-X", "utf8", "-m", "uvicorn", "app.server:app",
               "--host", "127.0.0.1", "--port", str(port)]
    helper = (
        "import os, subprocess, sys, time\n"
        "time.sleep(1.2)\n"
        f"cmd = {cmd!r}\n"
        f"cwd = {config.ROOT!r}\n"
        "kw = {'creationflags': 0x08000000} if sys.platform == 'win32' else {'start_new_session': True}\n"
        "subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)\n"
    )
    kw = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if config.IS_WIN else {"start_new_session": True}
    subprocess.Popen([sys.executable, "-c", helper], cwd=config.ROOT, **kw)
    threading.Timer(0.4, os._exit, [0]).start()


def _run_update(mode="auto"):
    try:
        STATE.update(progress=0.05, msg="Đang kiểm tra bản phát hành mới…")
        info = check_update()
        if not info.get("ok"):
            raise RuntimeError(info.get("msg") or "Không kiểm tra được bản cập nhật.")
        if info.get("no_release"):
            raise RuntimeError("Chưa có bản phát hành nào trên GitHub.")

        upd_dir = os.path.join(config.DATA_DIR, "updates")
        os.makedirs(upd_dir, exist_ok=True)
        use_patch = (mode == "patch") or (mode == "auto" and info.get("can_hot_update"))

        if use_patch and info.get("patch_asset"):
            asset = info["patch_asset"]
            zpath = os.path.join(upd_dir, f"patch_{info['latest']}.zip")
            STATE.update(msg=f"Đang tải bản cập nhật {info['tag']} ({asset['name']})…")
            _download(asset["url"], zpath, lambda p: STATE.__setitem__("progress", 0.1 + 0.65 * p))

            STATE.update(progress=0.8, msg="Đang giải nén và sao lưu bản cũ…")
            stage = os.path.join(upd_dir, "stage")
            shutil.rmtree(stage, ignore_errors=True)
            os.makedirs(stage, exist_ok=True)
            _safe_extract(zpath, stage)

            src_root = stage
            if not os.path.exists(os.path.join(src_root, "app", "server.py")):
                subs = [os.path.join(stage, x) for x in os.listdir(stage) if os.path.isdir(os.path.join(stage, x))]
                if len(subs) == 1 and os.path.exists(os.path.join(subs[0], "app", "server.py")):
                    src_root = subs[0]
                else:
                    raise RuntimeError("Gói patch không chứa mã nguồn app/server.py hợp lệ.")

            bk = os.path.join(upd_dir, f"backup_{config.APP_VERSION}_{time.strftime('%Y%m%d-%H%M%S')}")
            os.makedirs(bk, exist_ok=True)
            for folder in ("app", "assets", "skill"):
                cur_d = os.path.join(config.ROOT, folder)
                if os.path.isdir(cur_d):
                    shutil.copytree(cur_d, os.path.join(bk, folder),
                                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

            STATE.update(progress=0.9, msg="Đang cập nhật tệp chương trình…")
            for folder in ("app", "assets", "skill"):
                new_d = os.path.join(src_root, folder)
                if os.path.isdir(new_d):
                    shutil.copytree(new_d, os.path.join(config.ROOT, folder), dirs_exist_ok=True)
            shutil.rmtree(stage, ignore_errors=True)
            _prune_backups(upd_dir)

            STATE.update(progress=1.0, done=True, kind="patch", version=info["latest"], restart=True,
                         msg=f"Đã cập nhật lên {info['tag']} — đang khởi động lại Quick Delog…")
            threading.Timer(0.8, _schedule_restart).start()
            return

        inst = info.get("installer_asset")
        if not inst:
            raise RuntimeError(f"Bản phát hành {info['tag']} chưa có bộ cài cho máy này ({info['target']}). "
                               f"Hãy tải trực tiếp tại {info['url']}")
        dest = os.path.join(upd_dir, inst["name"])
        STATE.update(msg=f"Đang tải bộ cài {inst['name']}…")
        _download(inst["url"], dest, lambda p: STATE.__setitem__("progress", 0.05 + 0.9 * p))
        STATE.update(progress=0.98, msg=f"Đang mở bộ cài {inst['name']}…")
        if config.IS_WIN:
            os.startfile(dest)
        elif config.IS_MAC:
            subprocess.Popen(["open", dest])
        STATE.update(progress=1.0, done=True, kind="installer", version=info["latest"], path=dest, restart=False,
                     msg=f"Đã tải và mở bộ cài {inst['name']}. Làm theo hướng dẫn để cài đè bản mới.")
    except Exception as e:
        STATE.update(error=str(e), msg=f"Lỗi cập nhật: {e}")
    finally:
        STATE["running"] = False


def start_update(mode="auto"):
    if jobs.running_any():
        raise RuntimeError("Đang có tác vụ xử lý video chạy — hãy đợi xong trước khi cập nhật.")
    with _lock:
        if STATE["running"]:
            raise RuntimeError("Đang tải bản cập nhật…")
        STATE.update(running=True, progress=0.0, msg="Đang bắt đầu cập nhật…", error="",
                     done=False, kind="", version="", path="", restart=False)
    threading.Thread(target=_run_update, args=(mode,), daemon=True).start()
    return dict(STATE)


def status():
    return dict(STATE)
