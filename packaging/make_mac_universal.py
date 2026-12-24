# -*- coding: utf-8 -*-
"""Dong goi QuickDelog_macOS_Universal.zip (~1.5 MB) chay tren CA MacBook chip Apple (M1-M4) lan Intel.
Chay duoc tren moi he dieu hanh (Windows / Linux / macOS) - khong can may Mac de build.
Chay: python packaging/make_mac_universal.py"""
import io, os, struct, zipfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(HERE, "dist")
OUT = os.path.join(DIST, "QuickDelog_macOS_Universal.zip")
SKIP_DIRS = {"__pycache__"}
SKIP_EXT = {".pyc", ".pyo"}


def make_icns_bytes(png_path):
    """Tao file Apple .icns chuan (chua cac kich thuoc PNG tu 32px den 1024px) bang thuan Python."""
    im = Image.open(png_path).convert("RGBA")
    # OSType -> pixel size (chuan Apple ICNS PNG chunks)
    specs = [
        (b"ic11", 32),    # 16x16@2x
        (b"ic12", 64),    # 32x32@2x
        (b"ic07", 128),   # 128x128
        (b"ic13", 256),   # 128x128@2x
        (b"ic08", 256),   # 256x256
        (b"ic14", 512),   # 256x256@2x
        (b"ic09", 512),   # 512x512
        (b"ic10", 1024),  # 512x512@2x
    ]
    chunks = []
    for tag, sz in specs:
        buf = io.BytesIO()
        im.resize((sz, sz), Image.Resampling.LANCZOS).save(buf, format="PNG", optimize=True)
        raw = buf.getvalue()
        chunks.append(tag + struct.pack(">I", 8 + len(raw)) + raw)
    body = b"".join(chunks)
    return b"icns" + struct.pack(">I", 8 + len(body)) + body


INFO_PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Quick Delog</string>
  <key>CFBundleDisplayName</key><string>Quick Delog</string>
  <key>CFBundleIdentifier</key><string>com.mediathaibinh.quickdelog</string>
  <key>CFBundleVersion</key><string>0.9.3</string>
  <key>CFBundleShortVersionString</key><string>Ver Beta (Universal)</string>
  <key>CFBundleExecutable</key><string>QuickDelog</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
"""

SETUP_RUNTIME_SH = r"""#!/usr/bin/env bash
set -euo pipefail

RES="$1"
DATA_DIR="$HOME/Movies/Quick Delog"
RUNTIME="$DATA_DIR/.runtime"
PORT="${QUICKDELOG_PORT:-8787}"
URL="http://127.0.0.1:${PORT}"
ARCH="$(uname -m)"
if [[ "$ARCH" == "arm64" ]]; then
  CHIP="Apple Silicon (M1-M4)"
  RIEDL="arm64"
else
  CHIP="Intel (x86_64)"
  RIEDL="amd64"
fi

clear || true
echo "=========================================================="
echo "  Quick Delog — BY MEDIA THAI BINH"
echo "  Cai dat moi truong lan dau cho MacBook chip: $CHIP"
echo "  (Chi chay 1 lan duy nhat, mat khoang 30-60 giay)"
echo "=========================================================="
echo ""

mkdir -p "$DATA_DIR/projects" "$DATA_DIR/luts" "$DATA_DIR/logs" "$RUNTIME/ffmpeg"
if [[ ! -f "$DATA_DIR/luts/README.txt" ]]; then
  echo "Bo file LUT .cube rieng cua ban vao thu muc nay." > "$DATA_DIR/luts/README.txt"
fi

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

if ! command -v uv >/dev/null 2>&1; then
  echo "[1/3] Dang tai trinh cai dat uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

if [[ ! -x "$RUNTIME/.venv/bin/python" ]]; then
  echo "[2/3] Dang tai Python 3.11 va thu vien cho $CHIP..."
  uv venv --python 3.11 "$RUNTIME/.venv"
  uv pip install --python "$RUNTIME/.venv/bin/python" --only-binary :all: \
    fastapi "uvicorn[standard]" "opencv-python-headless<5" numpy pillow anthropic
fi

