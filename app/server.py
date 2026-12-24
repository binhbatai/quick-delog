# -*- coding: utf-8 -*-
"""Quick Delog (EventCut) - may chu web cuc bo. Chay: run.bat -> http://127.0.0.1:8787"""
import hashlib, mimetypes, os, shutil, subprocess, threading, time
from fastapi import FastAPI, HTTPException, Body, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from . import appsettings, capcut, claude_api, claude_bridge, color, config, jobs, project, recap, render, updater

app = FastAPI(title="Quick Delog")


@app.middleware("http")
async def _no_cache_ui(request, call_next):
    # giao dien luon lay ban moi nhat sau khi cap nhat app
    resp = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp
STATIC = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(config.PROJECTS, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.mount("/files", StaticFiles(directory=config.PROJECTS), name="files")


def _p(name):
    try:
        return project.load(name)
    except FileNotFoundError:
        raise HTTPException(404, "Khong co du an")


def _run(name, task, **kw):
    try:
        jobs.submit(name, task, **kw)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/api/settings")
def get_settings():
    return appsettings.public()


@app.post("/api/settings")
def set_settings(body: dict = Body(...)):
    return appsettings.update(body)


@app.post("/api/settings/test")
def test_claude():
    s = appsettings.load()["claude"]
    if s.get("mode") == "api":
        return claude_api.test()
    if s.get("mode") == "code":
        cli = appsettings.claude_cli()
        return {"ok": True, "msg": f"Tìm thấy Claude Code: {cli}" if cli else
                "Không thấy lệnh claude trên máy — vẫn dùng được bằng cách copy lệnh dán vào Claude Code."}
    if s.get("mode") == "antigravity":
        cli = appsettings.agy_cli()
        app_p = appsettings.antigravity_app()
        if cli:
            return {"ok": True, "msg": f"Tìm thấy Antigravity CLI: {cli}"}
        if app_p:
            return {"ok": True, "msg": f"Tìm thấy Antigravity App: {app_p} — sẵn sàng copy lệnh dán vào Antigravity."}
        return {"ok": True, "msg": "Không thấy Antigravity cài cục bộ — vẫn dùng được bằng cách copy lệnh dán vào Antigravity."}
    return {"ok": True, "msg": "Đang tắt kết nối AI."}


@app.post("/api/p/{name}/claude/run")
def claude_run(name: str, body: dict = Body(default={})):
    return _run(name, "claude", what=body.get("task", "select"))


@app.post("/api/quit")
def quit_app():
    """Tat server (nut 'Tat Quick Delog' / bo cai dat khi cap nhat)."""
    import threading
    if jobs.running_any():
        raise HTTPException(409, "Đang có việc chạy — đợi xong hoặc dừng việc trước khi tắt.")
    threading.Timer(0.5, os._exit, [0]).start()
    return {"ok": True}


@app.get("/api/info")
def info():
    return {"app": config.APP_NAME, "version": config.APP_VERSION, "version_label": config.APP_VERSION_LABEL,
            "author": config.APP_AUTHOR, "repo": config.GITHUB_REPO,
            "nvenc": render.proxymod.nvenc(), "hw": render.proxymod.hw(), "gpu_name": config.gpu_name(),
            "platform": "macos" if config.IS_MAC else "windows",
            "capcut_luts": config.CAPCUT_LUTS, "user_luts": config.USER_LUTS,
            "projects_dir": config.PROJECTS}


@app.post("/api/antigravity/open")
def open_antigravity():
    """Mo ung dung Antigravity Desktop tren may (neu co cai)."""
    app_p = appsettings.antigravity_app()
    if not app_p:
        raise HTTPException(404, "Không tìm thấy ứng dụng Antigravity trên máy này.")
    if config.IS_MAC:
        subprocess.Popen(["open", "-a", app_p])
    else:
        subprocess.Popen([app_p], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
    return {"ok": True, "path": app_p}


@app.get("/api/update/check")
def update_check():
    return updater.check_update()


@app.post("/api/update/apply")
def update_apply(body: dict = Body(default={})):
    try:
        return updater.start_update(mode=body.get("mode", "auto"))
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@app.get("/api/update/status")
def update_status():
    return updater.status()


@app.get("/api/projects")
def projects():
    return project.list_all()


@app.post("/api/projects")
def create(body: dict = Body(...)):
    st = project.new(body.get("name", ""), body.get("sources", []))
    return {"name": st["name"]}


def _pick_macos(body):
    """Mo hop chon file/thu muc Finder tren macOS bang osascript (tranh crash tkinter trong thread)."""
    if body.get("multi_lut"):
        sc = ('set fs to choose file with prompt "Chọn file LUT (.cube)" of type {"cube"} with multiple selections allowed\n'
              'set out to ""\nrepeat with f in fs\nset out to out & (POSIX path of f) & linefeed\nend repeat\nreturn out')
        r = subprocess.run(["osascript", "-e", sc], capture_output=True, text=True)
        paths = [p.strip() for p in r.stdout.splitlines() if p.strip()] if r.returncode == 0 else []
        return {"path": "", "paths": paths}
    if body.get("multi"):
        exts = ", ".join(f'"{e.lstrip(".")}"' for e in sorted(config.VIDEO_EXT))
        sc = (f'set fs to choose file with prompt "Chọn video" of type {{{exts}}} with multiple selections allowed\n'
              'set out to ""\nrepeat with f in fs\nset out to out & (POSIX path of f) & linefeed\nend repeat\nreturn out')
        r = subprocess.run(["osascript", "-e", sc], capture_output=True, text=True)
        paths = [p.strip() for p in r.stdout.splitlines() if p.strip()] if r.returncode == 0 else []
        return {"path": "", "paths": paths}
    if body.get("file"):
        exts = []
        for _, pat in (body.get("types") or []):
            for tok in str(pat).split():
                if tok.startswith("*.") and tok != "*.*":
                    exts.append(tok[2:].lower())
        ft = f' of type {{{", ".join(chr(34) + e + chr(34) for e in exts)}}}' if exts else ""
        sc = f'POSIX path of (choose file with prompt "Chọn tập tin"{ft})'
        r = subprocess.run(["osascript", "-e", sc], capture_output=True, text=True)
        return {"path": r.stdout.strip() if r.returncode == 0 else "", "paths": []}
    r = subprocess.run(["osascript", "-e", 'POSIX path of (choose folder with prompt "Chọn thư mục")'],
                       capture_output=True, text=True)
    return {"path": r.stdout.strip().rstrip("/") if r.returncode == 0 else "", "paths": []}


@app.post("/api/pick-folder")
def pick_folder(body: dict = Body(default={})):
    """Mo hop chon thu muc/file cua he dieu hanh (Windows tkinter / macOS Finder)."""
    if config.IS_MAC:
        return _pick_macos(body)
    res = {}

    def ui():
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
        if body.get("multi_lut"):
            res["paths"] = list(filedialog.askopenfilenames(filetypes=[("LUT 3D (.cube)", "*.cube"), ("Tat ca", "*.*")]))
        elif body.get("multi"):
            vids = " ".join("*" + e for e in sorted(config.VIDEO_EXT))
            res["paths"] = list(filedialog.askopenfilenames(filetypes=[("Video", vids), ("Tat ca", "*.*")]))
        elif body.get("file"):
            ft = body.get("types") or [("Tat ca", "*.*")]
            res["path"] = filedialog.askopenfilename(filetypes=[tuple(x) for x in ft])
        else:
            res["path"] = filedialog.askdirectory()
        root.destroy()
    t = threading.Thread(target=ui); t.start(); t.join()
    return {"path": (res.get("path") or "").replace("/", "\\"),
            "paths": [x.replace("/", "\\") for x in res.get("paths", [])]}


@app.get("/api/p/{name}")
def get_project(name: str):
    st = _p(name)
    for c in st.get("clips", []):
        if not c.get("bitrate"):
            c["bitrate"] = recap.clip_bitrate(c)
    st["job"] = jobs._st(name)
    sheets = sorted(f for f in os.listdir(project.pdir(name, "sheets")) if f.startswith("sheet_")) \
        if os.path.isdir(project.pdir(name, "sheets")) else []
    st["sheets"] = sheets
    st["has_selection"] = os.path.exists(project.pdir(name, "claude", "selection.json"))
    st["has_recap_plan"] = os.path.exists(project.pdir(name, "claude", "recap_plan.json"))
    return JSONResponse(st)


@app.get("/api/p/{name}/status")
def status(name: str):
    return jobs._st(name)


@app.post("/api/p/{name}/cancel")
def cancel_job(name: str):
    return jobs.cancel(name)


@app.post("/api/p/{name}/rename")
def rename_proj(name: str, body: dict = Body(...)):
    if jobs._st(name)["running"]:
        raise HTTPException(409, "Đang có tác vụ chạy — hãy dừng trước khi đổi tên sự kiện.")
    try:
        new_name = project.rename(name, body.get("new_name", ""))
        return {"ok": True, "name": new_name}
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(400, str(e))


@app.post("/api/p/{name}/delete")
def delete_proj(name: str):
    if jobs._st(name)["running"]:
        raise HTTPException(409, "Đang có tác vụ chạy — hãy dừng trước khi xóa sự kiện.")
    try:
        project.delete(name)
        return {"ok": True}
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@app.post("/api/p/{name}/upload")
async def upload_video(name: str, request: Request, filename: str = "video.mp4"):
    """Nhan video keo-tha tu trinh duyet (streaming, khong ton RAM)."""
    _p(name)
    base = os.path.basename(filename).strip()
    ext = os.path.splitext(base)[1].lower()
    if ext not in config.VIDEO_EXT:
        raise HTTPException(400, f"Định dạng không hỗ trợ: {base}")
    udir = project.pdir(name, "uploads")
    os.makedirs(udir, exist_ok=True)
    dst = os.path.join(udir, base)
    if os.path.exists(dst):
        stem, e = os.path.splitext(base)
        i = 2
        while os.path.exists(os.path.join(udir, f"{stem}_{i}{e}")):
            i += 1
        dst = os.path.join(udir, f"{stem}_{i}{e}")
    with open(dst, "wb") as out:
        async for chunk in request.stream():
            if chunk:
                out.write(chunk)

    def fn(s):
        if dst not in s["sources"]:
            s["sources"].append(dst)
        if dst in s.get("excluded", []):
            s["excluded"].remove(dst)
    project.update(name, fn)
    return {"ok": True, "path": dst, "name": os.path.basename(dst)}


@app.post("/api/luts/upload")
async def upload_lut(request: Request, filename: str = "custom.cube"):
    """Nhan file LUT .cube keo-tha tu trinh duyet."""
    base = os.path.basename(filename).strip()
    if not base.lower().endswith(".cube"):
        raise HTTPException(400, "Chỉ nhận file LUT định dạng .cube")
    os.makedirs(config.USER_LUTS, exist_ok=True)
    dst = os.path.join(config.USER_LUTS, base)
    with open(dst, "wb") as out:
        async for chunk in request.stream():
            if chunk:
                out.write(chunk)
    return {"ok": True, "added": base, "luts": color.lut_library()}


@app.get("/api/storage")
def storage_info():
    """Thong ke dung luong proxy & renders dang chiem tren o cung."""
    proxy_bytes, proxy_count, render_bytes = 0, 0, 0
    if os.path.isdir(config.PROJECTS):
        for proj in os.listdir(config.PROJECTS):
            pdir = os.path.join(config.PROJECTS, proj)
            if not os.path.isdir(pdir):
                continue
            pr = os.path.join(pdir, "proxies")
            if os.path.isdir(pr):
                for f in os.listdir(pr):
                    fp = os.path.join(pr, f)
                    if os.path.isfile(fp):
                        proxy_bytes += os.path.getsize(fp)
                        proxy_count += 1
            rd = os.path.join(pdir, "renders")
            if os.path.isdir(rd):
                for dp, _, fns in os.walk(rd):
                    for f in fns:
                        fp = os.path.join(dp, f)
                        if os.path.isfile(fp):
                            render_bytes += os.path.getsize(fp)
    return {"proxy_mb": round(proxy_bytes / 1e6, 1), "proxy_count": proxy_count,
            "render_mb": round(render_bytes / 1e6, 1), "projects_dir": config.PROJECTS,
            "cap_gb": config.PROXY_CAP_GB}


@app.post("/api/storage/clear-proxies")
def clear_proxies():
    """Xoa toan bo file proxy tam (khong anh huong file goc hay du an; co the tao lai bat ky luc nao)."""
    if jobs.running_any():
        raise HTTPException(409, "Đang có tác vụ chạy — đợi xong hoặc bấm Dừng trước khi dọn proxy.")
    removed, freed = 0, 0
    if os.path.isdir(config.PROJECTS):
        for proj in os.listdir(config.PROJECTS):
            pdir = os.path.join(config.PROJECTS, proj)
            pr = os.path.join(pdir, "proxies")
            if os.path.isdir(pr):
                for f in os.listdir(pr):
                    fp = os.path.join(pr, f)
                    if os.path.isfile(fp):
                        try:
                            freed += os.path.getsize(fp)
                            os.remove(fp)
                            removed += 1
                        except OSError:
                            pass
            pj = os.path.join(pdir, "project.json")
            if os.path.exists(pj):
                try:
                    def _clr(s):
                        for c in s.get("clips", []):
                            c["proxy"] = None
                            c.pop("proxy_lut", None)
                            c.pop("proxy_rot", None)
                            c.pop("proxy_afill", None)
                            if c.get("status") == "proxy":
                                c["status"] = "new"
                    project.update(proj, _clr)
                except Exception:
                    pass
    return {"ok": True, "removed": removed, "freed_mb": round(freed / 1e6, 1)}


@app.post("/api/p/{name}/sources")
def sources(name: str, body: dict = Body(...)):
    adds = [body["add"]] if body.get("add") else []
    adds += body.get("add_many") or []

    def fn(s):
        ex = s.setdefault("excluded", [])
        for a in adds:
            if a and a not in s["sources"]:
                s["sources"].append(a)
            if a in ex:
                ex.remove(a)  # them lai file da bo -> dung lai
        if body.get("remove") in s["sources"]:
            s["sources"].remove(body["remove"])
    return project.update(name, fn)["sources"]


@app.post("/api/p/{name}/clear-src")
def clear_src(name: str):
    """Xoa het nguon + clip khoi su kien (khong dong vao file goc)."""
    def fn(s):
        s.update(sources=[], clips=[], cameras={}, candidates=[], excluded=[])
        s.pop("claude_summary", None)
    project.update(name, fn)
    return {"ok": True}


@app.post("/api/p/{name}/clip")
def clip_use(name: str, body: dict = Body(...)):
    use_only = body.get("use_only")
    if use_only is not None:
        keep = set(use_only)
        def fn_only(s):
            for c in s["clips"]:
                c["use"] = c["id"] in keep
        project.update(name, fn_only)
        return {"ok": True}
    ids = set(body.get("ids") or [body["id"]])

    def fn(s):
        for c in s["clips"]:
            if c["id"] in ids:
                if "use" in body:
                    c["use"] = bool(body["use"])
                if "lut" in body:  # LUT rieng cho clip; "" / None = khong dung LUT
                    c["clip_lut"] = body["lut"] or None
                if body.get("reset_lut"):  # quay ve LUT chung cua may
                    c.pop("clip_lut", None)
                if "rot" in body:
                    c["user_rot"] = color.norm_rot(body["rot"])
                if "rot_delta" in body:
                    c["user_rot"] = color.norm_rot(color.norm_rot(c.get("user_rot")) + int(body["rot_delta"] or 0))
                if "audio_fill" in body:
                    c["audio_fill"] = color.norm_audio_fill(body["audio_fill"])
    project.update(name, fn)
    if "lut" in body or body.get("reset_lut") or "rot" in body or "rot_delta" in body:
        jobs.make_thumbs(name, force=True, ids=ids)
    return {"ok": True}


@app.post("/api/p/{name}/clips/rotate-lossless")
def rotate_lossless(name: str, body: dict = Body(...)):
    """Xuat nhanh ban xoay giu 100% chat luong goc (FFmpeg -c copy + display_rotation, khong nen lai)."""
    st = _p(name)
    ids = set(body.get("ids") or ([body["id"]] if body.get("id") else []))
    outdir = (body.get("outdir") or "").strip() or project.pdir(name, "renders")
    os.makedirs(outdir, exist_ok=True)
    clips = [c for c in st["clips"] if c["id"] in ids and color.norm_rot(c.get("user_rot"))]
    if not clips:
        raise HTTPException(400, "Chưa có clip nào đang đặt góc xoay (90° / 180° / 270°).")
    outs = []
    for cl in clips:
        rot = color.norm_rot(cl.get("user_rot"))
        # display_rotation dung nguoc chieu kim dong ho; gop them rotation goc cua file neu co
        orig_ccw = int(cl.get("rotation") or 0)
        disp_rot = (orig_ccw - rot) % 360
        if disp_rot > 180:
            disp_rot -= 360
        stem, ext = os.path.splitext(os.path.basename(cl["path"]))
        if ext.lower() not in (".mp4", ".mov", ".m4v", ".mkv"):
            ext = ".mp4"
        out = jobs._unique(os.path.join(outdir, f"{stem}_rot{rot}{ext}"))
        cmd = [config.FFMPEG, "-hide_banner", "-v", "error", "-y",
               "-display_rotation:v:0", str(disp_rot), "-i", cl["path"],
               "-map", "0", "-c", "copy", "-movflags", "+faststart", out]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **config.NO_WIN)
        if r.returncode != 0 or not os.path.exists(out):
            # fallback: chi map video + audio chinh (mot so file Sony co data stream khong copy vao mp4)
            cmd2 = [config.FFMPEG, "-hide_banner", "-v", "error", "-y",
                    "-display_rotation:v:0", str(disp_rot), "-i", cl["path"],
                    "-map", "0:v:0", "-map", "0:a?", "-c", "copy", "-movflags", "+faststart", out]
            r2 = subprocess.run(cmd2, capture_output=True, text=True, encoding="utf-8", errors="replace", **config.NO_WIN)
            if r2.returncode != 0 or not os.path.exists(out):
                raise HTTPException(500, f"Không xuất lossless được cho {cl['name']}: {(r2.stderr or r.stderr)[-300:]}")
        outs.append(out)
    project.update(name, lambda s: s.setdefault("outputs", []).extend(outs))
    return {"ok": True, "outputs": outs}


@app.post("/api/p/{name}/clips/delete")
def delete_clips(name: str, body: dict = Body(...)):
    """Xoa cac clip duoc tick khoi su kien (khong dong vao file goc)."""
    ids = set(body.get("ids") or [])
    if not ids:
        return {"removed": 0}
    out = {}

    def fn(s):
        drop = [c for c in s["clips"] if c["id"] in ids]
        d_ids = {c["id"] for c in drop}
        ex = s.setdefault("excluded", [])
        folder_srcs = [src for src in s.get("sources", []) if os.path.isdir(src)]
        for c in drop:
            if c["path"] in s["sources"]:
                s["sources"].remove(c["path"])
            if folder_srcs and c["path"] not in ex:
                ex.append(c["path"])
        s["clips"] = [c for c in s["clips"] if c["id"] not in d_ids]
        s["candidates"] = [c for c in s["candidates"] if c["clip"] not in d_ids]
        for k, v in list(s["cameras"].items()):
            v["count"] = sum(1 for c in s["clips"] if c.get("cam_key") == k)
            if not v["count"]:
                del s["cameras"][k]
        out["removed"] = len(drop)
    project.update(name, fn)
    return out


@app.get("/api/p/{name}/clip/{clip_id}/raw")
def clip_raw(name: str, clip_id: str):
    """Phat truc tiep file video goc (ho tro Range request)."""
    st = _p(name)
    cl = next((c for c in st["clips"] if c["id"] == clip_id), None)
    if not cl or not os.path.exists(cl["path"]):
        raise HTTPException(404, "Khong thay file goc")
    mt, _ = mimetypes.guess_type(cl["path"])
    return FileResponse(cl["path"], media_type=mt or "video/mp4")


@app.get("/api/p/{name}/clip/{clip_id}/stream")
def clip_stream(name: str, clip_id: str):
    """Chuyen ma nhanh tai cho tu file goc -> H.264 8-bit MP4 phan manh khi trinh duyet khong doc duoc codec goc."""
    st = _p(name)
    cl = next((c for c in st["clips"] if c["id"] == clip_id), None)
    if not cl or not os.path.exists(cl["path"]):
        raise HTTPException(404, "Khong thay file goc")
    if (cl.get("proxy") and os.path.exists(cl["proxy"]) and not cl.get("proxy_lut")
            and not color.norm_rot(cl.get("proxy_rot")) and not color.norm_audio_fill(cl.get("proxy_afill"))):
        return FileResponse(cl["proxy"], media_type="video/mp4")
    acc = render.proxymod.hw()
    if acc == "nvenc":
        enc = ["-c:v", "h264_nvenc", "-preset", "p1", "-cq", "24"]
    elif acc == "videotoolbox":
        enc = ["-c:v", "h264_videotoolbox", "-q:v", "65", "-allow_sw", "1"]
    else:
        enc = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "24"]
    cmd = [config.FFMPEG, "-v", "error", "-i", cl["path"], "-vf", "scale=-2:'min(720,ih)',format=yuv420p",
           *enc, "-c:a", "aac", "-b:a", "128k", "-movflags", "frag_keyframe+empty_moov+default_base_moof",
           "-f", "mp4", "pipe:1"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **config.NO_WIN)

    def gen():
        try:
            while True:
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                yield chunk
        finally:
            try:
                proc.kill()
            except Exception:
                pass
    return StreamingResponse(gen(), media_type="video/mp4")


