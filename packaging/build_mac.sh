#!/usr/bin/env bash
# Đóng gói Quick Delog thành bộ cài .dmg độc lập cho macOS:
#   - Apple Silicon (M1/M2/M3/M4): QuickDelog_VerBeta_macOS_AppleSilicon_arm64.dmg
#   - Intel (x86_64):              QuickDelog_VerBeta_macOS_Intel_x86_64.dmg
#
# Cách chạy trên macOS (1 máy Mac build được CẢ 2 bản):
#   bash packaging/build_mac.sh all      # Build cả Apple Silicon + Intel
#   bash packaging/build_mac.sh arm64    # Chỉ build Apple Silicon
#   bash packaging/build_mac.sh x86_64   # Chỉ build Intel

set -euo pipefail
trap 'echo "::error::build_mac.sh failed at line $LINENO: $BASH_COMMAND"' ERR

TARGET="${1:-all}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BUILD="$SCRIPT_DIR/build/mac"
CACHE="$SCRIPT_DIR/build/mac_cache"
DIST="$SCRIPT_DIR/dist"
APP_NAME="Quick Delog"
VERSION="VerBeta"
DEPS=(fastapi "uvicorn[standard]" "opencv-python-headless<5" numpy pillow anthropic)

log() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Script nay can chay tren macOS (hoac GitHub Actions macos-14) de tao .dmg va codesign."
  exit 1
fi

# Dam bao co uv de tai Python 3.11 doc lap + wheel theo dung kien truc CPU
if ! command -v uv >/dev/null 2>&1; then
  log "Cai dat uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

# Dam bao co Python 3.11 cua may host de uv pip install --target luon chay on dinh
uv python install 3.11
HOST_PY="$(uv python find 3.11)"
log "Host Python: $HOST_PY"

mkdir -p "$BUILD" "$CACHE" "$DIST"

# ------------------------------------------------------------------ 1. Tao AppIcon.icns
ICNS="$BUILD/AppIcon.icns"
make_icns() {
  local src_png="$SCRIPT_DIR/logo1024.png"
  if [[ ! -f "$src_png" ]]; then
    log "Tao logo1024.png tu logo.svg..."
    qlmanage -t -s 1024 -o "$BUILD" "$ROOT/app/static/logo.svg" >/dev/null 2>&1 || true
    if [[ -f "$BUILD/logo.svg.png" ]]; then
      src_png="$BUILD/logo.svg.png"
    else
      echo "Khong tim thay packaging/logo1024.png"; exit 1
    fi
  fi
  local iconset="$BUILD/AppIcon.iconset"
  rm -rf "$iconset" && mkdir -p "$iconset"
  for sz in 16 32 128 256 512; do
    sips -z "$sz" "$sz" "$src_png" --out "$iconset/icon_${sz}x${sz}.png" >/dev/null
    local sz2=$((sz * 2))
    sips -z "$sz2" "$sz2" "$src_png" --out "$iconset/icon_${sz}x${sz}@2x.png" >/dev/null
  done
  iconutil -c icns "$iconset" -o "$ICNS"
  log "Da tao icon: $ICNS"
}

# ------------------------------------------------------------------ 2. Tai static ffmpeg + ffprobe
fetch_ffmpeg() {
  local arch="$1" # arm64 | x86_64
  local riedl_arch="arm64"
  [[ "$arch" == "x86_64" ]] && riedl_arch="amd64"
  local cdir="$CACHE/ffmpeg_$arch"
  mkdir -p "$cdir"
  for bin in ffmpeg ffprobe; do
    if [[ ! -x "$cdir/$bin" ]]; then
      log "Tai $bin ($arch)..."
      local z="$cdir/${bin}.zip"
      curl -fL --retry 3 "https://ffmpeg.martin-riedl.de/redirect/latest/macos/${riedl_arch}/release/${bin}.zip" -o "$z" \
        || curl -fL --retry 3 "https://ffmpeg.martin-riedl.de/redirect/latest/macos/${riedl_arch}/snapshot/${bin}.zip" -o "$z"
      unzip -oq "$z" -d "$cdir"
      rm -f "$z"
      chmod +x "$cdir/$bin"
    fi
  done
}