for bin in ffmpeg ffprobe; do
  if [[ ! -x "$RUNTIME/ffmpeg/$bin" ]]; then
    echo "[3/3] Dang tai $bin ban goc cho $CHIP..."
    z="$RUNTIME/ffmpeg/${bin}.zip"
    curl -fL --retry 3 "https://ffmpeg.martin-riedl.de/redirect/latest/macos/${RIEDL}/release/${bin}.zip" -o "$z" \
      || curl -fL --retry 3 "https://ffmpeg.martin-riedl.de/redirect/latest/macos/${RIEDL}/snapshot/${bin}.zip" -o "$z"
    unzip -oq "$z" -d "$RUNTIME/ffmpeg"
    rm -f "$z"
    chmod +x "$RUNTIME/ffmpeg/$bin"
    xattr -cr "$RUNTIME/ffmpeg/$bin" 2>/dev/null || true
    codesign --force --sign - "$RUNTIME/ffmpeg/$bin" 2>/dev/null || true
  fi
done

echo ""
echo "Cai dat hoan tat! Dang mo Quick Delog..."
export QUICKDELOG_DATA="$DATA_DIR"
export QUICKDELOG_PORT="$PORT"
export PATH="$RUNTIME/ffmpeg:$RUNTIME/.venv/bin:$PATH"

if ! curl -fsS --max-time 1 "$URL/api/info" >/dev/null 2>&1; then
  nohup "$RUNTIME/.venv/bin/python" -X utf8 "$RES/app/launch.py" >/dev/null 2>&1 &
  for _ in $(seq 1 40); do
    if curl -fsS --max-time 1 "$URL/api/info" >/dev/null 2>&1; then
      break
    fi
    sleep 0.5
  done
fi

open "$URL"
echo "Da mo Quick Delog tai $URL — ban co the dong cua so Terminal nay."
"""

LAUNCHER_SH = r"""#!/usr/bin/env bash
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
RES="$(cd "$HERE/../Resources" && pwd)"
DATA_DIR="$HOME/Movies/Quick Delog"
RUNTIME="$DATA_DIR/.runtime"
PORT="${QUICKDELOG_PORT:-8787}"
URL="http://127.0.0.1:${PORT}"

mkdir -p "$DATA_DIR/projects" "$DATA_DIR/luts" "$DATA_DIR/logs"
if [[ ! -f "$DATA_DIR/luts/README.txt" ]]; then
  echo "Bo file LUT .cube rieng cua ban vao thu muc nay." > "$DATA_DIR/luts/README.txt"
fi

if curl -fsS --max-time 1 "$URL/api/info" >/dev/null 2>&1; then
  open "$URL"
  exit 0
fi

# Lan dau chua co Python/FFmpeg -> mo Terminal chay tu dong cai dat 1 lan duy nhat
if [[ ! -x "$RUNTIME/.venv/bin/python" || ! -x "$RUNTIME/ffmpeg/ffmpeg" || ! -x "$RUNTIME/ffmpeg/ffprobe" ]]; then
  osascript -e "tell application \"Terminal\"
    activate
    do script \"bash \\\"$HERE/setup_runtime.sh\\\" \\\"$RES\\\"\"
  end tell"
  exit 0
fi

export QUICKDELOG_DATA="$DATA_DIR"
export QUICKDELOG_PORT="$PORT"
export PATH="$RUNTIME/ffmpeg:$RUNTIME/.venv/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

nohup "$RUNTIME/.venv/bin/python" -X utf8 "$RES/app/launch.py" >/dev/null 2>&1 &

for _ in $(seq 1 40); do
  if curl -fsS --max-time 1 "$URL/api/info" >/dev/null 2>&1; then
    open "$URL"
    exit 0
  fi
  sleep 0.5
done

osascript -e 'display alert "Quick Delog không khởi động được" message "Xem nhật ký tại ~/Movies/Quick Delog/logs/server.log" as critical'
"""

INSTALL_CMD = r"""#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$DIR/Quick Delog.app"
DEST="/Applications/Quick Delog.app"

echo "=========================================="
echo "  Cai dat Quick Delog cho MacBook"
echo "  BY MEDIA THAI BINH"
echo "=========================================="

if [[ ! -d "$SRC" ]]; then
  echo "Khong tim thay Quick Delog.app canh file nay."
  read -r -p "Nhan Enter de dong..."
  exit 1
fi

echo "Go chan bao mat macOS (quarantine)..."
xattr -cr "$SRC" 2>/dev/null || true

if [[ -w "/Applications" ]]; then
  rm -rf "$DEST"
  cp -R "$SRC" "$DEST"
  APP_PATH="$DEST"