@app.get("/api/p/{name}/clip/{clip_id}/look")
def clip_look(name: str, clip_id: str, split: int = 0, t: float = -1.0):
    """Anh xem truoc do phan giai cao cho dialog zoom Mau & LUT."""
    st = _p(name)
    cl = next((c for c in st["clips"] if c["id"] == clip_id), None)
    if not cl or not os.path.exists(cl["path"]):
        raise HTTPException(404, "Khong thay clip")
    lut = recap.camera_lut(st, cl)
    rot = color.norm_rot(cl.get("user_rot"))
    tt = t if t >= 0 else max(0.0, min(cl["duration"] * 0.4, cl["duration"] - 0.5))
    tt = round(max(0.0, min(tt, max(0.0, cl["duration"] - 0.05))), 2)
    h = hashlib.md5(f"{clip_id}|{lut or ''}|{split}|{tt}|{rot}".encode("utf-8")).hexdigest()[:12]
    ldir = project.pdir(name, "looks")
    os.makedirs(ldir, exist_ok=True)
    out = os.path.join(ldir, f"zoom_{h}.jpg")
    if not os.path.exists(out):
        color.look_preview(cl["path"], lut, out, t=tt, dur=cl["duration"], split=bool(split), w=960 if split else 1280, rot=rot)
    if not os.path.exists(out):
        raise HTTPException(500, "Khong tao duoc anh xem truoc")
    return FileResponse(out, media_type="image/jpeg", headers={"Cache-Control": "no-cache"})


