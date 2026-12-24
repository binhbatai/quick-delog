# -*- coding: utf-8 -*-
"""Hang doi cong viec chay nen + trang thai tien do cho giao dien."""
import json, os, queue, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from . import analyze, appsettings, capcut, claude_api, claude_bridge, color, config, ingest, project, proxy, recap, render

STATUS = {}      # ten du an -> {task, progress, msg, running, error, log}
_q = queue.Queue()
_CANCEL = {}     # ten du an -> threading.Event
_PROCS = {}      # ten du an -> set(Popen)
_ACTIVE = [None] # du an dang chay trong worker
_plock = threading.Lock()


def _st(name):
    return STATUS.setdefault(name, {"task": "", "progress": 0, "msg": "", "running": False, "error": "", "log": [],
                                    "proxy_clips": {}, "export_clips": {}, "export_mode": "", "using_hw": False,
                                    "last_task": "", "last_outputs": [], "cancelled": False})


def _ev(name):
    return _CANCEL.setdefault(name, threading.Event())


def is_cancelled(name=None):
    n = name or _ACTIVE[0]
    return bool(n and _ev(n).is_set())


def _reg_proc(p):
    n = _ACTIVE[0]
    if n:
        with _plock:
            _PROCS.setdefault(n, set()).add(p)


def _unreg_proc(p):
    n = _ACTIVE[0]
    if n:
        with _plock:
            _PROCS.get(n, set()).discard(p)


proxy.set_hooks(_reg_proc, _unreg_proc, is_cancelled)


def cancel(name):
    s = _st(name)
    if not s["running"]:
        return {"ok": True, "msg": "Không có tác vụ nào đang chạy."}
    _ev(name).set()
    with _plock:
        ps = list(_PROCS.get(name, ()))
    for p in ps:
        try:
            p.terminate()
        except Exception:
            pass
    log(name, "Đang dừng tác vụ theo yêu cầu…")
    return {"ok": True, "msg": "Đang dừng tác vụ…"}


def log(name, msg):
    s = _st(name)
    s["msg"] = msg
    s["log"] = (s["log"] + [time.strftime("%H:%M:%S ") + msg])[-200:]


def running_any():
    return any(v["running"] for v in STATUS.values())


def submit(name, task, **kw):
    s = _st(name)
    if s["running"]:
        raise RuntimeError(f"Dang chay: {s['task']}")
    _ev(name).clear()
    s.update(task=task, progress=0, running=True, error="", cancelled=False, last_outputs=[],
             using_hw=(task in ("proxy", "prep", "all", "export_delog", "export_mp4")),
             export_clips={}, export_mode="")
    _q.put((name, task, kw))


def _cleanup_tmp(name):
    """Xoa thu muc tam renders/_tmp neu rong."""
    try:
        os.rmdir(project.pdir(name, "renders", "_tmp"))
    except OSError:
        pass


def _worker():
    while True:
        name, task, kw = _q.get()
        s = _st(name)
        _ACTIVE[0] = name
        try:
            TASKS[task](name, **kw)
            s["progress"] = 1.0
            s["last_task"] = task
            log(name, f"Xong: {task}")
        except proxy.JobCancelled:
            s["cancelled"] = True
            s["msg"] = "Đã dừng tác vụ."
            log(name, f"Đã dừng: {task}")
        except Exception as e:
            s["error"] = str(e)
            log(name, f"LOI {task}: {e}")
            traceback.print_exc()
        finally:
            _ACTIVE[0] = None
            with _plock:
                _PROCS.pop(name, None)
            if task.startswith("export"):
                _cleanup_tmp(name)
            s["using_hw"] = False
            s["running"] = False


threading.Thread(target=_worker, daemon=True).start()


# ------------------------------------------------------------------ 1. import
def cam_key(clip):
    return f"{clip['camera']}|{clip['profile']['gamma']}"


