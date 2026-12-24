# -*- coding: utf-8 -*-
"""Ghi timeline vao project CapCut PC (cung cach cac script KB: copy 'manh' segment da kiem chung).
Timeline item:
  {"kind":"video","path","src_in","dur","width","height","duration","lut":path|None,"volume":float}
  {"kind":"photo","path","dur","width","height"}
Text: {"start","dur","text","sub","y"}"""
import copy, json, os, shutil, subprocess, time, unicodedata, uuid
from . import config, color

US = 1_000_000
_SEED = None


def seed():
    global _SEED
    if _SEED is None:
        _SEED = json.load(open(os.path.join(config.ASSETS, "capcut_seed.json"), encoding="utf-8"))
    return _SEED


def us(t):
    return int(round(t * US))


def nid():
    return str(uuid.uuid4()).upper()


# ------------------------------------------------------------------ project / timeline
def list_projects():
    root = config.CAPCUT_DRAFTS
    if not os.path.isdir(root):
        return []
    out = []
    for p in os.listdir(root):
        d = os.path.join(root, p)
        if p.startswith(".") or not os.path.isdir(d):
            continue
        try:
            out.append({"name": p, "mtime": os.path.getmtime(d), "timelines": [t["name"] for t in timelines(p)[2]]})
        except Exception:
            continue
    out.sort(key=lambda x: -x["mtime"])
    return out


def timelines(proj):
    pdir = os.path.join(config.CAPCUT_DRAFTS, proj)
    pj = os.path.join(pdir, "Timelines", "project.json")
    if not os.path.exists(pj):
        return pdir, None, [{"name": proj, "id": None, "file": os.path.join(pdir, "draft_content.json"), "main": True}]
    j = json.load(open(pj, encoding="utf-8"))
    out = []
    for t in j["timelines"]:
        if t.get("is_marked_delete"):
            continue
        out.append({"name": t["name"], "id": t["id"], "main": t["id"] == j["main_timeline_id"],
                    "file": os.path.join(pdir, "Timelines", t["id"], "draft_content.json")})
    return pdir, j, out


def capcut_running():
    try:
        if config.IS_MAC:
            r = subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True)
            return r.returncode == 0
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CapCut.exe"], capture_output=True, text=True, **config.NO_WIN).stdout
        return "CapCut.exe" in out
    except Exception:
        return False


def _clean_proj_name(name):
    import re
    s = unicodedata.normalize("NFC", (name or "").strip())
    s = re.sub(r'[<>:"/\\|?*]+', "-", s).strip(". ")
    return s


