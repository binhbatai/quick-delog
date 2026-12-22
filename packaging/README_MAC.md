# Đóng gói Quick Delog cho macOS (.dmg — Apple Silicon & Intel)

Quick Delog đã hỗ trợ đầy đủ cả **Windows** và **macOS** (tăng tốc **Apple VideoToolbox** cho chip M1–M4 & Intel, hộp thoại chọn file Finder gốc, CapCut macOS tại `~/Movies/CapCut`, mở Finder, Antigravity & Claude Code trên macOS).

## 2 file bộ cài `.dmg` đầu ra
- `packaging/dist/QuickDelog_VerBeta_macOS_AppleSilicon_arm64.dmg` — dành cho **MacBook chip Apple (M1, M2, M3, M4)**
- `packaging/dist/QuickDelog_VerBeta_macOS_Intel_x86_64.dmg` — dành cho **MacBook chip Intel**

Mỗi file `.dmg` là bộ cài độc lập kèm sẵn Python 3.11, thư viện AI/Video và FFmpeg đúng kiến trúc CPU, kéo thả vào **Applications** là chạy.

---

## Cách 1: Build trực tiếp trên 1 máy MacBook (ra cả 2 bản cùng lúc)
Copy thư mục `EventCut` sang bất kỳ máy MacBook nào (chip Apple hay Intel đều được), mở **Terminal** và chạy:

```bash
cd /duong/dan/toi/EventCut
bash packaging/build_mac.sh all
```

- Muốn chỉ build bản Apple Silicon: `bash packaging/build_mac.sh arm64`
- Muốn chỉ build bản Intel: `bash packaging/build_mac.sh x86_64`

Kết quả `.dmg` sẽ nằm trong `packaging/dist/`.

---

## Cách 2: Build trên đám mây bằng GitHub Actions (không cần máy Mac)
1. Đưa thư mục `EventCut` lên một repo GitHub (có thể để Private).
2. Copy file `packaging/build-mac-dmg.yml` vào `.github/workflows/build-mac-dmg.yml`.
3. Vào tab **Actions** → chọn **Build Quick Delog macOS DMG (Apple Silicon + Intel)** → bấm **Run workflow**.
4. Sau khoảng 3–4 phút, tải 2 file `.dmg` ở mục **Artifacts**.

---

## Cách chạy nhanh từ mã nguồn trên MacBook (không cần đóng gói `.dmg`)
Bấm đúp file `run_mac.command` (lần đầu nhớ chuột phải → Mở, và cần máy có sẵn `ffmpeg` qua `brew install ffmpeg`).
