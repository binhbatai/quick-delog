# -*- coding: utf-8 -*-
"""Dong goi goi cap nhat nhanh quickdelog-patch.zip (~100KB) chi gom app/, assets/, skill/.
Chay: python packaging/make_patch.py"""
import os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(HERE, "dist")
OUT = os.path.join(DIST, "quickdelog-patch.zip")
SKIP_DIRS = {"__pycache__"}
SKIP_EXT = {".pyc", ".pyo"}


def main():
    os.makedirs(DIST, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for top in ("app", "assets", "skill"):
            base = os.path.join(ROOT, top)
            if not os.path.isdir(base):
                continue
            for dp, dn, fn in os.walk(base):
                dn[:] = [d for d in dn if d not in SKIP_DIRS]
                for f in fn:
                    if os.path.splitext(f)[1].lower() in SKIP_EXT:
                        continue
                    full = os.path.join(dp, f)
                    z.write(full, os.path.relpath(full, ROOT).replace("\\", "/"))
    kb = os.path.getsize(OUT) / 1024
    print(f"OK: {OUT} ({kb:.1f} KB)")


if __name__ == "__main__":
    main()