@app.post("/api/p/{name}/clips/clear-unused")
def clear_unused(name: str):
    """Bo cac clip khong tick 'dung' khoi su kien; import lai cung khong nap lai."""
    out = {}

    def fn(s):
        drop = [c for c in s["clips"] if c.get("use", True) is False]
        ids = {c["id"] for c in drop}
        ex = s.setdefault("excluded", [])
        for c in drop:
            if c["path"] not in ex:
                ex.append(c["path"])
            if c["path"] in s["sources"]:
                s["sources"].remove(c["path"])
        s["clips"] = [c for c in s["clips"] if c["id"] not in ids]
        s["candidates"] = [c for c in s["candidates"] if c["clip"] not in ids]
        for k, v in list(s["cameras"].items()):
            v["count"] = sum(1 for c in s["clips"] if c.get("cam_key") == k)
            if not v["count"]:
                del s["cameras"][k]
        out["removed"] = len(drop)
    project.update(name, fn)
    return out


@app.post("/api/p/{name}/run/{task}")
def run(name: str, task: str, body: dict = Body(default={})):
    if task not in ("import", "proxy", "analyze", "all", "prep"):
        raise HTTPException(400, "task?")
    kw = {"force": True} if body.get("force") and task in ("proxy", "analyze") else {}
    return _run(name, task, **kw)