def do_import(name):
    st = project.load(name)
    excl = set(st.get("excluded", []))
    files = [f for f in ingest.scan(st["sources"]) if f not in excl]
    log(name, f"Tim thay {len(files)} file video" + (f" (bo qua {len(excl)} clip da Clear)" if excl else ""))
    have = {c["path"]: c for c in st["clips"]}
    lib = color.lut_library()
    done = [0]

    def one(f):
        if f in have:
            return have[f]
        c = ingest.read_clip(f)
        done[0] += 1
        _st(name)["progress"] = done[0] / max(1, len(files))
        if not c:
            log(name, f"Bo qua (khong doc duoc): {os.path.basename(f)}"); return None
        if c["profile"]["source"] == "none":
            h = color.heuristic_log_check(f, min(2.0, c["duration"] / 2))
            if h and h["looks_log"]:
                c["profile"].update(label="Co ve la LOG (khong co metadata)", is_log=True, gamma="unknown-log",
                                    source="heuristic")
        return c
    with ThreadPoolExecutor(4) as ex:
        clips = [c for c in ex.map(one, files) if c]
    cams = st.get("cameras", {})
    for c in clips:
        k = cam_key(c)
        c["cam_key"] = k
        if k not in cams:
            sug = color.suggest_lut(c["profile"], lib)
            cams[k] = {"key": k, "camera": c["camera"], "profile": c["profile"]["label"], "is_log": c["profile"]["is_log"],
                       "lut": sug, "suggested": sug, "delog": bool(sug), "offset": 0.0, "count": 0}
    for v in cams.values():
        v["count"] = sum(1 for c in clips if c.get("cam_key") == v["key"])
    # gio thuc = gio may + lech cua may
    for c in clips:
        c["t"] = c["start"] + float(cams[c["cam_key"]].get("offset", 0))
    clips.sort(key=lambda c: c["t"])
    # anh xem truoc truoc/sau LUT cho moi may
    for k, v in cams.items():
        first = next((c for c in clips if c["cam_key"] == k), None)
        if first:
            fn = f"look_{abs(hash(k)) % 10**8}.jpg"
            color.look_preview(first["path"], v["lut"] if v["delog"] else None,
                               project.pdir(name, "looks", fn), dur=first["duration"],
                               rot=color.norm_rot(first.get("user_rot")))
            v["preview"] = fn

    cams = {k: v for k, v in cams.items() if v["count"]}
    ids = {c["id"] for c in clips}

    def fn(s):
        s["clips"] = clips; s["cameras"] = cams
        s["candidates"] = [k for k in s.get("candidates", []) if k["clip"] in ids]
    project.update(name, fn)
    make_thumbs(name)
    log(name, f"Import xong: {len(clips)} clip, {len(cams)} may/kieu mau")


def make_thumbs(name, cam=None, force=False, ids=None):
    """Anh nho (da ap LUT cua clip/may) cho tung clip -> thumbs/<id>.jpg"""
    st = project.load(name)
    tdir = project.pdir(name, "thumbs"); os.makedirs(tdir, exist_ok=True)
    todo = [c for c in st["clips"] if (cam is None or c.get("cam_key") == cam)
            and (ids is None or c["id"] in ids)
            and (force or not os.path.exists(os.path.join(tdir, c["id"] + ".jpg")))]

    def one(c):
        out = os.path.join(tdir, c["id"] + ".jpg")
        # co proxy dung goc xoay -> doc proxy cho nhanh; khong thi doc file goc
        lut = recap.camera_lut(st, c)
        rot = color.norm_rot(c.get("user_rot"))
        p_ok = bool(c.get("proxy") and os.path.exists(c["proxy"]) and color.norm_rot(c.get("proxy_rot")) == rot)
        if p_ok and c.get("proxy_lut") is None:
            color.thumb(c["proxy"], lut, out, c["duration"], rot=0)
        elif p_ok and c.get("proxy_lut") == lut:
            color.thumb(c["proxy"], None, out, c["duration"], rot=0)
        else:
            color.thumb(c["path"], lut, out, c["duration"], rot=rot)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, todo))
    if todo:
        stamp = int(time.time())
        project.update(name, lambda s: s.__setitem__("thumb_v", stamp))


