# -*- coding: utf-8 -*-
"""Cau noi voi Claude Code: app ghi 'goi viec' (BRIEF.md + candidates.json + contact sheets),
Claude Code (skill /eventcut) doc anh, ghi selection.json / recap_plan.json, app nap lai."""
import json, os, time
from . import project

SEL_SCHEMA = """{
  "summary": "1-2 cau ve dien bien su kien",
  "complete": true,                    // true = items la danh sach DAY DU; canh khong co ten se bi bo
  "items": [
    {"id": "C012", "keep": true, "label": "Trao giai", "rating": 4,
     "in": 12.3, "out": 16.0,          // tuy chon: chinh diem cat (giay, trong clip goc, nam trong seg_in..seg_out)
     "note": "ly do ngan"}
  ]
}"""

RECAP_SCHEMA = """{
  "title": "TEN SU KIEN", "subtitle": "Ngay - dia diem",
  "items": [
    {"cand": "C003", "in": 4.0, "out": 6.0, "audio": "music"},
    {"cand": "C045", "in": 10.2, "out": 16.8, "audio": "source", "text": "Phat bieu khai mac", "sub": "Ong A - CEO"}
  ]
}"""


def _hms(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


def write_package(st):
    d = project.pdir(st["name"], "claude")
    os.makedirs(d, exist_ok=True)
    cm = {c["id"]: c for c in st["clips"]}
    rows = []
    for c in st["candidates"]:
        if c.get("status") == "manual":
            continue
        cl = cm.get(c["clip"], {})
        rows.append({
            "id": c["id"], "time": _hms(c["time"]), "clip": cl.get("name"), "camera": cl.get("camera"),
            "in": c["in"], "out": c["out"], "seg_in": c["seg_in"], "seg_out": c["seg_out"],
            "clip_dur": cl.get("duration"), "quality": c["quality"], "shake": c["shake"], "sharp": c["sharp"],
            "exposure": c["exposure"], "pan": c["pan"], "audio_db": c["audio_db"], "loud": c["loud"],
            "auto": c["status"], "reason": c["reason"], "dup_of": c["dup_of"], "group": c.get("group"),
            "frames": [os.path.join(project.pdir(st["name"], "frames"), f) for f in c["frames"]],
        })
    json.dump(rows, open(os.path.join(d, "candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sheets = sorted(f for f in os.listdir(project.pdir(st["name"], "sheets")) if f.startswith("sheet_"))
    r = st["recap"]
    brief = f"""# EventCut - goi viec cho Claude Code
Su kien: **{st['name']}** - {len(st['clips'])} clip, {len(rows)} khoanh khac (candidate).
Thu muc du an: `{project.pdir(st['name'])}`

## Du lieu
- `claude/candidates.json`: moi khoanh khac co id, gio quay, clip goc, in/out (giay trong clip), bien doan (seg_in/seg_out),
  chi so 0..1 (quality cao=tot; shake cao=rung; sharp cao=net; exposure cao=dung sang; pan cao=lia nhanh),
  audio_db, loud (vo tay/ho reo), auto = pick | dup (giong {{dup_of}}) | reject (reason).
- Contact sheet (24 o/anh, moi o 3 khung dau-giua-cuoi, vien xanh=chon, vang=trung, do=loai):
{chr(10).join('  - `sheets/' + s + '`' for s in sheets)}

## Viec 1 - chon canh -> ghi `claude/selection.json`
Xem TAT CA contact sheet. Voi moi nhom canh giong nhau chi giu 1 canh dep nhat (net, on dinh, bo cuc, bieu cam).
Neu cung chu the nhung HANH DONG hoac GOC MAY khac -> giu ca hai. Bo canh rung/mo/che khuat/nguoi di ngang ong kinh.
Gan nhan ngan bang tieng Viet (Don khach, Check-in, Decor, San khau, MC, Phat bieu, Trao giai, Chup anh, Tiec, Khan gia...).
Chi can liet ke cac id muon doi so voi 'auto' cung duoc, nhung tot nhat liet ke het canh keep=true.
Schema:
```json
{SEL_SCHEMA}
```

## Viec 2 - kich ban recap -> ghi `claude/recap_plan.json`
Muc tieu: {r.get('duration')}s, khung {r.get('aspect')}, nhac: {r.get('music') or '(chua chon)'}.
Cau truc goi y: mo canh toan/decor -> don khach -> khoanh khac chinh (theo thu tu thoi gian) -> 1-3 soundbite
(audio:"source", 3-7s, cau noi hay) -> trao giai/cao trao -> khoanh khac cam xuc/khan gia -> ket.
Canh b-roll 1.5-3s (app tu khop nhip nhac). Chi dung id co trong candidates.json, in/out nam trong seg_in..seg_out.
Schema:
```json
{RECAP_SCHEMA}
```
Xong thi bao nguoi dung bam **"Nap ket qua Claude"** trong app.
"""
    open(os.path.join(d, "BRIEF.md"), "w", encoding="utf-8").write(brief)
    return os.path.join(d, "BRIEF.md")


def command(st, task="select"):
    return f'/eventcut {task} "{project.pdir(st["name"])}"'


def _load(p):
    with open(p, encoding="utf-8") as f:
        txt = f.read()
    # cho phep comment // trong json Claude viet
    import re
    txt = re.sub(r"^\s*//.*$", "", txt, flags=re.M)
    txt = re.sub(r"(?<![:\"\w])//[^\n\"]*$", "", txt, flags=re.M)
    return json.loads(txt)


def apply_selection(st):
    p = project.pdir(st["name"], "claude", "selection.json")
    if not os.path.exists(p):
        raise FileNotFoundError("Chua co claude/selection.json - hay chay /eventcut select trong Claude Code.")
    sel = _load(p)
    by = {c["id"]: c for c in st["candidates"]}
    n = 0
    listed = set()
    for it in sel.get("items", []):
        c = by.get(it.get("id"))
        if not c:
            continue
        listed.add(c["id"])
        c["final"] = bool(it.get("keep", True))
        c["label"] = it.get("label", c.get("label", ""))
        c["note"] = it.get("note", "")
        c["rating"] = it.get("rating")
        if "in" in it and "out" in it:
            a = max(c["seg_in"], float(it["in"])); b = min(c["seg_out"], float(it["out"]))
            if b - a >= 0.5:
                c["in_f"], c["out_f"] = round(a, 2), round(b, 2)
        n += 1
    # neu Claude liet ke day du keep=true thi canh khong duoc nhac den = bo
    if sel.get("complete", False) and any(i.get("keep", True) for i in sel.get("items", [])):
        for c in st["candidates"]:
            if c["id"] not in listed and c.get("final") is None:
                c["final"] = False
    st["claude_summary"] = sel.get("summary", "")
    return n