@app.get("/api/luts")
def luts():
    return color.lut_library()


@app.post("/api/luts/import")
def import_luts(body: dict = Body(...)):
    """Chep cac file LUT .cube nguoi dung chon vao thu muc USER_LUTS."""
    paths = body.get("paths") or []
    os.makedirs(config.USER_LUTS, exist_ok=True)
    added = []
    for src in paths:
        if not src or not os.path.isfile(src) or not src.lower().endswith(".cube"):
            continue
        dst = os.path.join(config.USER_LUTS, os.path.basename(src))
        if os.path.abspath(src).lower() != os.path.abspath(dst).lower():
            shutil.copy2(src, dst)
        added.append(os.path.basename(src))
    return {"added": added, "luts": color.lut_library()}


@app.post("/api/p/{name}/camera")
def camera(name: str, body: dict = Body(...)):
    key = body["key"]

    def fn(s):
        c = s["cameras"][key]
        for f in ("delog", "lut", "offset"):
            if f in body:
                c[f] = body[f]
        if "lut" in body:  # dat LUT cho ca may -> bo LUT rieng cua cac clip may do
            for cl in s["clips"]:
                if cl.get("cam_key") == key:
                    cl.pop("clip_lut", None)
        if "offset" in body:
            for cl in s["clips"]:
                if cl.get("cam_key") == key:
                    cl["t"] = cl["start"] + float(body["offset"])
            s["clips"].sort(key=lambda x: x.get("t", x["start"]))
    project.update(name, fn)
    if "lut" in body or "delog" in body:
        jobs.refresh_look(name, key)
    return project.load(name)["cameras"][key]