def create_project(name):
    """Tao project CapCut moi (kem Timeline 01 + dang ky trong root_meta_info.json)."""
    if capcut_running():
        raise RuntimeError("CapCut đang mở — đóng hẳn CapCut (cả khay hệ thống) trước khi tạo project mới.")
    name = _clean_proj_name(name)
    if not name:
        raise RuntimeError("Tên project CapCut không được để trống.")
    root = config.CAPCUT_DRAFTS
    if not os.path.isdir(root):
        os.makedirs(root, exist_ok=True)
    pdir = os.path.join(root, name)
    if os.path.exists(pdir):
        raise RuntimeError(f"Project CapCut '{name}' đã tồn tại — hãy chọn tên khác hoặc chọn trực tiếp trong danh sách.")

    s = seed()
    empty = s.get("empty_draft")
    if empty is None:
        raise RuntimeError("Thiếu empty_draft trong capcut_seed.json")

    now_s = int(time.time())
    now_us = int(time.time() * US)
    draft_id = nid()
    tl_proj_id = nid()
    tl_id = nid()
    tl_dir = os.path.join(pdir, "Timelines", tl_id)
    for sub in (tl_dir, os.path.join(pdir, "Resources"), os.path.join(pdir, "common_attachment"),
                os.path.join(pdir, "adjust_mask"), os.path.join(pdir, "subdraft")):
        os.makedirs(sub, exist_ok=True)

    D = copy.deepcopy(empty)
    D["id"] = draft_id
    D["name"] = name
    D["duration"] = 0
    D["create_time"] = now_s
    D["update_time"] = now_s
    D["tracks"] = []
    for k in list(D.get("materials", {}).keys()):
        if isinstance(D["materials"][k], list):
            D["materials"][k] = []
    d_json = json.dumps(D, ensure_ascii=False)
    for f in (os.path.join(pdir, "draft_content.json"), os.path.join(tl_dir, "draft_content.json")):
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(d_json)

    tl_proj = {
        "config": {"color_space": -1, "hdr_vivid": False, "mixed_track_mode_on": False,
                   "render_index_track_mode_on": False, "use_float_render": False},
        "create_time": now_us, "id": tl_proj_id, "main_timeline_id": tl_id,
        "timelines": [{"create_time": now_us, "id": tl_id, "is_marked_delete": False,
                       "name": "Timeline 01", "update_time": now_us}],
        "update_time": now_us, "version": 0,
    }
    json.dump(tl_proj, open(os.path.join(pdir, "Timelines", "project.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"dockItems": [{"dockIndex": 0, "ratio": 1, "timelineIds": [tl_id], "timelineNames": ["Timeline 01"]}],
               "layoutOrientation": 1},
              open(os.path.join(pdir, "timeline_layout.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"timeline_settings": {tl_id: {"linkage_enabled": False}}},
              open(os.path.join(pdir, "draft_biz_config.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"manual_cancle_precombine_segs": None, "need_auto_precombine_segs": None},
              open(os.path.join(pdir, "performance_opt_info.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"draft_materials": [], "draft_virtual_store": [
        {"type": 0, "value": [{"creation_time": 0, "display_name": "", "filter_type": 0, "id": "",
                               "import_time": 0, "import_time_us": 0, "material_color_tag": "",
                               "sort_sub_type": 0, "sort_type": 0, "subdraft_filter_type": 0}]},
        {"type": 1, "value": []}, {"type": 2, "value": []}]},
              open(os.path.join(pdir, "draft_virtual_store.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"pc_feature_flag": 0, "recognize_tasks": [], "safe_area_type": 0,
               "template_item_infos": [], "unlock_template_ids": []},
              open(os.path.join(pdir, "attachment_pc_common.json"), "w", encoding="utf-8"), ensure_ascii=False)
    with open(os.path.join(pdir, "draft_settings"), "w", encoding="utf-8") as fh:
        plat = "macos" if config.IS_MAC else "windows"
        fh.write(f"[General]\ndraft_create_time={now_s}\ndraft_last_edit_time={now_s}\n"
                 f"real_edit_seconds=0\nreal_edit_keys=0\ncloud_last_modify_platform={plat}\n")

    root_fwd = root.replace("\\", "/")
    fold_fwd = pdir.replace("\\", "/")
    meta = {
        "cloud_draft_cover": False, "cloud_draft_sync": False, "cloud_package_completed_time": "",
        "draft_cloud_capcut_purchase_info": "", "draft_cloud_last_action_download": False,
        "draft_cloud_package_type": "", "draft_cloud_purchase_info": "", "draft_cloud_template_id": "",
        "draft_cloud_tutorial_info": "", "draft_cloud_videocut_purchase_info": "",
        "draft_cover": "draft_cover.jpg", "draft_deeplink_url": "",
        "draft_enterprise_info": {"draft_enterprise_extra": "", "draft_enterprise_id": "",
                                  "draft_enterprise_name": "", "enterprise_material": []},
        "draft_fold_path": fold_fwd, "draft_has_unfinished_aigc_video_effect": False,
        "draft_id": draft_id, "draft_is_ae_produce": False, "draft_is_ai_packaging_used": False,
        "draft_is_ai_shorts": False, "draft_is_ai_translate": False, "draft_is_article_video_draft": False,
        "draft_is_cloud_temp_draft": False, "draft_is_from_deeplink": "false",
        "draft_is_infinite_canvas_draft": False, "draft_is_invisible": False, "draft_is_pippit_draft": False,
        "draft_is_web_article_video": False,
        "draft_materials": [{"type": t, "value": []} for t in (0, 1, 2, 3, 6, 7, 8)],
        "draft_materials_copied_info": [], "draft_name": name, "draft_need_rename_folder": False,
        "draft_new_version": "", "draft_removable_storage_device": "",
        "draft_root_path": root_fwd, "draft_segment_extra_info": [],
        "draft_timeline_materials_size_": 0, "draft_type": "", "draft_web_article_video_enter_from": "",
        "pippit_avatar_url": "", "pippit_extra_info": "", "pippit_id": "", "pippit_user_name": "",
        "tm_draft_cloud_completed": "", "tm_draft_cloud_entry_id": -1, "tm_draft_cloud_modified": 0,
        "tm_draft_cloud_parent_entry_id": -1, "tm_draft_cloud_space_id": -1, "tm_draft_cloud_user_id": -1,
        "tm_draft_create": now_us, "tm_draft_modified": now_us, "tm_draft_removed": 0, "tm_duration": 0,
    }
    json.dump(meta, open(os.path.join(pdir, "draft_meta_info.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # Dang ky vao root_meta_info.json de CapCut hien thi project moi ngay khi mo
    rmi_path = os.path.join(root, "root_meta_info.json")
    entry = {
        "cloud_draft_cover": False, "cloud_draft_sync": False, "draft_cloud_last_action_download": False,
        "draft_cloud_purchase_info": "", "draft_cloud_template_id": "", "draft_cloud_tutorial_info": "",
        "draft_cloud_videocut_purchase_info": "", "draft_cover": fold_fwd + "\\draft_cover.jpg",
        "draft_fold_path": fold_fwd, "draft_id": draft_id, "draft_is_ai_shorts": False,
        "draft_is_cloud_temp_draft": False, "draft_is_infinite_canvas_draft": False,
        "draft_is_invisible": False, "draft_is_pippit_draft": False, "draft_is_web_article_video": False,
        "draft_json_file": fold_fwd + "\\draft_content.json", "draft_name": name, "draft_new_version": "",
        "draft_root_path": root_fwd, "draft_timeline_materials_size": 0, "draft_type": "",
        "draft_web_article_video_enter_from": "", "pippit_avatar_url": "", "pippit_extra_info": "",
        "pippit_id": "", "pippit_user_name": "", "streaming_edit_draft_ready": True,
        "tm_draft_cloud_completed": "", "tm_draft_cloud_entry_id": -1, "tm_draft_cloud_modified": 0,
        "tm_draft_cloud_parent_entry_id": -1, "tm_draft_cloud_space_id": -1, "tm_draft_cloud_user_id": -1,
        "tm_draft_create": now_us, "tm_draft_modified": now_us, "tm_draft_removed": 0, "tm_duration": 0,
    }
    try:
        rmi = json.load(open(rmi_path, encoding="utf-8")) if os.path.exists(rmi_path) else {"all_draft_store": [], "draft_ids": 0, "root_path": root_fwd}
        if os.path.exists(rmi_path):
            stamp = time.strftime("%Y%m%d-%H%M%S")
            shutil.copy2(rmi_path, os.path.join(root, f"root_meta_info.before-eventcut-{stamp}.json"))
        store = rmi.setdefault("all_draft_store", [])
        store[:] = [x for x in store if x.get("draft_name") != name]
        store.insert(0, entry)
        rmi["draft_ids"] = len(store)
        json.dump(rmi, open(rmi_path, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass
    return {"name": name, "timeline": "Timeline 01", "id": draft_id}


# ------------------------------------------------------------------ build
class Builder:
    def __init__(self, base):
        self.D = copy.deepcopy(base)
        for k in list(self.D.get("materials", {}).keys()):
            if isinstance(self.D["materials"][k], list):
                self.D["materials"][k] = []
        self.mats = self.D["materials"]
        self.tracks = []

    def add(self, kind, obj):
        self.mats.setdefault(kind, []).append(obj)

    def place(self, piece, start, dur, src_start=0.0):
        p = seed()["pieces"][piece]
        s = copy.deepcopy(p["seg"]); s["id"] = nid()
        s["target_timerange"] = {"start": us(start), "duration": us(dur)}
        if s.get("source_timerange") is not None:
            s["source_timerange"] = {"start": us(src_start), "duration": us(dur)}
        s["keyframe_refs"] = []; s["common_keyframes"] = []
        out = {}

        def dup(r):
            k, m = p["mats"][r]; m = copy.deepcopy(m); m["id"] = nid(); self.add(k, m)
            out.setdefault(k, []).append(m); return m["id"]
        s["extra_material_refs"] = [dup(r) for r in s["extra_material_refs"]]
        s["material_id"] = dup(s["material_id"])
        return s, out

    def track(self, piece, name):
        t = copy.deepcopy(seed()["pieces"][piece]["track"]); t["id"] = nid(); t["segments"] = []; t["name"] = name
        self.tracks.append(t)
        return t

    def lut(self, seg, cube):
        m = copy.deepcopy(seed()["lut"]); m["id"] = nid()
        app = config.capcut_app_dir()
        bundle = (app + "/Resources/DefaultAdjustBundle/merge_all_adjust_color").replace("\\", "/") if app else \
            m["path"].split(";", 1)[-1]
        m["path"] = cube.replace("\\", "/") + ";" + bundle
        m["name"] = os.path.basename(cube)
        m["value"] = 1.0
        self.add("effects", m)
        seg["extra_material_refs"].append(m["id"])
        seg["enable_lut"] = True


def _fill_scale(w, h, cw, ch, rot=0):
    """CapCut mac dinh 'vua khung' (scale 1) truoc khi xoay. Tinh ti so lap day khung sau xoay."""
    if not w or not h:
        return 1.0
    fit = min(cw / w, ch / h)
    bw, bh = w * fit, h * fit
    if color.norm_rot(rot) in (90, 270):
        bw, bh = bh, bw
    return max(cw / bw, ch / bh)


def set_text(m, big, small, size_big=12, size_small=7, color=(1, 1, 1), color2=(1, 1, 1)):
    big = unicodedata.normalize("NFC", big or ""); small = unicodedata.normalize("NFC", small or "")
    text = big + ("\n" + small if small else "")
    font_b = config.find_font(bold=True)
    font_s = config.find_font(bold=False)
    styles = [{"fill": {"content": {"render_type": "solid", "solid": {"color": list(color)}}},
               "font": {"path": font_b, "id": ""}, "size": size_big,
               "range": [0, len(big) + (1 if small else 0)]}]
    if small:
        styles.append({"fill": {"content": {"render_type": "solid", "solid": {"color": list(color2)}}},
                       "font": {"path": font_s, "id": ""}, "size": size_small,
                       "range": [len(big) + 1, len(text)]})
    m["content"] = json.dumps({"text": text, "styles": styles}, ensure_ascii=False)
    m.update(font_path=font_b, font_size=float(size_big), alignment=1, has_shadow=True,
             shadow_color="#000000", shadow_alpha=0.6, shadow_distance=4.0, line_spacing=0.08)


def build(items, canvas=(1920, 1080), fps=30, texts=(), music=None, music_dur=None, music_vol=None,
          duck=None, name="EventCut", base=None):
    """items: danh sach video/photo lien tiep tren track chinh. duck: [(start,dur)] doan ha nhac.
    base: draft hien tai cua timeline dich (giu dung phien ban CapCut); None -> draft rong trong seed."""
    s = seed()
    base = base or s.get("empty_draft")
    if base is None:
        raise RuntimeError("Thieu empty_draft trong capcut_seed.json")
    B = Builder(base)
    cw, ch = canvas
    v = B.track("frame", "EventCut")
    t = 0.0
    for it in items:
        dur = it["dur"]
        if it["kind"] == "video":
            seg, out = B.place("frame", t, dur, it.get("src_in", 0.0))
            m = out["videos"][0]
            rot = color.norm_rot(it.get("rot"))
            rw = it.get("raw_width") or it.get("width") or cw
            rh = it.get("raw_height") or it.get("height") or ch
            m.update(path=it["path"].replace("\\", "/"), material_name=os.path.basename(it["path"]),
                     width=rw, height=rh, local_material_id="",
                     type="video", duration=us(it.get("duration") or (it.get("src_in", 0) + dur)))
            sc = _fill_scale(rw, rh, cw, ch, rot)
            seg["clip"]["scale"] = {"x": sc, "y": sc}
            seg["clip"]["rotation"] = float(rot)
            vol = it.get("volume", 1.0)
            seg["volume"] = vol; seg["last_nonzero_volume"] = vol if vol > 0 else 1.0
            if it.get("lut"):
                B.lut(seg, it["lut"])
        else:  # photo (logo...)
            seg, out = B.place("frame", t, dur, 0.0)
            m = out["videos"][0]
            m.update(path=it["path"].replace("\\", "/"), material_name=os.path.basename(it["path"]),
                     width=it.get("width") or cw, height=it.get("height") or ch, local_material_id="",
                     type="photo", duration=10800000000)
            seg["clip"]["scale"] = {"x": it.get("scale", 1.0), "y": it.get("scale", 1.0)}
            seg["volume"] = 1.0
        v["segments"].append(seg)
        t += dur
    total = t

    if texts:
        tt = B.track("name_static", "Chu")
        for x in texts:
            seg, out = B.place("name_static", x["start"], x["dur"])
            set_text(out["texts"][0], x.get("text", ""), x.get("sub", ""), x.get("size", 12), x.get("size2", 7))
            seg["clip"]["scale"] = {"x": 1.0, "y": 1.0}
            seg["clip"]["transform"] = {"x": 0.0, "y": x.get("y", 0.0)}
            tt["segments"].append(seg)

    if music:
        mt = B.track("music", "Nhac")
        md = music_dur or total
        pos, src = 0.0, 0.0
        vol = music_vol if music_vol is not None else config.MUSIC_VOL
        # chia nhac thanh cac doan de ha am luong o doan co tieng goc (duck)
        cuts = sorted(duck or [])
        pieces, cur = [], 0.0
        for a, d in cuts:
            if a > cur:
                pieces.append((cur, a - cur, vol))
            pieces.append((a, d, config.MUSIC_DUCK))
            cur = a + d
        if cur < total:
            pieces.append((cur, total - cur, vol))
        for i, (a, d, vv) in enumerate(pieces):
            if d <= 0.01:
                continue
            src = a % md if md else a
            if src + d > md:  # nhac ngan hon video -> lap
                src = 0.0
            seg, out = B.place("music", a, d, src)
            out["audios"][0].update(path=music.replace("\\", "/"), name=os.path.basename(music),
                                    duration=us(md), type="extract_music", category_name="local",
                                    music_id=str(uuid.uuid4()), local_material_id="")
            for f in out.get("audio_fades", []):
                f.update(fade_in_duration=0, fade_out_duration=us(2.0) if i == len(pieces) - 1 else 0)
            seg["volume"] = vv; seg["last_nonzero_volume"] = vv
            mt["segments"].append(seg)

    D = B.D
    D["tracks"] = B.tracks
    D["duration"] = us(total)
    D["fps"] = float(fps)
    ratio = {(1920, 1080): "16:9", (1080, 1920): "9:16", (1080, 1080): "1:1", (1080, 1350): "4:5"}.get(
        (cw, ch), "original")
    D["canvas_config"] = {"ratio": ratio, "width": cw, "height": ch, "background": None}
    D["name"] = name
    return D, total


def target_file(proj, timeline):
    _, _, tl = timelines(proj)
    hit = [t for t in tl if t["name"] == timeline] or [t for t in tl if t["main"]]
    return hit[0]["file"] if hit else None


def load_base(proj, timeline):
    f = target_file(proj, timeline)
    if f and os.path.exists(f):
        try:
            return json.load(open(f, encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
    return None


def write(proj, timeline, D):
    if capcut_running():
        raise RuntimeError("CapCut dang mo - dong han CapCut (ca khay he thong) roi xuat lai.")
    pdir, _, tl = timelines(proj)
    hit = [t for t in tl if t["name"] == timeline] or [t for t in tl if t["main"]]
    if not hit:
        raise RuntimeError(f"Khong thay timeline {timeline!r} trong {proj}")
    t = hit[0]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    targets = [t["file"]] + ([os.path.join(pdir, "draft_content.json")] if t["main"] and t["id"] else [])
    data = json.dumps(D, ensure_ascii=False)
    for f in targets:
        if os.path.exists(f):
            shutil.copy2(f, f.replace("draft_content.json", f"draft_content.before-eventcut-{stamp}.json"))
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(data)
    # cap nhat thoi luong + gio sua trong draft_meta_info va root_meta_info
    now_us = int(time.time() * US)
    dur_us = int(D.get("duration") or 0)
    for mp in (os.path.join(pdir, "draft_meta_info.json"),):
        if os.path.exists(mp):
            try:
                m = json.load(open(mp, encoding="utf-8"))
                m["tm_draft_modified"] = now_us
                m["tm_duration"] = dur_us
                json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
            except Exception:
                pass
    rmi_path = os.path.join(config.CAPCUT_DRAFTS, "root_meta_info.json")
    if os.path.exists(rmi_path):
        try:
            rmi = json.load(open(rmi_path, encoding="utf-8"))
            for x in rmi.get("all_draft_store", []):
                if x.get("draft_name") == proj:
                    x["tm_draft_modified"] = now_us
                    x["tm_duration"] = dur_us
            json.dump(rmi, open(rmi_path, "w", encoding="utf-8"), ensure_ascii=False)
        except Exception:
            pass
    return [t["name"], targets]
