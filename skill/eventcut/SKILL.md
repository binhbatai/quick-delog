---
name: eventcut
description: Chọn cảnh và dựng kịch bản recap cho dự án EventCut (app xử lý footage sự kiện tại F:\BINH-MEDIA\EventCut). Dùng khi người dùng gõ "/eventcut select <thư mục dự án>" hoặc "/eventcut recap <thư mục dự án>", hoặc nhờ Claude chọn khoảnh khắc / dựng recap từ một dự án EventCut.
---

# EventCut — Claude chọn cảnh & dựng recap

App EventCut đã làm phần đo đạc (proxy, rung, nét, phơi sáng, gom cảnh trùng). Việc của Claude là **nhìn ảnh và
quyết định**, rồi ghi file JSON để app nạp lại. Không render, không sửa file khác.

Tham số: `select` hoặc `recap` (hoặc `all` = làm cả hai), sau đó là thư mục dự án
`F:\BINH-MEDIA\EventCut\projects\<tên>`.

## Bước chung
1. Đọc `<dự án>\claude\BRIEF.md` (mô tả dữ liệu, schema, thời lượng/khung recap mong muốn).
2. Đọc `<dự án>\claude\candidates.json`.
3. Xem **tất cả** ảnh `<dự án>\sheets\sheet_*.jpg` bằng Read (mỗi ô = 3 khung đầu-giữa-cuối của 1 khoảnh khắc,
   viền xanh = app tự chọn, vàng = trùng với cảnh khác, đỏ = loại). Cần xem kỹ cảnh nào thì Read
   các ảnh trong `frames` của candidate đó.
4. Nếu `<dự án>\project.json` có `recap.title` thì dùng làm tên sự kiện.

## select → ghi `<dự án>\claude\selection.json`
- Mỗi nhóm cảnh giống nhau (cùng chủ thể, cùng hành động, cùng góc) **chỉ giữ 1** — nét nhất, ổn định nhất, bố cục
  đẹp, biểu cảm đẹp, không người đi ngang/che ống kính.
- Cùng chủ thể nhưng **hành động khác hoặc góc máy khác** → giữ cả hai.
- Loại cảnh rung, mờ, lấy nét hụt, lia vội, cháy/thiếu sáng, khoảnh khắc vô nghĩa (sàn nhà, trần, đang tắt máy).
- App có thể đánh dấu nhầm: có cảnh "reject" vì lia nhưng thực ra là cú lia đẹp → được phép giữ lại.
- Đầu clip thường rung: nếu cần, chỉnh `in` muộn hơn (trong khoảng `seg_in..seg_out`).
- Gắn `label` tiếng Việt ngắn: Toàn cảnh, Decor, Check-in, Đón khách, MC, Phát biểu, Trao giải, Chụp ảnh nhóm,
  Biểu diễn, Tiệc, Khán giả, Sản phẩm, Booth…; `rating` 1–5 cho độ "đắt" của cảnh.
- Ghi `"complete": true` và liệt kê **mọi** cảnh keep=true (cảnh không có tên sẽ bị bỏ). Có thể kèm cảnh keep=false
  với `note` lý do.
- `summary`: 1–2 câu tóm tắt diễn biến sự kiện theo thời gian.

## recap → ghi `<dự án>\claude\recap_plan.json`
- Chỉ dùng cảnh đã giữ (đọc `selection.json` nếu có, nếu chưa thì dùng `auto: pick`).
- Tổng thời lượng ≈ mục tiêu trong BRIEF (b-roll 1.5–3s/shot; app tự khớp nhịp nhạc nên không cần chính xác).
- Cấu trúc: mở bằng toàn cảnh/decor đẹp nhất → đón khách/check-in → các khoảnh khắc chính theo thứ tự thời gian →
  1–3 soundbite (`"audio":"source"`, 3–7s, câu nói rõ, đắt) → cao trào (trao giải, cụng ly, pháo giấy) →
  khán giả/cảm xúc → shot kết rộng.
- Xen kẽ cỡ cảnh (toàn – trung – cận), tránh 2 shot liên tiếp cùng máy cùng góc; khoảnh khắc `loud` (vỗ tay, hò reo)
  hợp làm cao trào.
- Chữ (`text`/`sub`) chỉ dùng ít, cho soundbite (tên người nói) hoặc mốc chương trình; tiêu đề chung để ở `title`.
- Khung 9:16: ưu tiên cảnh chủ thể ở giữa khung (app cắt giữa).

Xong: báo ngắn gọn số cảnh giữ/bỏ, thời lượng recap, và nhắc người dùng bấm **"Nạp kết quả Claude"** trong app
(rồi Xuất → CapCut / Video). Luôn ghi đường dẫn đầy đủ của file đã ghi.