# ------------------------------------------------------------------ 3. Build 1 kien truc -> .app -> .dmg
build_arch() {
  local arch="$1" # arm64 | x86_64
  local uv_arch py_spec uv_plat label dmg_name
  if [[ "$arch" == "arm64" ]]; then
    uv_arch="aarch64"
    py_spec="cpython-3.11-macos-aarch64-none"
    uv_plat="aarch64-apple-darwin"
    label="Apple Silicon (M1-M4)"
    dmg_name="QuickDelog_${VERSION}_macOS_AppleSilicon_arm64.dmg"
  else
    uv_arch="x86_64"
    py_spec="cpython-3.11-macos-x86_64-none"
    uv_plat="x86_64-apple-darwin"
    label="Intel (x86_64)"
    dmg_name="QuickDelog_${VERSION}_macOS_Intel_x86_64.dmg"
  fi

  log "=== BAT DAU BUILD: $label ==="
  local stage="$BUILD/stage_$arch"
  local app="$stage/${APP_NAME}.app"
  local res="$app/Contents/Resources"
  local macos="$app/Contents/MacOS"
  rm -rf "$stage"
  mkdir -p "$macos" "$res"

  # Chep code app
  log "[$arch] Chep ma nguon Quick Delog..."
  rsync -a --exclude '__pycache__' --exclude '*.pyc' "$ROOT/app" "$ROOT/assets" "$ROOT/skill" "$res/"

  # Tai va chep Python 3.11 doc lap dung kien truc (khong dung `uv python find` vi loi cross-arch)
  log "[$arch] Chuan bi Python 3.11 ($py_spec)..."
  local py_dir py_root=""
  py_dir="$(uv python dir)"
  uv python install "$py_spec" || true
  py_root="$(ls -d "${py_dir}"/cpython-3.11.*-macos-"${uv_arch}"-none 2>/dev/null | sort | tail -n 1 || true)"
  if [[ -n "$py_root" && -d "$py_root" ]]; then
    rsync -a --exclude '__pycache__' --exclude 'test' --exclude 'idle_test' --exclude 'idlelib' --exclude 'ensurepip' \
      "$py_root/" "$res/python/"
  else
    log "[$arch] Tai truc tiep python-build-standalone (${uv_plat})..."
    local py_cache="$CACHE/python_${arch}"
    if [[ ! -d "$py_cache/python" ]]; then
      mkdir -p "$py_cache"
      local py_url
      py_url="$(python3 -c "import json, urllib.request; rel=json.loads(urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest', headers={'User-Agent':'QuickDelog'})).read()); print(next(a['browser_download_url'] for a in rel['assets'] if a['name'].startswith('cpython-3.11.') and '${uv_plat}-install_only_stripped.tar.gz' in a['name']))")"
      curl -fL --retry 3 "$py_url" -o "$py_cache/python.tar.gz"
      tar -xzf "$py_cache/python.tar.gz" -C "$py_cache"
      rm -f "$py_cache/python.tar.gz"
    fi
    rsync -a --exclude '__pycache__' --exclude 'test' --exclude 'idle_test' --exclude 'idlelib' --exclude 'ensurepip' \
      "$py_cache/python/" "$res/python/"
  fi

  # Cai thu vien Python dung kien truc CPU dich (cross-platform wheel)
  local site_dir="$res/python/lib/python3.11/site-packages"
  mkdir -p "$site_dir"
  log "[$arch] Cai thu vien Python (${uv_plat})..."
  uv pip install --python "$HOST_PY" --target "$site_dir" --python-version 3.11 --python-platform "$uv_plat" --only-binary :all: --no-progress "${DEPS[@]}"

  # Chep ffmpeg + ffprobe dung kien truc
  fetch_ffmpeg "$arch"
  mkdir -p "$res/ffmpeg"
  cp "$CACHE/ffmpeg_$arch/ffmpeg" "$CACHE/ffmpeg_$arch/ffprobe" "$res/ffmpeg/"
  chmod +x "$res/ffmpeg/ffmpeg" "$res/ffmpeg/ffprobe"

  # Icon + Info.plist
  cp "$ICNS" "$res/AppIcon.icns"
  cat > "$app/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Quick Delog</string>
  <key>CFBundleDisplayName</key><string>Quick Delog</string>
  <key>CFBundleIdentifier</key><string>com.mediathaibinh.quickdelog</string>
  <key>CFBundleVersion</key><string>0.9.1</string>
  <key>CFBundleShortVersionString</key><string>Ver Beta (${arch})</string>
  <key>CFBundleExecutable</key><string>QuickDelog</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
EOF

  # Trinh khoi chay macOS: binary Mach-O nho goi launch.sh (giup codesign & Dock hoat dong chuan)
  cat > "$macos/launch.sh" <<'LAUNCHER'
#!/usr/bin/env bash
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
RES="$(cd "$HERE/../Resources" && pwd)"
DATA_DIR="$HOME/Movies/Quick Delog"
PORT="${QUICKDELOG_PORT:-8787}"
URL="http://127.0.0.1:${PORT}"

mkdir -p "$DATA_DIR/projects" "$DATA_DIR/luts" "$DATA_DIR/logs"
if [[ ! -f "$DATA_DIR/luts/README.txt" ]]; then
  echo "Bỏ file LUT .cube riêng của bạn vào thư mục này." > "$DATA_DIR/luts/README.txt"
fi

if curl -fsS --max-time 1 "$URL/api/info" >/dev/null 2>&1; then
  open "$URL"
  exit 0
fi

export QUICKDELOG_DATA="$DATA_DIR"
export QUICKDELOG_PORT="$PORT"
export PYTHONHOME="$RES/python"
export PATH="$RES/ffmpeg:$RES/python/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

nohup "$RES/python/bin/python3" -X utf8 "$RES/app/launch.py" >/dev/null 2>&1 &

for _ in $(seq 1 40); do
  if curl -fsS --max-time 1 "$URL/api/info" >/dev/null 2>&1; then
    open "$URL"
    exit 0
  fi
  sleep 0.5
done

osascript -e 'display alert "Quick Delog không khởi động được" message "Xem nhật ký tại ~/Movies/Quick Delog/logs/server.log" as critical'
LAUNCHER
  chmod +x "$macos/launch.sh" "$res/python/bin/python3" "$res/python/bin/python3.11" 2>/dev/null || true

  if command -v clang >/dev/null 2>&1; then
    cat > "$BUILD/launcher.c" <<'CSRC'
#include <libgen.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
int main(void) {
    char exe[PATH_MAX], dir[PATH_MAX], script[PATH_MAX];
    uint32_t sz = sizeof(exe);
    if (_NSGetExecutablePath(exe, &sz) != 0) return 1;
    strncpy(dir, exe, sizeof(dir) - 1);
    dir[sizeof(dir) - 1] = 0;
    snprintf(script, sizeof(script), "%s/launch.sh", dirname(dir));
    char *args[] = {"/bin/bash", script, NULL};
    execv("/bin/bash", args);
    return 1;
}
CSRC
    clang -arch "$arch" -O2 -o "$macos/QuickDelog" "$BUILD/launcher.c"
    chmod +x "$macos/QuickDelog"
  else
    mv "$macos/launch.sh" "$macos/QuickDelog"
  fi

  # Ky tung binary Mach-O roi ky bundle .app (tranh loi codesign --deep tren macOS 15)
  log "[$arch] Ky ad-hoc (codesign)..."
  chmod -R u+w "$app"
  xattr -cr "$app" || true
  find "$res" -type f \( -name "*.dylib" -o -name "*.so" \) -print0 | while IFS= read -r -d '' bin; do
    codesign --force --sign - "$bin" 2>/dev/null || true
  done
  for bin in "$res/ffmpeg/ffmpeg" "$res/ffmpeg/ffprobe" "$res/python/bin/python3.11" "$macos/QuickDelog"; do
    [[ -f "$bin" ]] && codesign --force --sign - "$bin" || true
  done
  codesign --force --sign - "$app" || true

  # Chuan bi noi dung DMG (keo-tha vao Applications + huong dan)
  ln -s /Applications "$stage/Applications"
  cat > "$stage/HUONG_DAN_CAI_DAT.txt" <<EOF
Quick Delog — Ver Beta ($label)
BY MEDIA THÁI BÌNH

CÁCH CÀI ĐẶT:
1. Kéo "Quick Delog.app" thả vào thư mục "Applications".
2. Lần mở đầu tiên trên macOS:
   - Mở thư mục Applications, NHẤP CHUỘT PHẢI vào "Quick Delog" -> chọn "Mở" (Open) -> xác nhận "Mở".
   - (Hoặc vào System Settings -> Privacy & Security -> kéo xuống bấm "Open Anyway").
3. Từ lần sau chỉ cần bấm đúp Quick Delog trong Applications / Launchpad.
   App mở trình duyệt tại http://127.0.0.1:8787 — tắt app ở mục Cài đặt -> Tắt Quick Delog.

THƯ MỤC DỮ LIỆU (trên máy Mac):
  ~/Movies/Quick Delog/projects/   dự án, proxy, file xuất
  ~/Movies/Quick Delog/luts/       bỏ thêm LUT .cube riêng vào đây
  ~/Movies/Quick Delog/logs/       nhật ký khi cần kiểm tra lỗi
EOF

  # Tao file .dmg nen UDZO (thu lai toi da 5 lan tranh loi Resource busy cua Spotlight tren macOS 15)
  local out_dmg="$DIST/$dmg_name"
  rm -f "$out_dmg"
  log "[$arch] Dong goi DMG -> $out_dmg"
  local ok=0
  for attempt in 1 2 3 4 5; do
    if hdiutil create -volname "Quick Delog ($arch)" -srcfolder "$stage" -ov -format UDZO "$out_dmg"; then
      ok=1
      break
    fi
    log "[$arch] hdiutil ban (lan $attempt/5), thu lai sau 5s..."
    sleep 5
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "::error::hdiutil create failed after 5 attempts for $arch"
    exit 1
  fi
  local mb
  mb="$(du -m "$out_dmg" | cut -f1)"
  log "XONG [$arch]: $out_dmg (${mb} MB)"
}

make_icns

case "$TARGET" in
  arm64)  build_arch arm64 ;;
  x86_64) build_arch x86_64 ;;
  all)    build_arch arm64; build_arch x86_64 ;;
  *)      echo "Dung: bash packaging/build_mac.sh [all|arm64|x86_64]"; exit 1 ;;
esac

log "Hoan tat! Cac file .dmg nam tai: $DIST"