@app.post("/api/p/{name}/settings")
def settings(name: str, body: dict = Body(...)):
    def fn(s):
        for sec in ("settings", "recap", "export"):
            if sec in body:
                s[sec].update(body[sec])
    st = project.update(name, fn)
    return {k: st[k] for k in ("settings", "recap", "export")}


@app.post("/api/p/{name}/cand")
def cand(name: str, body: dict = Body(...)):
    ids = body.get("ids") or [body["id"]]

    def fn(s):
        for c in s["candidates"]:
            if c["id"] in ids:
                for f in ("final", "label"):
                    if f in body:
                        c[f] = body[f]
                if "in_f" in body:
                    c["in_f"], c["out_f"] = body["in_f"], body["out_f"]
    project.update(name, fn)
    return {"ok": True}


def _cut_frames(st, cl, a, b, cid):
    """3 khung (dau/giua/cuoi) cho doan cat thu cong, lay tu proxy."""
    fdir = project.pdir(st["name"], "frames"); os.makedirs(fdir, exist_ok=True)
    rot = color.norm_rot(cl.get("user_rot"))
    use_p = bool(cl.get("proxy") and os.path.exists(cl["proxy"]) and color.norm_rot(cl.get("proxy_rot")) == rot)
    src = cl["proxy"] if use_p else cl["path"]
    lut = recap.camera_lut(st, cl)
    if use_p and cl.get("proxy_lut") == lut:
        lut = None  # proxy da nuong LUT
    rf = "" if use_p else color.ff_rot_filter(rot)
    out = []
    for j, t in enumerate((a + 0.15, (a + b) / 2, max(a, b - 0.25))):
        fn = f"{cid}_{j}_{int(time.time())}.jpg"
        parts = ([rf] if rf else []) + ["scale=320:320:force_original_aspect_ratio=decrease:force_divisible_by=2"] + ([color.ff_lut_filter(lut)] if lut else [])
        subprocess.run([config.FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf", ",".join(parts),
                        "-q:v", "4", os.path.join(fdir, fn)], capture_output=True, **config.NO_WIN)
        out.append(fn)
    return out