def refresh_look(name, key):
    st = project.load(name)
    v = st["cameras"][key]
    first = next((c for c in st["clips"] if c.get("cam_key") == key), None)
    if first:
        fn = f"look_{abs(hash(key)) % 10**8}_{int(time.time())}.jpg"
        color.look_preview(first["path"], v["lut"] if v["delog"] else None,
                           project.pdir(name, "looks", fn), dur=first["duration"],
                           rot=color.norm_rot(first.get("user_rot")))
        project.update(name, lambda s: s["cameras"][key].__setitem__("preview", fn))
    make_thumbs(name, cam=key, force=True)


# ------------------------------------------------------------------ 2. proxy
def do_proxy(name, force=False):
    st = project.load(name)
    todo = []
    for c in st["clips"]:
        if c.get("use", True) is False:
            continue  # chi tao proxy cho clip duoc tick
        lut = recap.camera_lut(st, c) if st["settings"].get("proxy_with_lut", True) else None
        rot = color.norm_rot(c.get("user_rot"))
        afill = color.norm_audio_fill(c.get("audio_fill"))
        out = project.pdir(name, "proxies", c["id"] + ".mp4")
        if (not force and os.path.exists(out) and c.get("proxy_lut") == lut
                and color.norm_rot(c.get("proxy_rot")) == rot
                and color.norm_audio_fill(c.get("proxy_afill")) == afill):
            continue
        todo.append((c, lut, rot, afill, out))
    log(name, f"Tao proxy {len(todo)} clip (NVENC: {'co' if proxy.nvenc() else 'khong'})")
    pc = _st(name)["proxy_clips"] = {c["id"]: {"state": "queued", "progress": 0.0} for c, _, _, _, _ in todo}
    done = {}
    prog = {}
    total = sum(c["duration"] for c, _, _, _, _ in todo) or 1

    def one(job):
        c, lut, rot, afill, out = job
        if is_cancelled(name):
            return
        pc[c["id"]] = {"state": "running", "progress": 0.0}
        def cb(p):
            prog[c["id"]] = p * c["duration"]
            pc[c["id"]] = {"state": "running", "progress": round(p, 3)}
            _st(name)["progress"] = sum(prog.values()) / total
        try:
            proxy.make_proxy(c, out, lut, cb)
            done[c["id"]] = (out, lut, rot, afill)
            pc[c["id"]] = {"state": "done", "progress": 1.0}
            log(name, f"Proxy: {c['name']}")
        except proxy.JobCancelled:
            pc.pop(c["id"], None)
            raise
        except Exception as e:
            pc[c["id"]] = {"state": "error", "progress": 0.0}
            log(name, f"Proxy loi {c['name']}: {e}")
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(one, todo))
    if is_cancelled(name):
        raise proxy.JobCancelled("Đã dừng theo yêu cầu.")

    def fn(s):
        for c in s["clips"]:
            if c["id"] in done:
                c["proxy"], c["proxy_lut"], c["proxy_rot"], c["proxy_afill"] = done[c["id"]]
                c["status"] = "proxy"
    project.update(name, fn)
    n, freed, left = proxy.enforce_cap(keep_project=name)
    if n:
        log(name, f"Proxy vuot {config.PROXY_CAP_GB}GB: da xoa {n} proxy cu ({freed:.1f}GB) cua su kien khac")
    if left > config.PROXY_CAP_GB:
        log(name, f"Canh bao: proxy cua rieng su kien nay da {left:.1f}GB (> {config.PROXY_CAP_GB}GB)")