else
  mkdir -p "$HOME/Applications"
  APP_PATH="$HOME/Applications/Quick Delog.app"
  rm -rf "$APP_PATH"
  cp -R "$SRC" "$APP_PATH"
fi

xattr -cr "$APP_PATH" 2>/dev/null || true
chmod +x "$APP_PATH/Contents/MacOS/QuickDelog" "$APP_PATH/Contents/MacOS/setup_runtime.sh"
echo "Da cai dat Quick Delog vao: $APP_PATH"
echo "Dang mo Quick Delog..."
open "$APP_PATH"
"""

GUIDE_TXT = """Quick Delog — Bản MacBook (Hỗ trợ CẢ chip Apple M1/M2/M3/M4 & chip Intel)
BY MEDIA THÁI BÌNH

CÁCH CÀI ĐẶT NHANH (chỉ làm 1 lần):
1. Giải nén file QuickDelog_macOS_Universal.zip (nếu chưa giải nén).
2. NHẤP CHUỘT PHẢI vào file "CaiDat_Va_Mo_QuickDelog.command" -> chọn "Mở" (Open) -> bấm "Mở".
   (Nếu macOS hiện cảnh báo bảo mật: vào System Settings -> Privacy & Security -> kéo xuống bấm "Open Anyway").
3. Ở lần mở đầu tiên, cửa sổ Terminal sẽ tự động tải Python 3.11 + FFmpeg đúng loại chip MacBook của bạn (mất khoảng 30-60 giây, cần có mạng Internet).
4. Xong app sẽ tự mở tại http://127.0.0.1:8787!

TỪ LẦN SAU:
- Mở "Quick Delog" ngay trong Applications / Launchpad (mở trong 2 giây, không cần mạng).
- Cập nhật bản mới: vào mục Cài đặt -> bấm "Kiểm tra cập nhật" -> "Cập nhật nhanh".
- Tắt app: vào Cài đặt -> bấm "Tắt Quick Delog".

THƯ MỤC DỮ LIỆU TRÊN MAC:
  ~/Movies/Quick Delog/projects/   dự án, proxy, video đã xuất
  ~/Movies/Quick Delog/luts/       file LUT .cube bạn thêm vào
"""


def write_zip_file(z, arcname, data, mode=0o644):
    if isinstance(data, str):
        data = data.replace("\r\n", "\n").encode("utf-8")
    zi = zipfile.ZipInfo(arcname)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.create_system = 3  # Unix (giu nguyen quyen +x tren macOS)
    zi.external_attr = (0o100000 | mode) << 16
    z.writestr(zi, data)


def main():
    os.makedirs(DIST, exist_ok=True)
    icns = make_icns_bytes(os.path.join(HERE, "logo1024.png"))
    base = "QuickDelog_macOS"
    app = f"{base}/Quick Delog.app"

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        write_zip_file(z, f"{app}/Contents/Info.plist", INFO_PLIST, 0o644)
        write_zip_file(z, f"{app}/Contents/Resources/AppIcon.icns", icns, 0o644)
        write_zip_file(z, f"{app}/Contents/MacOS/QuickDelog", LAUNCHER_SH, 0o755)
        write_zip_file(z, f"{app}/Contents/MacOS/setup_runtime.sh", SETUP_RUNTIME_SH, 0o755)
        write_zip_file(z, f"{base}/CaiDat_Va_Mo_QuickDelog.command", INSTALL_CMD, 0o755)
        write_zip_file(z, f"{base}/HUONG_DAN_CAI_DAT_MAC.txt", GUIDE_TXT, 0o644)

        for top in ("app", "assets", "skill"):
            src_top = os.path.join(ROOT, top)
            if not os.path.isdir(src_top):
                continue
            for dp, dn, fn in os.walk(src_top):
                dn[:] = [d for d in dn if d not in SKIP_DIRS]
                for f in fn:
                    if os.path.splitext(f)[1].lower() in SKIP_EXT:
                        continue
                    full = os.path.join(dp, f)
                    rel = os.path.relpath(full, ROOT).replace("\\", "/")
                    with open(full, "rb") as fh:
                        write_zip_file(z, f"{app}/Contents/Resources/{rel}", fh.read(), 0o644)

    mb = os.path.getsize(OUT) / 1e6
    print(f"OK: {OUT} ({mb:.2f} MB)")


if __name__ == "__main__":
    main()
