# -*- coding: utf-8 -*-
"""Tao assets/capcut_seed.json: cac 'manh' segment CapCut da kiem chung (video, text, nhac) lay tu
template Dermyxis (KB8) + vat lieu LUT lay tu project '5 NAM'. Chay 1 lan (hoac khi CapCut doi phien ban)."""
import copy, glob, json, os, sys

LOCAL = os.environ["LOCALAPPDATA"]
TPL = os.path.expanduser(r"~/.claude/skills/dermyxis-talking-head-edit/assets/dermyxis_template.json")
DRAFTS = os.path.join(LOCAL, "CapCut", "User Data", "Projects", "com.lveditor.draft")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "capcut_seed.json")

T = json.load(open(TPL, encoding="utf-8"))
seed = {"pieces": {k: T["pieces"][k] for k in ("frame", "name_static", "music")}}

# bo HSL (giu mau goc) khoi manh video
fr = seed["pieces"]["frame"]
drop = [r for r, (k, _) in fr["mats"].items() if k in ("hsl",)]
for r in drop:
    fr["mats"].pop(r)
    fr["seg"]["extra_material_refs"].remove(r)

# tim 1 vat lieu LUT that trong cac draft
lut = None
for f in glob.glob(os.path.join(DRAFTS, "*", "**", "draft_content.json"), recursive=True):
    try:
        s = open(f, encoding="utf-8").read()
    except OSError:
        continue
    if '"type": "lut"' not in s and '"type":"lut"' not in s:
        continue
    d = json.loads(s)
    stack = [d]
    while stack and not lut:
        o = stack.pop()
        if isinstance(o, dict):
            if o.get("type") == "lut" and str(o.get("path", "")).lower().count(".cube"):
                lut = copy.deepcopy(o)
                break
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)
    if lut:
        print("LUT mau tu:", f)
        break
if not lut:
    sys.exit("Khong tim thay draft nao co LUT. Trong CapCut: gan 1 LUT bat ky cho 1 clip, luu, chay lai.")
seed["lut"] = lut
seed["empty_draft"] = None
# draft rong de lam nen
for f in glob.glob(os.path.join(DRAFTS, "*", "draft_content.before-*.json")):
    if os.path.getsize(f) < 20000:
        seed["empty_draft"] = json.load(open(f, encoding="utf-8"))
        print("Draft rong tu:", f)
        break
json.dump(seed, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print("OK", OUT)