# ------------------------------------------------------------------ 3. phan tich
def do_analyze(name, force=False):
    st = project.load(name)
    adir = project.pdir(name, "analysis")
    fdir = project.pdir(name, "frames")
    os.makedirs(adir, exist_ok=True)
    clips = [c for c in st["clips"] if c.get("use", True) is not False and c.get("proxy") and os.path.exists(c["proxy"])]
    if not clips:
        raise RuntimeError("Chua co proxy - chay buoc Proxy truoc.")
    prog = {}
    total = sum(c["duration"] for c in clips) or 1
    results = {}

    def one(c):
        cache = os.path.join(adir, c["id"] + ".json")
        if not force and os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(c["proxy"]):
            results[c["id"]] = json.load(open(cache, encoding="utf-8"))
            prog[c["id"]] = c["duration"]
            return
        def cb(p):
            prog[c["id"]] = p * c["duration"]
            _st(name)["progress"] = 0.9 * sum(prog.values()) / total
        r = analyze.analyze_clip(c, c["proxy"], fdir, cb)
        json.dump(r, open(cache, "w", encoding="utf-8"))
        results[c["id"]] = r
        prog[c["id"]] = c["duration"]
        log(name, f"Phan tich: {c['name']} -> {len(r['candidates'])} khoanh khac")
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, clips))

    cams = st["cameras"]
    cands = []
    for c in clips:
        r = results.get(c["id"]) or {}
        off = float(cams.get(c.get("cam_key"), {}).get("offset", 0))
        for k in r.get("candidates", []):
            k = dict(k)
            k["time"] = c["start"] + off + k["in"]
            cands.append(k)
    # giu lua chon cu cua nguoi dung neu phan tich lai
    old = {c["lid"]: c for c in st.get("candidates", []) if c.get("status") != "manual"}
    analyze.finalize(cands)
    for k in cands:
        o = old.get(k["lid"])
        if o:
            for f in ("final", "label", "note", "rating", "in_f", "out_f"):
                if f in o:
                    k[f] = o[f]
    sigs = np.array([k.pop("sig") for k in cands], np.float32) if cands else np.zeros((0, 1))
    np.save(project.pdir(name, "analysis", "signatures.npy"), sigs)
    metrics = {cid: (results.get(cid) or {}).get("metrics") for cid in results}
    _st(name)["progress"] = 0.95
    analyze.contact_sheets(cands, st["clips"], fdir, project.pdir(name, "sheets"))

    def fn(s):
        # giu cac doan cat thu cong
        manual = [k for k in s.get("candidates", []) if k.get("status") == "manual"]
        s["candidates"] = sorted(cands + manual, key=lambda k: k["time"])
        for c in s["clips"]:
            m = metrics.get(c["id"])
            if m:
                c["metrics"] = m
                c["status"] = "analyzed"
    st = project.update(name, fn)
    claude_bridge.write_package(st)
    n_pick = sum(1 for c in cands if c["status"] == "pick")
    log(name, f"Xong: {len(cands)} khoanh khac, tu chon {n_pick}, trung {sum(1 for c in cands if c['status']=='dup')}, "
              f"loai {sum(1 for c in cands if c['status']=='reject')}")


def do_prep(name):
    """Che do Claude: proxy + phan tich cho cac clip duoc tick."""
    for t in (do_proxy, do_analyze):
        _st(name)["task"] = t.__name__.replace("do_", "")
        _st(name)["progress"] = 0
        t(name)


def do_claude(name, what="select"):
    task = what
    """Chay AI (Claude API / Claude Code CLI / Antigravity CLI) theo Cai dat, roi nap ket qua."""
    mode = appsettings.load()["claude"].get("mode", "off")
    st = project.load(name)
    if mode == "api":
        claude_api.run_api(st, task, lambda m: log(name, m))
    elif mode == "code":
        claude_api.run_code(st, task, lambda m: log(name, m))
    elif mode == "antigravity":
        claude_api.run_antigravity(st, task, lambda m: log(name, m))
    else:
        raise RuntimeError("Kết nối AI đang tắt — bật trong mục Cài đặt.")
    if task == "select":
        st = project.load(name)
        n = claude_bridge.apply_selection(st)
        project.save(st)
        log(name, f"Đã nạp lựa chọn của AI: {n} cảnh")


def do_all(name):
    for t in (do_import, do_proxy, do_analyze):
        _st(name)["task"] = t.__name__.replace("do_", "")
        _st(name)["progress"] = 0
        t(name)