@app.post("/api/p/{name}/cut")
def add_cut(name: str, body: dict = Body(...)):
    """Them / sua doan cat thu cong. body: {clip, in, out, label?, id? (sua)}"""
    st = _p(name)
    cl = next((c for c in st["clips"] if c["id"] == body["clip"]), None)
    if not cl:
        raise HTTPException(404, "Khong thay clip")
    a, b = max(0.0, float(body["in"])), min(cl["duration"], float(body["out"]))
    if b - a < 0.3:
        raise HTTPException(400, "Doan cat qua ngan")
    ids = [int(c["id"][1:]) for c in st["candidates"] if c.get("status") == "manual" and c["id"][1:].isdigit()]
    cid = body.get("id") or f"M{(max(ids) + 1) if ids else 1:03d}"
    frames = _cut_frames(st, cl, a, b, cid)
    off = float(st["cameras"].get(cl.get("cam_key"), {}).get("offset", 0))
    k = {"id": cid, "lid": "manual-" + cid, "clip": cl["id"], "in": round(a, 2), "out": round(b, 2),
         "seg_in": 0.0, "seg_out": cl["duration"], "time": cl["start"] + off + a, "status": "manual", "final": True,
         "label": body.get("label", ""), "note": "", "reason": "", "dup_of": None, "frames": frames, "quality": 1.0,
         "score": 1.0, "shake": 0.0, "sharp": 1.0, "exposure": 1.0, "pan": 0.0, "audio_db": None, "loud": False}

    def fn(s):
        old = next((c for c in s["candidates"] if c["id"] == cid), None)
        if old:
            k["label"] = body.get("label", old.get("label", ""))
            k["final"] = old.get("final", True)
        s["candidates"] = sorted([c for c in s["candidates"] if c["id"] != cid] + [k], key=lambda c: c["time"])
    project.update(name, fn)
    return k


