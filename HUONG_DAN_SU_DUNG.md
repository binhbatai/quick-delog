# Quick Delog — Bản Giới Thiệu & Hướng Dẫn Sử Dụng

> **Phiên bản:** `v0.9.5` (Ver Beta) · **Phát triển bởi:** **MEDIA THÁI BÌNH**
> **Trang tải & cập nhật chính thức:** https://github.com/binhbatai/quick-delog/releases

---

## 1. Giới thiệu tổng quan

**Quick Delog** là phần mềm xử lý tiền kỳ footage sự kiện chạy cục bộ trên máy tính (**Windows** & **macOS**), được phát triển bởi **Media Thái Bình** nhằm rút ngắn tối đa thời gian từ lúc chép thẻ nhớ đến khi có file màu chuẩn hoặc timeline sẵn sàng dựng trong CapCut.

### Những vấn đề Quick Delog giải quyết
- **Footage quay Log (xám, nhạt màu)** khó xem và khó chọn cảnh → App tự đọc metadata từ máy quay (Sony XML, Canon, DJI, Apple…) để nhận diện `S-Log3`, `C-Log3`, `D-Log M`, `Apple Log`, `HLG`… và đề xuất **LUT Rec.709** chuẩn ngay lập tức.
- **Video quay dọc 9:16 bị nằm ngang 16:9** (do máy quay không tự ghi thẻ xoay) → Xoay ngay trong mục Footage, giữ **100% chất lượng gốc** (xuất Lossless `-c copy` ~1 giây hoặc xoay + áp màu trong 1 lần xuất duy nhất).
- **Video thu mic 1 kênh (chỉ có tiếng tai Trái hoặc tai Phải)** → Bật **Fill Audio (`Trái → Phải` hoặc `Phải → Trái`)** nghe thử trực tiếp và xuất ra âm thanh đều cả 2 tai.
- **File 4K 10-bit nặng, giật lag khi lọc cảnh** → Tạo **Proxy 540p** siêu nhanh bằng **Card GPU** (`NVIDIA NVENC` trên Windows / `Apple VideoToolbox` trên Mac), hỗ trợ cắt chọn cảnh mượt mà và tự động giới hạn dung lượng ổ cứng.
- **Xuất thủ công mất công chỉnh thông số** → Chế độ **Tự động khớp thông số file gốc (H.264 · MP4)** giữ nguyên độ phân giải, FPS và bitrate gốc; hoặc **tạo mới Project CapCut** gắn sẵn từng clip, góc xoay và LUT.

### Điểm nổi bật
- **An toàn tuyệt đối cho dữ liệu:** Mọi thao tác xóa clip, xoay video, áp LUT, cắt cảnh **không bao giờ sửa hay xóa file gốc** trên ổ đĩa.
- **Hoạt động 100% không cần AI** (và sẵn sàng kết nối tùy chọn **Antigravity**, **Claude Code**, hoặc **Claude API** nếu muốn AI tự lọc cảnh / viết kịch bản Recap).
- **Cập nhật 1 chạm:** Tích hợp kiểm tra và tải bản cập nhật tự động ngay trong mục **Cài đặt**.
- **Giao diện song ngữ** Tiếng Việt / English, 3 chủ đề màu (*Đỏ đô*, *Xám than*, *Sáng*), giải thích nhanh (tooltip) khi rê chuột vào bất kỳ nút nào.

---

## 2. Quy trình làm việc nhanh

```mermaid
flowchart LR
    A["1. Footage<br/>Nhập video · Xoay · Fill Audio"] --> B{"Cần gấp?"}
    B -- "Có (1 chạm)" --> Q["⚡ Delog nhanh<br/>Xuất MP4 chuẩn gốc"]
    B -- "Chỉnh màu & lọc" --> C["2. Màu & LUT<br/>Soi màu · Thêm .cube"]
    C --> D{"Cần cắt lọc?"}
    D -- "Xuất nguyên clip" --> F["5. Xuất<br/>MP4 / Project CapCut"]
    D -- "Cắt đoạn đẹp" --> E["3. Chọn cảnh<br/>Thủ công / AI"]
    E --> R["4. Recap AI (Beta)<br/>Ghép theo nhịp nhạc"]
    E --> F
    R --> F
```

---

## 3. Cài đặt & Cập nhật