# ------------------------------------------------------------------ 4. xuat
def build_tl(name, which):
    st = project.load(name)
    if which == "delog":
        items = [delog_item(st, c) for c in st["clips"] if c.get("use", True)]
        if not items:
            raise RuntimeError("Chua co clip nao duoc tick 'dung'.")
        return st, {"items": items, "texts": [], "duck": [], "music": None,
                    "total": round(sum(i["dur"] for i in items), 3)}
    if which == "selects":
        items = recap.selects_timeline(st)
        return st, {"items": items, "texts": [], "duck": [], "music": None,
                    "total": round(sum(i["dur"] for i in items), 3)}
    plan = recap.load_plan(st) if st["recap"].get("use_claude", True) else None
    if not plan or not plan.get("items"):
        plan = recap.auto_plan(st)
        log(name, "Dung ke hoach recap tu dong (chua co recap_plan.json cua Claude)")
    return st, recap.recap_timeline(st, plan)


def do_export_capcut(name, which, cc_project, cc_timeline, create_new=False):
    st, tl = build_tl(name, which)
    if create_new:
        res = capcut.create_project(cc_project)
        cc_project = res["name"]
        cc_timeline = res["timeline"]
        log(name, f"Đã tạo project CapCut mới: {cc_project}")
    ex = st["export"]
    aspect = st["recap"]["aspect"] if which == "recap" else ex.get("aspect", "16:9")
    canvas = recap.ASPECTS.get(aspect, (1920, 1080))
    if which == "delog" and tl["items"]:
        it = tl["items"][0]
        canvas = (it["width"], it["height"])
    base = capcut.load_base(cc_project, cc_timeline)
    md = None
    if tl.get("music"):
        md = recap.beats(tl["music"])[2]
    fps = ex.get("fps", 30)
    if not isinstance(fps, (int, float)):
        fps = round(tl["items"][0].get("fps", 30)) if tl["items"] else 30
    D, total = capcut.build(tl["items"], canvas=canvas, fps=fps, texts=tl["texts"],
                            music=tl.get("music"), music_dur=md, duck=tl["duck"], name=f"{st['name']} {which}",
                            base=base)
    out = project.pdir(name, "renders", f"capcut_{which}.json")
    json.dump(D, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    tname, files = capcut.write(cc_project, cc_timeline, D)
    log(name, f"Da ghi CapCut: {cc_project} / {tname} ({total:.1f}s, {len(tl['items'])} canh)")


def delog_item(st, c):
    ew, eh = color.eff_dims(c)
    return {"kind": "video", "clip_id": c["id"], "path": c["path"], "src_in": 0.0, "dur": round(c["duration"], 3),
            "width": ew, "height": eh, "raw_width": c["width"], "raw_height": c["height"],
            "rot": color.norm_rot(c.get("user_rot")), "audio_fill": color.norm_audio_fill(c.get("audio_fill")),
            "duration": c["duration"], "fps": c.get("fps") or 30,
            "bitrate": recap.clip_bitrate(c),
            "lut": recap.camera_lut(st, c), "volume": 1.0, "audio": "source", "has_audio": c["has_audio"],
            "label": c["name"]}


def _unique(path):
    if not os.path.exists(path):
        return path
    b, e = os.path.splitext(path)
    i = 2
    while os.path.exists(f"{b}_{i}{e}"):
        i += 1
    return f"{b}_{i}{e}"


def do_export_delog(name, mode="each", outdir=""):
    """Delog nhanh: xuat nguyen clip da ap LUT. 1 clip -> 1 file; nhieu clip -> tung file '<ten>_delog' hoac gom 1 file."""
    st, tl = build_tl(name, "delog")
    ex = dict(st["export"])
    items = tl["items"]
    outdir = outdir.strip() or project.pdir(name, "renders")
    os.makedirs(outdir, exist_ok=True)
    fmt = ex.get("format", "mp4")
    proxies = {c["path"]: (c["proxy"], bool(c.get("proxy_lut")), color.norm_rot(c.get("proxy_rot")),
                           color.norm_audio_fill(c.get("proxy_afill"))) for c in st["clips"] if c.get("proxy")}
    wd = project.pdir(name, "renders", "_tmp"); os.makedirs(wd, exist_ok=True)
    nolut = [os.path.basename(i["path"]) for i in items if not i["lut"]]
    if nolut:
        log(name, f"Luu y: {len(nolut)} clip khong co LUT (xuat nguyen mau): {', '.join(nolut[:5])}")
    outs = []
    if mode == "merge" and len(items) > 1:
        _st(name)["export_mode"] = "merge"
        _st(name)["export_clips"] = {}
        first = items[0]
        e = dict(ex, size=render.out_size(first, ex.get("resolution")), fit="pad")
        out = _unique(os.path.join(outdir, f"{st['name']}_delog_gop.{fmt}"))
        log(name, f"Gom {len(items)} clip -> {out}")
        render.render(tl, e, out, proxies, lambda p: _st(name).__setitem__("progress", p), wd)
        outs.append(out)
    else:
        _st(name)["export_mode"] = "each"
        ec = _st(name)["export_clips"] = {i["clip_id"]: {"state": "queued", "progress": 0.0, "out": ""} for i in items}
        total = sum(i["dur"] for i in items) or 1
        done = 0.0
        for i in items:
            if is_cancelled(name):
                raise proxy.JobCancelled("Đã dừng theo yêu cầu.")
            cid = i["clip_id"]
            ec[cid] = {"state": "running", "progress": 0.0, "out": ""}
            e = dict(ex, size=render.out_size(i, ex.get("resolution")), fit="pad")
            stem = os.path.splitext(os.path.basename(i["path"]))[0]
            out = _unique(os.path.join(outdir, f"{stem}_delog.{fmt}"))
            one = {"items": [i], "texts": [], "duck": [], "music": None, "total": i["dur"]}
            def _prog(p, d=done, w=i["dur"], c=cid):
                ec[c] = {"state": "running", "progress": round(p, 3), "out": ""}
                _st(name)["progress"] = (d + p * w) / total
            render.render(one, e, out, proxies, _prog, wd)
            done += i["dur"]
            ec[cid] = {"state": "done", "progress": 1.0, "out": out}
            outs.append(out)
            log(name, f"Delog: {out}")
    project.update(name, lambda s: s.setdefault("outputs", []).extend(outs))
    _st(name)["last_outputs"] = list(outs)
    log(name, f"Da xuat {len(outs)} file delog vao {outdir}")


def do_export_mp4(name, which):
    st, tl = build_tl(name, which)
    _st(name)["export_mode"] = "merge"
    _st(name)["export_clips"] = {}
    ex = dict(st["export"])
    if which == "recap":
        ex["aspect"] = st["recap"]["aspect"]
    proxies = {c["path"]: (c["proxy"], bool(c.get("proxy_lut")), color.norm_rot(c.get("proxy_rot")),
                           color.norm_audio_fill(c.get("proxy_afill"))) for c in st["clips"] if c.get("proxy")}
    stamp = time.strftime("%Y%m%d-%H%M")
    out = project.pdir(name, "renders", f"{st['name']}_{which}_{ex['aspect'].replace(':', 'x')}_{stamp}.{ex.get('format', 'mp4')}")
    wd = project.pdir(name, "renders", "_tmp"); os.makedirs(wd, exist_ok=True)
    render.render(tl, ex, out, proxies, lambda p: _st(name).__setitem__("progress", p), wd)
    project.update(name, lambda s: s.setdefault("outputs", []).append(out))
    _st(name)["last_outputs"] = [out]
    log(name, f"Da xuat: {out}")


TASKS = {"import": do_import, "proxy": do_proxy, "analyze": do_analyze, "all": do_all,
         "export_capcut": do_export_capcut, "export_mp4": do_export_mp4,
         "export_delog": do_export_delog, "prep": do_prep, "claude": do_claude}
