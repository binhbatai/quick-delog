# -*- coding: utf-8 -*-
"""Quet footage, doc metadata (ffprobe + XML Sony), xac dinh may quay, gio quay, gamma."""
import datetime as dt, hashlib, json, os, re, subprocess
from . import config, color


def probe(path):
    r = subprocess.run([config.FFPROBE, "-v", "error", "-probesize", "1000000", "-analyzeduration", "0",
                        "-show_format", "-show_streams", "-of", "json", path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", **config.NO_WIN)
    try:
        return json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        return {}


def sony_xml(path):
    """Sony: C0001.MP4 -> C0001M01.XML (cung thu muc). Tra ve noi dung XML hoac ''."""
    base, _ = os.path.splitext(path)
    for cand in (base + "M01.XML", base + "M01.xml", base + ".XML", base + ".xml"):
        if os.path.exists(cand):
            try:
                return open(cand, encoding="utf-8", errors="replace").read()
            except OSError:
                pass
    return ""


def embedded_text(path, head_n=256 * 1024, tail_n=1024 * 1024):
    """Doc dau + cuoi file de tim XML/chuoi metadata nhung trong file (Sony de XML o cuoi file)."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(head_n)
            tail = b""
            if size > head_n:
                f.seek(max(head_n, size - tail_n))
                tail = f.read(tail_n)
            txt = (head + tail).decode("latin-1")
            if "CaptureGamma" not in txt and "NonRealTimeMeta" not in txt and size > 16 * 1024 * 1024:
                f.seek(max(head_n, size - 8 * 1024 * 1024))
                txt += f.read(8 * 1024 * 1024 - tail_n).decode("latin-1")
        return txt
    except OSError:
        return ""


def _xml_attr(xml, tag, attr="value"):
    m = re.search(r"<%s[^>]*\b%s=\"([^\"]*)\"" % (tag, attr), xml)
    return m.group(1) if m else ""


def _parse_time(s):
    if not s:
        return None
    s = s.strip().replace("Z", "")
    s = re.sub(r"([+-]\d\d):?(\d\d)$", "", s)  # bo mui gio: giu gio hien tren may quay
    s = s.split(".")[0]
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(s, fmt).timestamp()
        except ValueError:
            pass
    return None


def clip_id(path):
    st = os.stat(path)
    h = hashlib.md5(f"{os.path.abspath(path).lower()}|{st.st_size}".encode("utf-8")).hexdigest()[:10]
    return h


def scan(sources):
    files = []
    for src in sources:
        if os.path.isfile(src):
            files.append(src)
            continue
        for dp, dn, fn in os.walk(src):
            dn[:] = [d for d in dn if not d.startswith(".") and d.upper() not in ("THMBNL", "SUB", "TAKE")]
            for f in fn:
                if os.path.splitext(f)[1].lower() in config.VIDEO_EXT and not f.startswith("._"):
                    files.append(os.path.join(dp, f))
    return sorted(set(files))


def read_clip(path):
    j = probe(path)
    vs = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None)
    if not vs:
        return None
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    fmt = j.get("format", {})
    tags = {k.lower(): v for k, v in (fmt.get("tags") or {}).items()}
    vtags = {k.lower(): v for k, v in (vs.get("tags") or {}).items()}
    xml = sony_xml(path)
    emb = "" if xml else embedded_text(path)
    meta_txt = xml or emb

    w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
    rot = 0
    for sd in vs.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    if "rotate" in vtags:
        rot = int(vtags["rotate"])
    if abs(rot) == 90:
        w, h = h, w
    try:
        num, den = vs.get("avg_frame_rate", "0/1").split("/")
        fps = float(num) / float(den) if float(den) else 0
    except Exception:
        fps = 0
    dur = float(fmt.get("duration") or vs.get("duration") or 0)
    size = os.path.getsize(path)
    # Toc do bit goc (Mbps) - uu tien video stream, fallback format / kich thuoc file
    br_bps = 0.0
    for cand_br in (vs.get("bit_rate"), fmt.get("bit_rate")):
        try:
            if cand_br and float(cand_br) > 0:
                br_bps = float(cand_br)
                break
        except (TypeError, ValueError):
            pass
    if not br_bps and dur > 0:
        br_bps = size * 8.0 / dur
    bitrate_mbps = round(br_bps / 1_000_000.0, 1) if br_bps else 0.0

    # May quay
    make = _xml_attr(meta_txt, "Device", "manufacturer") or tags.get("com.apple.quicktime.make") or tags.get("make", "")
    model = _xml_attr(meta_txt, "Device", "modelName") or tags.get("com.apple.quicktime.model") or tags.get("model", "")
    if not model and "DJI" in emb[:200000]:
        make, model = "DJI", "DJI"
    if not model:
        model = os.path.basename(os.path.dirname(path)) or "Camera"

    # Gio quay (gio hien tren may)
    t = (_parse_time(_xml_attr(meta_txt, "CreationDate")) or
         _parse_time(tags.get("com.apple.quicktime.creationdate", "")) or
         _parse_time(tags.get("creation_time", "")) or os.path.getmtime(path))

    prof = color.detect_profile(meta_txt, vs, tags)
    return {
        "id": clip_id(path), "path": os.path.abspath(path), "name": os.path.basename(path),
        "folder": os.path.dirname(os.path.abspath(path)), "size": size,
        "width": w, "height": h, "rotation": rot, "fps": round(fps, 3), "duration": round(dur, 3),
        "bitrate": bitrate_mbps,
        "vcodec": vs.get("codec_name"), "pix_fmt": vs.get("pix_fmt"),
        "bit_depth": int(vs.get("bits_per_raw_sample") or (10 if "10" in (vs.get("pix_fmt") or "") else 8)),
        "has_audio": bool(a), "make": make, "model": model,
        "camera": f"{make} {model}".strip(), "start": t,
        "profile": prof,  # {gamma, gamut, label, is_log, source}
        "lut": None, "proxy": None, "status": "new",
    }