@app.post("/api/p/{name}/cut/delete")
def del_cut(name: str, body: dict = Body(...)):
    project.update(name, lambda s: s.__setitem__(
        "candidates", [c for c in s["candidates"] if not (c["id"] == body["id"] and c.get("status") == "manual")]))
    return {"ok": True}


@app.post("/api/p/{name}/claude/package")
def claude_package(name: str):
    st = _p(name)
    p = claude_bridge.write_package(st)
    return {"brief": p, "select": claude_api.prompt_text(st, "select"), "recap": claude_api.prompt_text(st, "recap")}


@app.post("/api/p/{name}/claude/load")
def claude_load(name: str):
    st = _p(name)
    out = {}
    try:
        n = claude_bridge.apply_selection(st)
        project.save(st)
        out["selection"] = n
    except FileNotFoundError as e:
        out["selection_error"] = str(e)
    except Exception as e:
        raise HTTPException(400, f"selection.json loi: {e}")
    plan = recap.load_plan(st)
    out["recap_items"] = len(plan.get("items", [])) if plan else 0
    return out


@app.get("/api/p/{name}/recap/preview")
def recap_preview(name: str):
    st = _p(name)
    plan = recap.load_plan(st) if st["recap"].get("use_claude", True) else None
    src = "claude" if plan and plan.get("items") else "auto"
    if src == "auto":
        plan = recap.auto_plan(st)
    tl = recap.recap_timeline(st, plan)
    return {"source": src, "total": tl["total"], "items": [
        {k: i.get(k) for k in ("cand", "src_in", "dur", "audio", "kind", "path")} for i in tl["items"]],
        "texts": tl["texts"]}


