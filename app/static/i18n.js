// Quick Delog — song ngu Viet / English.
// Giao dien viet bang tieng Viet; khi chon English, tu dich moi chu tren man hinh (ca chu do JS sinh ra).
(() => {
const EN = {
  // chung
  "Quick Delog — delog & chọn cảnh footage sự kiện": "Quick Delog — event footage delog & selects",
  "+ Sự kiện mới": "+ New event", "Footage": "Footage", "Màu & LUT": "Color & LUT", "Chọn cảnh": "Select shots",
  "Recap AI": "Recap AI", "Xuất": "Export", "Cài đặt": "Settings", "nhật ký": "log",
  "Quick Delog · Ver Beta · Phát triển bởi Media Thái Bình": "Quick Delog · Ver Beta · Developed by Media Thái Bình",
  // footage
  "Import nguyên thư mục / thẻ nhớ": "Import a whole folder / memory card", "+ Thư mục": "+ Folder",
  "Chọn từng file video (giữ Ctrl để chọn nhiều)": "Pick video files (hold Ctrl for several)",
  "Xóa toàn bộ nguồn và clip khỏi sự kiện (file gốc không bị xóa)": "Remove all sources and clips from the event (original files are kept)",
  "Import": "Import", "Tạo proxy": "Make proxies", "Phân tích": "Analyze", "▶ Chạy tất cả": "▶ Run all",
  "Giờ quay": "Shot at", "Clip": "Clip", "Máy": "Camera", "Định dạng": "Format", "Dài": "Length", "Gamma": "Gamma",
  "Trạng thái": "Status", "Chọn một clip để xem proxy.": "Pick a clip to preview its proxy.",
  "chất lượng": "quality", "rung": "shake", "mới": "new", "có proxy": "proxy ready", "đã phân tích": "analyzed",
  "đầu rung": "shaky start", "Chưa có video — bấm “Import” để chọn 1 hoặc nhiều video.": "No videos yet — click “Import” to pick one or more videos.",
  "Xóa Video": "Remove videos", "Xóa các video đã tích chọn khỏi sự kiện (file gốc không bị xóa)": "Remove selected videos from the event (original files are kept)",
  "Chọn một clip để xem file gốc.": "Pick a clip to preview its original file.",
  "ADD LUT →": "ADD LUT →", "Chuyển các video đã tích chọn sang bước Màu & LUT": "Send selected videos to Color & LUT",
  "Chọn / bỏ chọn tất cả": "Select / deselect all", "File gốc": "Original",
  "Hãy tích chọn ít nhất 1 video cần xóa.": "Please select at least 1 video to remove.",
  "Hãy tích chọn ít nhất 1 video để chuyển sang Màu & LUT.": "Please select at least 1 video to send to Color & LUT.",
  "Sau LUT": "After LUT", "So sánh Gốc | Sau LUT": "Compare Original | After LUT",
  "Khung hình": "Frame", "Nhấp ra ngoài để đóng": "Click outside to close",
  "Nhấp để phóng to xem màu": "Click to zoom color preview", "Đang tạo ảnh xem màu…": "Rendering color preview…",
  "Tự động khớp thông số file gốc (H.264 · MP4)": "Auto-match original file specs (H.264 · MP4)",
  "Theo file gốc": "Match original",
  "Project có sẵn": "Existing project", "＋ Tạo project mới": "＋ Create new project",
  "Tên project CapCut mới": "New CapCut project name", "Chỉ tạo project trống": "Create empty project only",
  "＋ Tạo & Ghi vào CapCut": "＋ Create & Write to CapCut", "Nhập tên project CapCut mới.": "Enter a new CapCut project name.",
  "Kết nối AI (Claude / Antigravity)": "AI Connection (Claude / Antigravity)",
  "Không dùng AI": "Don't use AI", "Antigravity": "Antigravity",
  "✦ Antigravity tự cắt": "✦ Antigravity picks", "Nạp kết quả Antigravity": "Load Antigravity results",
  "✦ Chạy Antigravity chọn cảnh": "✦ Run Antigravity selection", "✦ Chạy Antigravity viết kịch bản": "✦ Run Antigravity script",
  "Chọn 1 hoặc nhiều video (giữ Ctrl / Shift để chọn nhiều)": "Pick one or more videos (hold Ctrl / Shift for several)",
  // mau
  "Delog (áp LUT cho footage log)": "Delog (apply LUT to log footage)", "Nướng LUT vào proxy": "Bake LUT into proxies",
  "Tạo lại proxy": "Rebuild proxies", "Tick tất cả": "Tick all", "Bỏ tick tất cả": "Untick all",
  "Loại các clip bỏ tick khỏi sự kiện (file gốc không bị xóa)": "Drop unticked clips from the event (original files are kept)",
  "Xóa Video không dùng": "Remove unused videos", "Clear SRC không dùng": "Remove unused videos",
  "Xoay video": "Rotate video", "💾 Lưu xoay Lossless": "💾 Save Lossless rotation",
  "🔊 Fill Audio": "🔊 Fill Audio", "Trái → Phải": "Left → Right", "Phải → Trái": "Right → Left",
  "↗ Mở Antigravity": "↗ Open Antigravity", "✓ Đã xuất xong": "✓ Exported", "⏳ Đang chờ xuất…": "⏳ Queued for export…",
  "App tự đọc metadata (XML của Sony, tag của Canon/DJI/Apple…) để nhận ra S-Log3, HLG, C-Log, D-Log… rồi đề xuất LUT ★. LUT lấy từ thư mục LUT của CapCut và thư mục":
    "The app reads metadata (Sony XML, Canon/DJI/Apple tags…) to detect S-Log3, HLG, C-Log, D-Log… and suggests a LUT ★. LUTs come from CapCut's LUT folder and the folder",
  ". Trong project CapCut, LUT được gắn vào từng clip nên vẫn tắt hoặc đổi được.": ". In CapCut projects the LUT is attached per clip, so you can still switch it off or change it.",
  "Delog / áp LUT": "Delog / apply LUT", "LUT": "LUT", "— Không dùng LUT —": "— No LUT —", "Lệch giờ máy (giây)": "Camera clock offset (s)",
  "LUT cho cả máy": "LUT for whole camera", "Lệch giờ (giây)": "Clock offset (s)", "Khớp giờ giữa các máy": "Sync time across cameras",
  "↺ theo máy": "↺ use camera's", "Dùng lại LUT chung của máy": "Go back to the camera's LUT", "Đang áp LUT…": "Applying LUT…",
  "khớp giờ giữa các máy": "syncs time across cameras", "Trái: gốc · Phải: sau LUT": "Left: original · Right: after LUT",
  "Chưa import footage.": "No footage imported yet.",
  // chon canh
  "✂ Thủ công": "✂ Manual", "✦ Claude tự cắt": "✦ Claude picks", "✦ Tự động": "✦ Automatic",
  "Bấm vào clip → kéo 2 đầu thanh cắt →": "Click a clip → drag both trim handles →", "＋ Thêm đoạn": "＋ Add cut",
  ". Một clip có thể cắt nhiều đoạn.": ". One clip can have several cuts.", "Tạo proxy còn thiếu": "Make missing proxies",
  "Bước 1: app tạo proxy + phân tích (cắt đầu rung, gom cảnh giống nhau) cho các clip đã tick.":
    "Step 1: the app makes proxies + analyzes the ticked clips (drops shaky starts, groups similar shots).",
  "Phân tích clip đã tick": "Analyze ticked clips", "Phân tích lại": "Re-analyze",
  "Bước 2 · Claude chọn cảnh": "Step 2 · Claude selects shots",
  "Copy lệnh, dán vào Claude Code. Claude xem ảnh tổng hợp rồi ghi kết quả; xong bấm “Nạp kết quả Claude”.":
    "Copy the command and paste it into Claude Code. Claude reviews the contact sheets and writes its picks; then click “Load Claude results”.",
  "App gửi ảnh tổng hợp + chỉ số cho Claude, Claude chọn cảnh đẹp nhất và gắn nhãn; kết quả tự nạp.":
    "The app sends contact sheets + metrics to Claude, which picks the best shots and labels them; results load automatically.",
  "Copy lệnh": "Copy command", "Nạp kết quả Claude": "Load Claude results", "✦ Chạy Claude chọn cảnh": "✦ Run Claude selection",
  "Không dùng Claude: app giữ các cảnh “tự chọn” (đẹp nhất mỗi nhóm cảnh giống nhau). Bật Claude trong":
    "Without Claude the app keeps its “auto pick” shots (best of each group of similar shots). Turn Claude on in",
  "nếu cần.": "if needed.",
  "Đang giữ": "Kept", "Tự chọn": "Auto pick", "Trùng": "Duplicate", "Loại": "Rejected", "Tất cả": "All",
  "Các đoạn đã cắt": "Your cuts", "Khoảnh khắc app / Claude chọn": "Moments picked by the app / Claude",
  "✓ Giữ": "✓ Keep", "Bỏ": "Drop", "tự chọn": "auto pick", "thủ công": "manual", "ồn/vỗ tay": "loud/applause",
  "nhãn (Trao giải, MC…)": "label (Awards, MC…)", "Xóa đoạn này": "Delete this cut",
  "Chưa cắt đoạn nào — bấm vào một clip ở trên để bắt đầu.": "No cuts yet — click a clip above to start.",
  "Chưa có khoảnh khắc — bấm “Phân tích clip đã tick”.": "No moments yet — click “Analyze ticked clips”.",
  "Không có cảnh nào trong mục này.": "Nothing in this view.",
  "đoạn máy ổn định": "steady section", "Kéo để cắt đầu": "Drag to trim the start", "Kéo để cắt đuôi": "Drag to trim the end",
  "Phím I / O: đặt điểm vào/ra tại vị trí đang xem · Space: phát/dừng": "Keys I / O: set in/out at the playhead · Space: play/pause",
  "Về điểm gợi ý": "Reset to suggestion", "nhãn (tuỳ chọn)": "label (optional)", "Lưu điểm cắt": "Save cut points", "Đóng": "Close",
  // recap
  "Tính năng thử nghiệm, đang tiếp tục hoàn thiện. Dùng để dựng nháp nhanh, chưa thay được bản dựng tay.":
    "Experimental feature, still in progress. Good for quick drafts, not a replacement for a hand edit.",
  "Tiêu đề": "Title", "Dòng phụ": "Subtitle", "Ngày · Địa điểm": "Date · Venue", "Thời lượng (giây)": "Duration (s)",
  "Khung hình": "Aspect", "Nhạc": "Music", "Logo kết (PNG)": "End logo (PNG)", "Cắt theo nhịp nhạc": "Cut on the beat",
  "Dùng kịch bản của Claude (nếu có)": "Use Claude's script (if any)", "Lưu & xem trước": "Save & preview",
  "Claude viết kịch bản recap": "Claude writes the recap script",
  "Claude đọc các cảnh đã giữ, viết kịch bản (mở → đón khách → khoảnh khắc chính → soundbite → trao giải → kết). Không có kịch bản này thì app tự dựng theo điểm chất lượng.":
    "Claude reads the kept shots and writes a script (opening → arrivals → key moments → soundbites → awards → ending). Without it the app builds the recap from quality scores.",
  "✦ Chạy Claude viết kịch bản": "✦ Run Claude script",
  "Chưa có cảnh — chạy Phân tích trước.": "No shots yet — run Analyze first.",
  // xuat
  "Delog (nguyên clip)": "Delog (full clips)", "Dải cảnh đã chọn": "Selected shots", "Recap": "Recap",
  "Xuất video (giống CapCut)": "Export video (CapCut-style)", "Độ phân giải": "Resolution", "Gốc": "Original",
  "Tốc độ khung hình": "Frame rate", "Tốc độ bit": "Bitrate", "Thấp": "Low", "Đề xuất": "Recommended", "Cao hơn": "Higher",
  "Tùy chỉnh…": "Custom…", "tự": "auto", "Mã hóa": "Codec", "Khung (dải cảnh)": "Aspect (selects)", "Nguồn": "Source",
  "File gốc (chất lượng cao)": "Original files (high quality)", "Proxy (xuất nháp nhanh)": "Proxies (fast draft)",
  "Delog": "Delog", "Xuất từng video — tên giống file gốc +": "Export each video — named like the original +",
  "Gom tất cả clip thành 1 video (theo giờ quay)": "Join all clips into 1 video (by shooting time)",
  "Thư mục xuất": "Output folder", "mặc định: thư mục renders của sự kiện": "default: the event's renders folder",
  "Xuất video": "Export video", "Project CapCut": "CapCut project",
  "Tạo sẵn một project trống trong CapCut rồi": "Create an empty project in CapCut, then", "đóng hẳn CapCut": "fully close CapCut",
  ". App ghi timeline vào project đó (có bản sao lưu": ". The app writes the timeline into it (with a backup",
  "Project": "Project", "Timeline": "Timeline", "↻ Làm mới": "↻ Refresh", "Ghi vào CapCut": "Write to CapCut",
  "— chọn project —": "— choose a project —", "⚠ CapCut đang mở — đóng hẳn CapCut trước khi ghi.": "⚠ CapCut is open — close it fully before writing.",
  // su kien moi
  "Sự kiện mới": "New event", "Tên sự kiện": "Event name", "VD: Gala 5 năm 16.12": "e.g. 5-year Gala 16.12",
  "Footage (thư mục hoặc file, nhiều nguồn cách nhau bằng ;)": "Footage (folders or files, separate several with ;)",
  "Thư mục…": "Folder…", "File…": "Files…", "Hủy": "Cancel", "Tạo": "Create",
  // cai dat
  "Áp dụng cho máy này, mọi sự kiện": "Applies to this computer, all events", "Giao diện": "Appearance", "Chủ đề": "Theme",
  "Đỏ đô": "Crimson red", "Xám than": "Graphite", "Sáng": "Light", "Cỡ chữ": "Text size", "Nhỏ": "Small", "Vừa": "Medium", "Lớn": "Large",
  "Ngôn ngữ": "Language", "Ngôn ngữ giao diện": "Interface language", "Giới thiệu": "About",
  "Delog & chọn cảnh footage sự kiện": "Event footage delog & shot selection", "Phát triển bởi": "Developed by",
  "Kết nối Claude": "Claude connection", "tuỳ chọn": "optional",
  "Quick Delog chạy đầy đủ không cần Claude: delog, chọn cảnh thủ công, tự chọn cảnh bằng phân tích của app, xuất MP4 và CapCut. Claude chỉ giúp chọn cảnh và viết kịch bản recap thông minh hơn.":
    "Quick Delog works fully without Claude: delog, manual cuts, automatic picks from the app's own analysis, MP4 and CapCut export. Claude only makes shot selection and recap scripts smarter.",
  "Không dùng Claude": "Don't use Claude", "Ẩn mọi nút Claude. Phù hợp cho nhân viên chỉ cần delog và cắt.": "Hides every Claude button. Best for staff who only delog and cut.",
  "Claude Code": "Claude Code", "Copy lệnh dán vào Claude Code (cần tài khoản Claude Pro/Max/Team). Không tốn phí API.":
    "Copy a command into Claude Code (needs a Claude Pro/Max/Team account). No API charges.",
  "Claude API": "Claude API", "App gửi thẳng cho Claude bằng API key, bấm một nút là xong. Tính phí theo lượng dùng.":
    "The app sends straight to Claude with an API key — one click. Billed by usage.",
  "Tự chạy Claude Code từ app (không cần copy lệnh)": "Run Claude Code from the app (no copying)",
  "✓ Máy có Claude Code": "✓ Claude Code found",
  "Máy này chưa có lệnh claude — dùng cách copy lệnh dán vào Claude Code (app desktop hoặc terminal).":
    "No claude command on this computer — copy the command into Claude Code (desktop app or terminal).",
  "Model": "Model", "API key": "API key", "Lưu key": "Save key", "Xóa key": "Delete key",
  "Lấy key tại console.anthropic.com → API Keys. Key chỉ lưu trên máy này (file app_settings.json), không hiển thị lại. Máy đã đăng nhập bằng":
    "Get a key at console.anthropic.com → API Keys. The key is stored only on this computer (app_settings.json) and never shown again. If this computer is signed in with",
  "hoặc có biến ANTHROPIC_API_KEY thì có thể để trống.": "or has ANTHROPIC_API_KEY set, you can leave it empty.",
  "✓ Đã lưu key": "✓ Key saved", "Đang dùng biến môi trường ANTHROPIC_API_KEY": "Using the ANTHROPIC_API_KEY environment variable",
  "Chưa có key": "No key yet", "Kiểm tra kết nối": "Test connection", "Đang kiểm tra…": "Testing…",
  "Claude Opus 5.5 — chọn cảnh tốt nhất": "Claude Opus 5.5 — best selection", "Claude Sonnet 5.5 — nhanh, rẻ hơn": "Claude Sonnet 5.5 — faster, cheaper",
  "Claude Haiku 5.5 — rẻ nhất": "Claude Haiku 5.5 — cheapest",
  "Đang tắt kết nối Claude.": "Claude connection is off.", "API key không hợp lệ — kiểm tra lại trong Cài đặt.": "Invalid API key — check it in Settings.",
  "Chưa có API key — nhập key trong Cài đặt.": "No API key — enter one in Settings.",
  "Không kết nối được Claude — kiểm tra mạng Internet.": "Can't reach Claude — check the Internet connection.",
  "Kết nối Claude đang tắt — bật trong mục Cài đặt.": "Claude connection is off — turn it on in Settings.",
  "＋ Thêm LUT": "＋ Add LUT", "✓ Đã tạo proxy": "✓ Proxy ready", "Chưa có proxy": "No proxy yet",
  "⚠ Lỗi tạo proxy": "⚠ Proxy error", "⏳ Đang chờ tạo proxy…": "⏳ Waiting for proxy…",
  "Vui lòng chọn file LUT định dạng .cube": "Please choose .cube LUT files.",
  "? Hướng dẫn": "? Guide", "⚡ Delog nhanh": "⚡ Quick Delog", "Sang Xuất ngay →": "Go to Export →",
  "Sang Xuất →": "Export →", "⏹ Dừng": "⏹ Stop", "Bộ nhớ tạm (Proxy)": "Proxy Storage",
  "🧹 Dọn toàn bộ Proxy": "🧹 Clear all Proxies", "📁 Mở thư mục dự án": "📁 Open projects folder",
  "📁 Mở thư mục chứa file": "📁 Open output folder", "⚡ Bắt đầu Delog & Xuất": "⚡ Start Delog & Export",
  "Hướng dẫn sử dụng nhanh Quick Delog": "Quick Delog — Quick Start Guide",
  "↻ Kiểm tra cập nhật": "↻ Check for updates", "⬇ Cập nhật ngay": "⬇ Update now",
  "Tải bộ cài đầy đủ": "Download full installer", "Xem trên GitHub ↗": "View on GitHub ↗",
  "Đang kiểm tra bản mới trên GitHub…": "Checking GitHub for updates…",
  "Chưa có bản phát hành (Release) nào trên GitHub.": "No GitHub Releases published yet.",
  "Tắt Quick Delog": "Quit Quick Delog", "Tắt hẳn app chạy nền. Mở lại bằng biểu tượng Quick Delog.": "Stops the background app. Reopen it from the Quick Delog icon.",
  "Tắt Quick Delog? Các việc đang chạy sẽ dừng.": "Quit Quick Delog? Running jobs will stop.", "Quick Delog đã tắt.": "Quick Delog has quit.",
  "Mở lại bằng biểu tượng Quick Delog trên Desktop.": "Reopen it from the Quick Delog icon on the Desktop.",
  "Đang có việc chạy — đợi xong hoặc dừng việc trước khi tắt.": "A job is running — wait for it to finish before quitting.",
  // hop thoai
  "Chưa tick clip nào.": "No clips ticked.", "Chưa có clip nào bị bỏ tick.": "No clips are unticked.",
  "Chọn project và timeline CapCut trước.": "Choose a CapCut project and timeline first.",
  "Xóa API key đã lưu trên máy này?": "Delete the API key saved on this computer?",
};
const RX = [  // chu co so / ten thay doi
  [/^(\d+)\/(\d+) clip đang dùng$/, "$1/$2 clips in use"],
  [/^Đưa (\d+) clip đã tick sang Chọn cảnh →$/, "Send $1 ticked clips to Select shots →"],
  [/^(\d+) clip đã tick$/, "$1 ticked clips"], [/^(\d+) clip đã tick · (\d+) chưa có proxy$/, "$1 ticked clips · $2 without proxy"],
  [/^(\d+) clip đã tick · (\d+) đã phân tích$/, "$1 ticked clips · $2 analyzed"],
  [/^Phân tích (\d+) clip còn lại$/, "Analyze the remaining $1 clips"],
  [/^(\d+) cảnh giữ · (.+?)( · (\d+) khoảnh khắc)?$/, (m, a, b, c, d) => `${a} kept · ${b}` + (d ? ` · ${d} moments` : "")],
  [/^(\d+) đoạn$/, "$1 cuts"], [/^(\d+) clip$/, "$1 clips"],
  [/^ · (\d+) clip được tick ở mục Màu & LUT( → xuất 1 video)?$/, (m, n, one) => ` · ${n} clips ticked in Color & LUT` + (one ? " → exports 1 video" : "")],
  [/^chưa có proxy$/, "no proxy yet"], [/^trùng (.*)$/, "duplicate $1"], [/^loại: (.*)$/, "rejected: $1"],
  [/^(.+) · đang xem ([\d.]+)s · vào ([\d.]+)s → ra ([\d.]+)s · dài ([\d.]+)s$/, "$1 · at $2s · in $3s → out $4s · length $5s"],
  [/^Đã thêm đoạn (\w+): (.*)$/, "Added cut $1: $2"], [/^Đã sửa đoạn (\w+): (.*)$/, "Updated cut $1: $2"],
  [/^Đã lưu điểm cắt (\w+): (.*)$/, "Saved cut points $1: $2"], [/^Đã loại (\d+) clip$/, "Removed $1 clips"],
  [/^Kết nối được: (.*)$/, "Connected: $1"], [/^Tìm thấy Claude Code: (.*)$/, "Found Claude Code: $1"],
  [/^Kịch bản Claude · (.*)$/, "Claude script · $1"], [/^Tự dựng · (.*)$/, "Auto · $1"],
  [/^Xóa đoạn (\w+)\?$/, "Delete cut $1?"],
  [/^Đã nạp (\d+) cảnh từ Claude · recap (\d+) shot$/, "Loaded $1 shots from Claude · recap $2 shots"],
];
const norm = s => s.replace(/\s+/g, " ").trim();
let lang = "vi";
function tr(s) {
  if (lang !== "en" || !s) return s;
  const k = norm(s);
  if (!k) return s;
  let out = EN[k];
  if (out === undefined) for (const [re, rep] of RX) if (re.test(k)) { out = k.replace(re, rep); break; }
  if (out === undefined) return s;
  const lead = s.match(/^\s*/)[0], tail = s.match(/\s*$/)[0];   // giu khoang trang quanh chu
  return lead + out + tail;
}
const ORIG = new WeakMap();   // nho chu goc de doi lai tieng Viet
function doNode(n) {
  if (n.nodeType === 3) {
    if (!n.nodeValue.trim() || n.parentNode?.closest?.("script,style,code.cmd,#log")) return;
    const src = ORIG.has(n) && ORIG.get(n).out === n.nodeValue ? ORIG.get(n).src : n.nodeValue;
    const t = lang === "en" ? tr(src) : src;
    if (t !== n.nodeValue) n.nodeValue = t;
    ORIG.set(n, {src, out: t});
  } else if (n.nodeType === 1) {
    for (const a of ["placeholder", "title"]) if (n.hasAttribute?.(a)) {
      const key = "data-vi-" + a, src = n.getAttribute(key) ?? n.getAttribute(a);
      n.setAttribute(key, src); n.setAttribute(a, lang === "en" ? tr(src) : src);
    }
    if (n.tagName === "OPTION" || n.childNodes.length) n.childNodes.forEach(doNode);
  }
}
const obs = new MutationObserver(ms => {
  obs.disconnect();
  for (const m of ms) {
    if (m.type === "characterData") doNode(m.target);
    else m.addedNodes.forEach(doNode);
  }
  start();
});
const start = () => obs.observe(document.body, {childList: true, subtree: true, characterData: true});
window.setLang = l => {
  if (l === lang) return;
  lang = l; document.documentElement.lang = l;
  obs.disconnect(); doNode(document.body); document.title = lang === "en" ? tr(ORIG.title ||= document.title) : (ORIG.title || document.title);
  start();
};
window.T = tr;
const _a = window.alert.bind(window), _c = window.confirm.bind(window);
window.alert = m => _a(tr(String(m)));
window.confirm = m => _c(String(m).split("\n").map(tr).join("\n"));
start();
})();