### Trên Windows (Windows 10 / 11 — 64-bit)
1. Tải tệp **`QuickDelog_Setup_VerBeta.exe`** từ mục [Releases trên GitHub](https://github.com/binhbatai/quick-delog/releases/latest).
2. Nhấp đúp chạy bộ cài (không cần quyền Administrator; mặc định cài vào `D:\QuickDelog` nếu máy có ổ `D:`).
3. Mở phần mềm từ biểu tượng **Quick Delog** trên màn hình Desktop — trình duyệt tự mở giao diện tại `http://127.0.0.1:8787`.

### Trên macOS (MacBook chip Apple M1–M4 & chip Intel)
1. Tải tệp **`QuickDelog_macOS_Universal.zip`** từ mục [Releases trên GitHub](https://github.com/binhbatai/quick-delog/releases/latest).
2. Giải nén và kéo **`Quick Delog.app`** vào thư mục **Applications** (`/Applications`).
3. **Lần mở đầu tiên:** Nhấp chuột phải vào `Quick Delog.app` → chọn **Open** (hoặc vào *System Settings → Privacy & Security → Open Anyway*). Ứng dụng sẽ tự tải môi trường Python + FFmpeg chuẩn theo chip máy Mac của bạn (chỉ mất ~1–2 phút lần đầu, các lần sau mở ngay lập tức).

### Cập nhật lên phiên bản mới
- Vào tab **⚙ Cài đặt** → mục **Giới thiệu** → bấm **`↻ Kiểm tra cập nhật`** → nếu có bản mới, bấm **`⬇ Cập nhật nhanh`** để app tự tải, cập nhật và khởi động lại.

---

## 4. Hướng dẫn sử dụng chi tiết từng bước

### Thanh tiêu đề (Header)
- **Chọn sự kiện:** Chuyển đổi giữa các dự án sự kiện.
- **`✎` / `🗑` / `+ Sự kiện mới`:** Đổi tên, xóa sự kiện (chỉ xóa dự án & proxy tạm, giữ nguyên video gốc), hoặc tạo sự kiện mới.
- **`? Hướng dẫn`:** Mở bảng hướng dẫn nhanh bất cứ lúc nào.
- **Đèn trạng thái phần cứng (`Card GPU: ...` hoặc `CPU`):** Hiển thị card đồ họa đang dùng (ví dụ `Card GPU: NVIDIA GeForce RTX 3060` hoặc `Apple M...`). Đèn sẽ **phát sáng và nhấp nháy** khi phần mềm đang dùng GPU/CPU để tạo proxy hoặc xuất video.

---

### Bước 1 · `1 Footage` — Nhập, xem file gốc, xoay video & Fill Audio

1. **Nhập video:**
   - Cách nhanh nhất: **kéo thả** trực tiếp 1 hoặc nhiều video (`.mp4`, `.mov`, `.mxf`, `.mkv`…) từ máy tính vào bất kỳ đâu trên cửa sổ phần mềm.
   - Hoặc bấm nút **`Import`** để mở cửa sổ chọn file (giữ `Ctrl` / `Shift` để chọn nhiều file).
2. **Xem trực tiếp file gốc:**
   - Nhấp vào một dòng trong danh sách để xem ngay **file gốc** ở khung bên phải kèm thông số đầy đủ (độ phân giải, FPS, Mbps, bit-depth, codec, gamma) và biểu đồ độ ổn định/chất lượng.
3. **Chọn video hàng loạt:**
   - Tích vào ô vuông đầu từng dòng, hoặc tích ô trên tiêu đề bảng để **chọn / bỏ chọn tất cả**.
   - Bấm **`Xóa Video`** để gỡ riêng các video đã tích khỏi sự kiện (không xóa file gốc trên ổ cứng).
4. **Xoay video giữ nguyên chất lượng (cho máy quay dọc 9:16 bị ngang):**
   - Tích chọn 1 hoặc nhiều video (hoặc bấm xem 1 clip), dùng thanh **`Xoay video`**:
     - **`↺ -90°`** / **`↻ +90°`** / **`180°`** / **`0°`**: Xoay ngay lập tức, kích thước hiển thị tự đổi (VD: `3840×2160` → `2160×3840`), áp dụng xuyên suốt sang xem trước, LUT, Proxy, Xuất MP4 và CapCut.
     - **`💾 Lưu xoay Lossless`**: Xuất ngay bản video đã xoay bằng chế độ copy nguyên luồng (`FFmpeg -c copy`, không nén lại, mất ~1 giây, giữ 100% chất lượng gốc).
5. **Xử lý âm thanh 1 kênh (`🔊 Fill Audio`):**
   - Chọn **`Gốc`** (Stereo nguyên bản), **`Trái → Phải`** (chép kênh Trái sang cả 2 tai), hoặc **`Phải → Trái`** (chép kênh Phải sang cả 2 tai).
   - Khi phát video trong khung xem trước, bạn sẽ **nghe thử trực tiếp** hiệu ứng âm thanh đã fill đều 2 tai; khi xuất MP4 / Delog / Proxy phần mềm tự động áp dụng theo lựa chọn này.
6. **Chuyển bước tiếp theo:**
   - Muốn kiểm tra & chỉnh LUT trước → bấm **`ADD LUT →`**.
   - Muốn xuất nhanh 1 chạm luôn → bấm **`⚡ Delog nhanh`**, chọn xuất từng file hay gom 1 file rồi bấm **Bắt đầu**.

---

### Bước 2 · `2 Màu & LUT` — Khử màu phẳng (Delog) & Quản lý LUT

1. **Tự động nhận diện & đề xuất LUT:**
   - Video được gom theo từng nhóm máy quay / kiểu màu. LUT có dấu `★` là LUT chuẩn được đề xuất (phần mềm cài sẵn 4 LUT Rec.709 cho **Sony S-Log3**, **Canon C-Log3**, **DJI D-Log M**, **Apple Log**, và tự đọc thêm LUT đã cài trong CapCut).
2. **Thêm file LUT `.cube` của riêng bạn:**
   - Bấm **`＋ Thêm LUT`** để chọn file `.cube`, hoặc **kéo thả thẳng file `.cube`** vào cửa sổ app.
3. **Phóng to kiểm tra màu từng clip:**
   - Nhấp vào ảnh thu nhỏ của bất kỳ video nào để mở cửa sổ **phóng to độ phân giải cao**:
     - Chuyển nhanh giữa **`Sau LUT`** và **`So sánh Gốc | Sau LUT`** (chia đôi khung hình).
     - Kéo thanh **Khung hình** để kiểm tra màu tại các thời điểm khác nhau trong clip.
     - Đổi LUT riêng ngay trong khung phóng to hoặc bấm `↺ theo máy` để quay về LUT chung.
     - **Nhấp chuột ra vùng tối bên ngoài** để đóng cửa sổ phóng to.
4. **Lọc clip dùng tiếp:**
   - Bỏ tick các clip không cần dùng → bấm **`Xóa Video không dùng`** nếu muốn dọn gọn dự án.
   - Bấm **`Sang Xuất ngay →`** nếu chỉ cần xuất nguyên clip đã Delog, hoặc **`Đưa clip đã tick sang Chọn cảnh →`** để cắt lọc đoạn đẹp.

---

### Bước 3 · `3 Chọn cảnh` — Cắt chọn khoảnh khắc đẹp

1. **Theo dõi tạo Proxy trực tiếp:**
   - Mỗi video hiển thị nhãn trạng thái ngay trên ảnh: `Chưa có proxy`, `⏳ Đang chờ tạo proxy…`, `⏳ Đang tạo proxy XX%` (kèm thanh tiến trình), và `✓ Đã tạo proxy`. Khi xong hết sẽ có thông báo xanh phía trên.
2. **Chế độ `✂ Thủ công` (Khuyên dùng cho người mới):**
   - Nhấp vào một video đã có proxy → kéo 2 đầu thanh màu đỏ để chọn đoạn vào / ra → nhập nhãn (tùy chọn) → bấm **`＋ Thêm đoạn`**. Một video có thể cắt nhiều đoạn.
   - **Phím tắt khi đang xem cắt:**
     - `Space`: Phát / Tạm dừng
     - `I`: Đặt điểm vào (In) tại vị trí đang xem
     - `O`: Đặt điểm ra (Out) tại vị trí đang xem
   - **Nhấp chuột ra ngoài** hộp thoại để quay về danh sách thumbnail.
3. **Chế độ `✦ Tự động / AI tự cắt`:**
   - Bấm **`Phân tích clip đã tick`** để phần mềm tự đánh giá độ nét, độ rung, ánh sáng và gom các cảnh quay trùng.
   - Nếu đã bật kết nối **Antigravity** hoặc **Claude** trong Cài đặt, bạn có thể bấm **`↗ Mở Antigravity`** / **`Copy lệnh`** (hoặc bấm chạy trực tiếp) để AI chọn lọc cảnh đẹp nhất và gắn nhãn tự động.
4. Khi chọn xong, bấm **`Sang Xuất →`**.

---

### Bước 4 · `4 Recap AI (BETA)` — Dựng nháp theo nhịp nhạc *(Tùy chọn)*

- Nhập **Tiêu đề**, **Dòng phụ**, **Thời lượng (giây)**, chọn **Khung hình** (`16:9`, `9:16`, `1:1`, `4:5`), chọn file **Nhạc nền** và **Logo kết (PNG)**.
- Bật **`Cắt theo nhịp nhạc`** để phần mềm tự phân tích beat và cắt khớp nhịp, tự động hạ nhạc (ducking) tại các đoạn có tiếng nói gốc.
- Bấm **`Lưu & xem trước`** để kiểm tra danh sách shot trước khi sang bước Xuất.

---

### Bước 5 · `5 Xuất` — Xuất Video MP4 & Ghi vào Project CapCut

Chọn chế độ xuất ở góc trên phải: **`Delog (nguyên clip)`**, **`Dải cảnh đã chọn`**, hoặc **`Recap`**.

#### Cột trái: Xuất video (MP4 / MOV)
- **Tự động khớp thông số file gốc (H.264 · MP4):** Bật sẵn mặc định — tự nhận diện đúng độ phân giải (kể cả sau khi xoay 9:16), tốc độ khung hình (FPS) và tốc độ bit (Mbps) từ file gốc.
- **Chế độ Delog:**
  - *Xuất từng video*: Tạo file `<tên_gốc>_delog.mp4`; thanh tiến trình render hiển thị **ngay trên từng thumbnail video**.
  - *Gom tất cả thành 1 video*: Nối các clip theo giờ quay; thanh tiến trình render hiển thị **phía dưới nút Xuất video**.
- Khi xuất xong, bấm **`📁 Mở thư mục chứa file`** để mở ngay file kết quả trong Explorer / Finder.
- Muốn dừng tác vụ bất kỳ lúc nào → bấm nút **`⏹ Dừng`** ở thanh chân trang (Footer).

#### Cột phải: Project CapCut
- **Quan trọng:** Hãy **đóng hẳn CapCut** (bao gồm cả biểu tượng dưới khay hệ thống) trước khi tạo hoặc ghi project.
- **`Project có sẵn`:** Chọn project & timeline CapCut có sẵn rồi bấm **`Ghi vào CapCut`** (phần mềm luôn tự tạo bản sao lưu `draft_content.before-eventcut-*.json` an toàn).
- **`＋ Tạo project mới`:** Nhập tên project mới → bấm **`＋ Tạo & Ghi vào CapCut`** để tự tạo project mới kèm `Timeline 01`, gắn sẵn toàn bộ clip, LUT và góc xoay!
- *Lưu ý:* Xoay video và LUT được áp trực tiếp vào CapCut; tính năng **Fill Audio** được áp tự động khi xuất **MP4 / Delog / Proxy**.

---

### Mục `⚙ Cài đặt`
- **Giao diện & Ngôn ngữ:** Đổi chủ đề (*Đỏ đô*, *Xám than*, *Sáng*), cỡ chữ (*Nhỏ*, *Vừa*, *Lớn*) và ngôn ngữ (*Tiếng Việt* / *English*).
- **Bộ nhớ tạm (Proxy):** Xem dung lượng proxy/renders đang chiếm và bấm **`🧹 Dọn toàn bộ Proxy`** để giải phóng ổ cứng (không ảnh hưởng file gốc).
- **Kết nối AI:** Chọn *Không dùng AI*, **Antigravity**, **Claude Code**, hoặc **Claude API**, sau đó bấm **`Kiểm tra kết nối`**.
- **Giới thiệu & Cập nhật:** Bấm **`↻ Kiểm tra cập nhật`** để lên phiên bản mới, hoặc **`Tắt Quick Delog`** để tắt hẳn tiến trình chạy nền khi dùng xong.

---

## 5. Câu hỏi thường gặp (FAQ)

| Câu hỏi | Giải đáp |
| :--- | :--- |
| **Xóa video hoặc xóa sự kiện trong Quick Delog có mất file gốc không?** | **Không.** Phần mềm chỉ gỡ đường dẫn khỏi dự án và xóa proxy tạm. File gốc trên thẻ nhớ / ổ cứng luôn nguyên vẹn. |
| **Khi nào dùng `💾 Lưu xoay Lossless`, khi nào dùng `Xuất video`?** | Dùng **`💾 Lưu xoay Lossless`** khi bạn **chỉ cần xoay đứng video 9:16** mà không cần áp LUT hay Fill Audio (mất ~1 giây, giữ 100% nguyên bản). Dùng **`Xuất video` / `⚡ Delog nhanh`** khi cần áp thêm **LUT màu** hoặc **Fill Audio** (xoay + màu + audio trong 1 lượt duy nhất). |
| **Tại sao ghi vào CapCut bị báo lỗi đang mở?** | CapCut giữ khóa tệp `draft_content.json` khi đang chạy. Hãy đóng cửa sổ CapCut (kiểm tra cả khay góc phải đồng hồ trên Windows / `Cmd+Q` trên macOS) rồi bấm ghi lại. |
| **Máy không có Card đồ họa rời (NVIDIA) có chạy được không?** | **Có.** Phần mềm tự nhận diện và chuyển sang **CPU** (trên Windows) hoặc **Apple VideoToolbox** (trên MacBook), vẫn hoạt động đầy đủ mọi tính năng. |
| **Proxy chiếm nhiều ổ cứng thì làm sao?** | Phần mềm tự động dọn proxy cũ của sự kiện khác khi tổng vượt `30 GB`, hoặc bạn có thể vào **⚙ Cài đặt → `🧹 Dọn toàn bộ Proxy`** bất cứ lúc nào. |