@app.get("/api/capcut/projects")
def cc_projects():
    return {"running": capcut.capcut_running(), "projects": capcut.list_projects()}


@app.post("/api/capcut/projects")
def cc_create(body: dict = Body(...)):
    try:
        return capcut.create_project(body.get("name", ""))
    except RuntimeError as e:
        raise HTTPException(400, str(e))


@app.post("/api/p/{name}/export/capcut")
def export_capcut(name: str, body: dict = Body(...)):
    return _run(name, "export_capcut", which=body.get("which", "selects"), cc_project=body["project"],
                cc_timeline=body.get("timeline", ""), create_new=bool(body.get("create_new")))


@app.post("/api/p/{name}/export/mp4")
def export_mp4(name: str, body: dict = Body(...)):
    return _run(name, "export_mp4", which=body.get("which", "recap"))


@app.post("/api/p/{name}/export/delog")
def export_delog(name: str, body: dict = Body(default={})):
    return _run(name, "export_delog", mode=body.get("mode", "each"), outdir=body.get("outdir", ""))


@app.post("/api/open")
def open_path(body: dict = Body(...)):
    p = body.get("path", "")
    if os.path.exists(p):
        if config.IS_MAC:
            subprocess.Popen(["open", "-R", p] if os.path.isfile(p) else ["open", p])
        else:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(p)] if os.path.isfile(p) else ["explorer", os.path.normpath(p)])
    return {"ok": True}
