// EventCut UI
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
let P = null, cur = localStorage.ec_proj || "", filt = "keep", which = "delog", selClip = null, playCand = null;
let footSel = new Set(), LUTS = [], LZ = null, ccMode = "existing", proxyLive = {}, exportLive = {}, exportModeLive = "", HW = {hw: "cpu", gpu_name: ""};

function updateHwBadge(active) {
  const el = $("#nvenc");
  if (!el) return;
  const isGpu = HW.hw && HW.hw !== "cpu";
  const label = isGpu ? `Card GPU: ${HW.gpu_name || (HW.hw === "videotoolbox" ? "Apple GPU" : "NVENC")}` : "CPU";
  el.classList.toggle("hw-gpu", isGpu);
  el.classList.toggle("hw-cpu", !isGpu);
  el.classList.toggle("hw-active", !!active);
  el.innerHTML = `<i class="hw-dot"></i><span>${active ? "Đang dùng " : ""}${label}</span>`;
}

// ---------------- tooltip giai thich ngan khi dua chuot vao tinh nang
(() => {
  const box = $("#tipBox");
  let tm = null, curEl = null;
  const hide = () => { clearTimeout(tm); curEl = null; box.classList.remove("show"); };
  const place = el => {
    const r = el.getBoundingClientRect();
    box.style.left = "0px"; box.style.top = "0px";
    const bw = box.offsetWidth, bh = box.offsetHeight;
    let x = r.left + (r.width - bw) / 2;
    x = Math.max(8, Math.min(window.innerWidth - bw - 8, x));
    let y = r.bottom + 8;
    if (y + bh > window.innerHeight - 8) y = Math.max(8, r.top - bh - 8);
    box.style.left = x + "px"; box.style.top = y + "px";
  };
  document.addEventListener("mouseover", e => {
    const el = e.target.closest?.("[data-tip]");
    if (!el || el === curEl) return;
    hide(); curEl = el;
    const raw = el.getAttribute("data-tip");
    if (!raw) return;
    tm = setTimeout(() => {
      if (curEl !== el) return;
      box.textContent = window.T ? T(raw) : raw;
      place(el);
      box.classList.add("show");
    }, 220);
  });
  document.addEventListener("mouseout", e => {
    if (curEl && (!e.relatedTarget || !curEl.contains(e.relatedTarget))) hide();
  });
  ["mousedown", "scroll", "keydown"].forEach(ev => window.addEventListener(ev, hide, true));
})();

function bindBackdropClose(dlg, canClose = () => true) {
  dlg.addEventListener("mousedown", e => {
    if (!canClose()) return;
    const r = dlg.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dlg.close();
  });
}

const api = async (url, body, method) => {
  const r = await fetch(url, {method: method || (body ? "POST" : "GET"),
    headers: {"Content-Type": "application/json"}, body: body ? JSON.stringify(body) : undefined});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { alert(j.detail || ("Lỗi " + r.status)); throw j; }
  return j;
};
const hms = t => new Date(t * 1000).toLocaleTimeString("vi-VN", {hour12: false});
const fmtDur = s => s >= 60 ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}` : s.toFixed(1) + "s";
const fmtClock = s => { s = Math.max(0, Math.floor(s || 0)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
const effDims = c => ([90, 270].includes(c.user_rot || 0) ? [c.height, c.width] : [c.width, c.height]);
const rotLabel = r => r === 90 ? "↻ 90°" : r === 180 ? "↻ 180°" : r === 270 ? "↺ 90°" : "";
const afillLabel = a => a === "l2r" ? "L→R" : a === "r2l" ? "R→L" : "";
const F = f => `/files/${encodeURIComponent(cur)}/${f}`;
const isKept = c => c.final === true || (c.final == null && c.status === "pick");

// ---------------- dieu huong
$$("#steps a").forEach(a => a.onclick = () => {
  $$("#steps a").forEach(x => x.classList.toggle("on", x === a));
  $$(".page").forEach(p => p.classList.toggle("on", p.id === "page-" + a.dataset.page));
  if (a.dataset.page === "export") loadCapcut();
  if (a.dataset.page === "recap") recapPreview();
  if (a.dataset.page === "settings") loadStorage();
});

// ---------------- du an
async function loadProjects() {
  const list = await api("/api/projects");
  $("#projSel").innerHTML = list.map(n => `<option>${n}</option>`).join("") || "<option value=''>(chưa có sự kiện)</option>";
  if (!list.includes(cur)) cur = list[0] || "";
  $("#projSel").value = cur;
  $("#renProj").disabled = !cur; $("#delProj").disabled = !cur;
  if (cur) await load(); else $("#dlgNew").showModal();
}
$("#projSel").onchange = e => { cur = localStorage.ec_proj = e.target.value; load(); };
$("#newProj").onclick = () => $("#dlgNew").showModal();
$("#renProj").onclick = async () => {
  if (!cur) return;
  const nn = prompt("Nhập tên mới cho sự kiện:", cur);
  if (!nn || !nn.trim() || nn.trim() === cur) return;
  const r = await api(`/api/p/${encodeURIComponent(cur)}/rename`, {new_name: nn.trim()});
  cur = localStorage.ec_proj = r.name;
  toast(`Đã đổi tên sự kiện thành "${r.name}"`);
  await loadProjects();
};
$("#delProj").onclick = async () => {
  if (!cur) return;
  if (!confirm(`Xóa sự kiện "${cur}" và toàn bộ proxy của sự kiện này?\n(File video gốc trên ổ đĩa KHÔNG bị xóa.)`)) return;
  await api(`/api/p/${encodeURIComponent(cur)}/delete`, {});
  toast(`Đã xóa sự kiện "${cur}"`);
  cur = ""; localStorage.removeItem("ec_proj"); selClip = null; footSel.clear();
  await loadProjects();
};
$("#btnGuide").onclick = () => $("#dlgGuide").showModal();
$("#guideClose").onclick = () => $("#dlgGuide").close();
bindBackdropClose($("#dlgGuide"));
bindBackdropClose($("#dlgQuick"));
const addTo = (el, xs) => { const cur0 = el.value.split(";").map(x => x.trim()).filter(Boolean); el.value = [...new Set([...cur0, ...xs])].join("; "); };
$("#pickNewSrc").onclick = async () => { const r = await api("/api/pick-folder", {}); if (r.path) addTo($("#newSrc"), [r.path]); };
$("#pickNewFiles").onclick = async () => { const r = await api("/api/pick-folder", {multi: true}); if (r.paths?.length) addTo($("#newSrc"), r.paths); };
$("#createProj").onclick = async e => {
  e.preventDefault();
  const name = $("#newName").value.trim(); if (!name) return;
  const r = await api("/api/projects", {name, sources: $("#newSrc").value.split(";").map(x => x.trim()).filter(Boolean)});
  cur = localStorage.ec_proj = r.name; $("#dlgNew").close(); loadProjects();
};

async function load() {
  P = await api(`/api/p/${encodeURIComponent(cur)}`);
  renderSources(); renderClips(); renderCams(); renderCands(); renderRecapForm(); renderExport();
  const pk = await api(`/api/p/${encodeURIComponent(cur)}/claude/package`, {}).catch(() => null);
  if (pk) { $("#cmdSelect").textContent = pk.select; $("#cmdRecap").textContent = pk.recap; }
}

// ---------------- 1 footage
function renderSources() {
  $("#sources").innerHTML = P.sources.map(s => `<span class="chip">${s}<b data-rm="${s}">×</b></span>`).join("")
    || `<span class="muted small">Chưa có video — bấm “Import” để chọn 1 hoặc nhiều video.</span>`;
  $$("[data-rm]").forEach(b => b.onclick = async () => { await api(`/api/p/${cur}/sources`, {remove: b.dataset.rm}); load(); });
}
// Import: mo hop chon video (1 hoac nhieu) -> them vao su kien -> doc metadata ngay
$("#importBtn").onclick = async () => {
  const r = await api("/api/pick-folder", {multi: true}); if (!r.paths?.length) return;
  await api(`/api/p/${cur}/sources`, {add_many: r.paths});
  await api(`/api/p/${cur}/run/import`, {}); load(); poll();
};
$("#clearSrc").onclick = async () => {
  const ids = [...footSel].filter(id => P.clips.some(c => c.id === id));
  if (!ids.length) { alert("Hãy tích chọn ít nhất 1 video cần xóa."); return; }
  if (!confirm(`Xóa ${ids.length} video đã chọn khỏi sự kiện này?\n(File gốc trên ổ đĩa KHÔNG bị xóa.)`)) return;
  const r = await api(`/api/p/${cur}/clips/delete`, {ids});
  ids.forEach(id => footSel.delete(id));
  if (ids.includes(selClip)) { selClip = null; applyPlayerRot(0); setPlayerAudioFill(""); $("#player").removeAttribute("src"); $("#player").load(); $("#clipInfo").textContent = "Chọn một clip để xem file gốc."; }
  toast(`Đã xóa ${r.removed} video khỏi sự kiện`);
  load();
};
$("#addLutBtn").onclick = async () => {
  const ids = [...footSel].filter(id => P.clips.some(c => c.id === id));
  if (!ids.length) { alert("Hãy tích chọn ít nhất 1 video để chuyển sang Màu & LUT."); return; }
  await api(`/api/p/${cur}/clip`, {use_only: ids});
  toast(`Đã chuyển ${ids.length} video sang Màu & LUT`);
  await load();
  gotoPage("color");
};
$$("[data-run]").forEach(b => b.onclick = async () => {
  await api(`/api/p/${cur}/run/${b.dataset.run}`, {force: !!b.dataset.force}); poll();
});

function syncFootSelUI() {
  if (!P) return;
  const allIds = P.clips.map(c => c.id);
  for (const id of [...footSel]) if (!allIds.includes(id)) footSel.delete(id);
  const n = footSel.size, tot = allIds.length;
  const chkAll = $("#chkAllClips");
  if (chkAll) {
    chkAll.checked = tot > 0 && n === tot;
    chkAll.indeterminate = n > 0 && n < tot;
  }
  $("#footSelCount").textContent = tot ? `Đã chọn ${n}/${tot} video` : "0 video";
  $("#clearSrc").textContent = n ? `Xóa Video (${n})` : "Xóa Video";
  $("#addLutBtn").textContent = n ? `ADD LUT (${n}) →` : "ADD LUT →";
  syncFootToolsUI();
}
function targetClipIds() {
  if (!P) return [];
  const picked = [...footSel].filter(id => P.clips.some(c => c.id === id));
  if (picked.length) return picked;
  return selClip && P.clips.some(c => c.id === selClip) ? [selClip] : [];
}
function syncFootToolsUI() {
  const bar = $("#footTools");
  if (!bar || !P) return;
  bar.classList.toggle("hide", !P.clips.length);
  if (!P.clips.length) return;
  const picked = [...footSel].filter(id => P.clips.some(c => c.id === id));
  const ids = targetClipIds();
  const clips = ids.map(id => P.clips.find(c => c.id === id)).filter(Boolean);
  const curC = P.clips.find(c => c.id === selClip) || clips[0];
  if (picked.length) $("#footToolsTarget").textContent = `(áp dụng cho ${picked.length} video đang tích)`;
  else if (curC) $("#footToolsTarget").textContent = `(áp dụng cho clip đang xem: ${curC.name})`;
  else $("#footToolsTarget").textContent = "";
  const rots = new Set(clips.map(c => c.user_rot || 0));
  const afs = new Set(clips.map(c => c.audio_fill || ""));
  const rVal = rots.size === 1 ? [...rots][0] : -1;
  const aVal = afs.size === 1 ? [...afs][0] : "__mixed__";
  $("#rot0")?.classList.toggle("on", rVal === 0);
  $("#rot180")?.classList.toggle("on", rVal === 180);
  const hasRot = clips.some(c => (c.user_rot || 0) !== 0);
  if ($("#rotLossless")) $("#rotLossless").disabled = !hasRot;
  $$("#afillSeg a").forEach(a => a.classList.toggle("on", a.dataset.af === aVal));
}

// ---------------- Web Audio API: nghe truc tiep hieu ung Fill Audio tren player Footage
let _AUD = null, _AUD_MODE = "";
function ensureAudioGraph() {
  const pl = $("#player");
  if (!pl) return null;
  if (!_AUD) {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return null;
      const ctx = new Ctx();
      const src = ctx.createMediaElementSource(pl);
      const split = ctx.createChannelSplitter(2);
      const merge = ctx.createChannelMerger(2);
      const gLL = ctx.createGain(), gLR = ctx.createGain(), gRL = ctx.createGain(), gRR = ctx.createGain();
      src.connect(split);
      split.connect(gLL, 0); gLL.connect(merge, 0, 0);
      split.connect(gLR, 0); gLR.connect(merge, 0, 1);
      split.connect(gRL, 1); gRL.connect(merge, 0, 0);
      split.connect(gRR, 1); gRR.connect(merge, 0, 1);
      merge.connect(ctx.destination);
      _AUD = {ctx, gLL, gLR, gRL, gRR};
    } catch { return null; }
  }
  if (_AUD.ctx.state === "suspended") _AUD.ctx.resume().catch(() => {});
  return _AUD;
}
function setPlayerAudioFill(mode) {
  _AUD_MODE = mode || "";
  if (!_AUD && !_AUD_MODE) return;
  const a = ensureAudioGraph();
  if (!a) return;
  if (_AUD_MODE === "l2r") {
    a.gLL.gain.value = 1; a.gLR.gain.value = 1; a.gRL.gain.value = 0; a.gRR.gain.value = 0;
  } else if (_AUD_MODE === "r2l") {
    a.gLL.gain.value = 0; a.gLR.gain.value = 0; a.gRL.gain.value = 1; a.gRR.gain.value = 1;
  } else {
    a.gLL.gain.value = 1; a.gLR.gain.value = 0; a.gRL.gain.value = 0; a.gRR.gain.value = 1;
  }
}
function applyPlayerRot(rot) {
  const pl = $("#player"), st = $("#playerStage"), bar = $("#rotCtrlBar");
  if (!pl || !st) return;
  rot = rot || 0;
  if (rot === 90 || rot === 270) {
    const r = st.getBoundingClientRect();
    const sw = r.width || 440, sh = r.height || 248;
    pl.style.width = sh + "px";
    pl.style.height = sw + "px";
    pl.style.transform = `translate(-50%,-50%) rotate(${rot}deg)`;
    pl.controls = false;
    bar?.classList.remove("hide");
  } else if (rot === 180) {
    pl.style.width = "100%";
    pl.style.height = "100%";
    pl.style.transform = "translate(-50%,-50%) rotate(180deg)";
    pl.controls = false;
    bar?.classList.remove("hide");
  } else {
    pl.style.width = "";
    pl.style.height = "";
    pl.style.transform = "";
    pl.controls = true;
    bar?.classList.add("hide");
  }
}
(() => {
  const pl = $("#player"), sk = $("#plSeek"), tm = $("#plTime"), tg = $("#plToggle"), mt = $("#plMute");
  if (!pl) return;
  pl.addEventListener("play", () => { if (_AUD_MODE || _AUD) { ensureAudioGraph(); setPlayerAudioFill(_AUD_MODE); } });
  const syncBar = () => {
    const d = isFinite(pl.duration) ? pl.duration : 0, t = pl.currentTime || 0;
    if (sk) { sk.max = Math.max(0.1, d).toFixed(2); sk.value = t.toFixed(2); }
    if (tm) tm.textContent = `${fmtClock(t)} / ${fmtClock(d)}`;
    if (tg) tg.textContent = pl.paused ? "▶" : "⏸";
    if (mt) mt.textContent = pl.muted ? "🔇" : "🔊";
  };
  ["timeupdate", "loadedmetadata", "play", "pause", "volumechange"].forEach(ev => pl.addEventListener(ev, syncBar));
  if (tg) tg.onclick = () => pl.paused ? pl.play() : pl.pause();
  if (mt) mt.onclick = () => { pl.muted = !pl.muted; syncBar(); };
  if (sk) sk.oninput = () => { pl.currentTime = +sk.value; syncBar(); };
  window.addEventListener("resize", () => {
    const c = P?.clips?.find(x => x.id === selClip);
    if (c && (c.user_rot === 90 || c.user_rot === 270)) applyPlayerRot(c.user_rot);
  });
})();

async function applyClipTransform(payload, msg) {
  const ids = targetClipIds();
  if (!ids.length) { alert("Hãy chọn ít nhất 1 video."); return; }
  await api(`/api/p/${cur}/clip`, {ids, ...payload});
  toast(msg);
  await load();
  if (selClip) showClip(selClip);
}
$("#rotCCW").onclick = () => applyClipTransform({rot_delta: -90}, "Đã xoay trái 90° (giữ nguyên file gốc)");
$("#rotCW").onclick = () => applyClipTransform({rot_delta: 90}, "Đã xoay phải 90° (giữ nguyên file gốc)");
$("#rot180").onclick = () => applyClipTransform({rot_delta: 180}, "Đã xoay 180° (giữ nguyên file gốc)");
$("#rot0").onclick = () => applyClipTransform({rot: 0}, "Đã đưa góc xoay về 0°");
$$("#afillSeg a").forEach(a => a.onclick = async () => {
  const mode = a.dataset.af;
  const lbl = mode === "l2r" ? "Fill Trái → Phải (L→R)" : mode === "r2l" ? "Fill Phải → Trái (R→L)" : "Âm thanh Stereo gốc";
  setPlayerAudioFill(mode);
  await applyClipTransform({audio_fill: mode}, `Đã đặt âm thanh: ${lbl}`);
});
$("#rotLossless").onclick = async () => {
  const ids = targetClipIds().filter(id => (P.clips.find(c => c.id === id)?.user_rot || 0) !== 0);
  if (!ids.length) { alert("Chưa có video nào đang đặt góc xoay (90° / 180° / 270°)."); return; }
  const btn = $("#rotLossless");
  btn.disabled = true; toast(`Đang xuất ${ids.length} bản xoay gốc Lossless (-c copy)…`);
  try {
    const r = await api(`/api/p/${cur}/clips/rotate-lossless`, {ids, outdir: localStorage.ec_out || ""});
    toast(`✓ Đã lưu ${r.outputs.length} video xoay Lossless (100% chất lượng gốc)!`);
    await load();
    if (r.outputs?.length && confirm(`Đã xuất xong ${r.outputs.length} video xoay giữ 100% chất lượng gốc:\n${r.outputs[0]}\n\nMở thư mục chứa file ngay?`)) {
      api("/api/open", {path: r.outputs[0]});
    }
  } finally { btn.disabled = false; syncFootToolsUI(); }
};
$("#chkAllClips").onchange = e => {
  if (!P) return;
  if (e.target.checked) P.clips.forEach(c => footSel.add(c.id));
  else footSel.clear();
  $$("#clips tbody .clip-chk").forEach(cb => {
    cb.checked = e.target.checked;
    cb.closest("tr")?.classList.toggle("checked", e.target.checked);
  });
  syncFootSelUI();
};

$("#importEmptyBtn").onclick = () => $("#importBtn").click();
$("#colorToExport").onclick = () => { which = "delog"; $$("#which a").forEach(x => x.classList.toggle("on", x.dataset.w === "delog")); gotoPage("export"); whichUI(); };
$("#selectToExport").onclick = () => { which = "selects"; $$("#which a").forEach(x => x.classList.toggle("on", x.dataset.w === "selects")); gotoPage("export"); whichUI(); };

// ---------------- Che do nhanh 1 cham: Delog & Xuat ngay
let QD_IDS = [];
$("#quickDelogBtn").onclick = () => {
  if (!P || !P.clips.length) { alert("Chưa có video nào — hãy bấm Import hoặc kéo thả video vào trước."); return; }
  const picked = [...footSel].filter(id => P.clips.some(c => c.id === id));
  const clips = picked.length ? P.clips.filter(c => picked.includes(c.id)) : P.clips;
  QD_IDS = clips.map(c => c.id);
  const resSet = [...new Set(clips.map(c => effDims(c).join("×")))].join(", ");
  const fpsSet = [...new Set(clips.map(c => `${c.fps}fps`))].join(", ");
  const nRot = clips.filter(c => (c.user_rot || 0) !== 0).length;
  const nAf = clips.filter(c => !!c.audio_fill).length;
  const extra = (nRot ? ` · Xoay ${nRot} clip` : "") + (nAf ? ` · Fill Audio ${nAf} clip` : "");
  $("#qdSummary").textContent = `Sẽ Delog & xuất ${clips.length} video (${picked.length ? "đang tích chọn" : "toàn bộ sự kiện"}) · ${resSet} · ${fpsSet}${extra}.`;
  const camLines = [...new Set(clips.map(c => {
    const cam = P.cameras[c.cam_key] || {};
    const lut = "clip_lut" in c ? c.clip_lut : (cam.delog ? cam.lut : null);
    const lname = lut ? lut.split("/").pop() : "Không áp LUT (giữ nguyên màu)";
    return `• <b>${c.camera}</b> (${c.profile.label}) → <code>${lname}</code>`;
  }))];
  $("#qdLuts").innerHTML = camLines.join("<br>");
  $("#qdOut").value = localStorage.ec_out || "";
  $$("[name=qdmode]").forEach(r => r.disabled = clips.length <= 1);
  $("[name=qdmode][value=each]").checked = true;
  $("#dlgQuick").showModal();
};
$("#qdPickOut").onclick = async () => { const r = await api("/api/pick-folder", {}); if (r.path) { $("#qdOut").value = r.path; localStorage.ec_out = r.path; } };
$("#qdCancel").onclick = () => $("#dlgQuick").close();
$("#qdGo").onclick = async () => {
  const mode = $("[name=qdmode]:checked").value;
  const outdir = $("#qdOut").value.trim();
  if (outdir) localStorage.ec_out = outdir;
  $("#dlgQuick").close();
  await api(`/api/p/${cur}/clip`, {use_only: QD_IDS});
  await api(`/api/p/${cur}/settings`, {export: {auto_source: true, resolution: "source", fps: "source", bitrate: "source", codec: "h264", format: "mp4", quality_source: "original"}});
  which = "delog"; $$("#which a").forEach(x => x.classList.toggle("on", x.dataset.w === "delog"));
  gotoPage("export");
  await api(`/api/p/${cur}/export/delog`, {mode, outdir});
  poll();
};

// ---------------- Keo tha (Drag & Drop) video & file LUT .cube truc tiep vao app
(() => {
  const mask = $("#dropMask");
  let depth = 0;
  const hasFiles = e => e.dataTransfer && [...e.dataTransfer.types].includes("Files");
  window.addEventListener("dragenter", e => { if (!hasFiles(e)) return; e.preventDefault(); depth++; mask.classList.remove("hide"); });
  window.addEventListener("dragover", e => { if (!hasFiles(e)) return; e.preventDefault(); });
  window.addEventListener("dragleave", e => { if (!hasFiles(e)) return; depth = Math.max(0, depth - 1); if (!depth) mask.classList.add("hide"); });
  window.addEventListener("drop", async e => {
    if (!hasFiles(e)) return;
    e.preventDefault(); depth = 0; mask.classList.add("hide");
    const files = [...e.dataTransfer.files];
    if (!files.length) return;
    const luts = files.filter(f => f.name.toLowerCase().endsWith(".cube"));
    const vids = files.filter(f => /\.(mp4|mov|mxf|m4v|mts|avi|mkv)$/i.test(f.name));
    if (luts.length) {
      for (const f of luts) {
        toast(`Đang nạp LUT ${f.name}…`);
        await fetch(`/api/luts/upload?filename=${encodeURIComponent(f.name)}`, {method: "POST", body: f});
      }
      toast(`✓ Đã thêm ${luts.length} file LUT (.cube)`);
      if (P) await renderCams();
    }
    if (vids.length) {
      if (!cur) { alert("Hãy tạo hoặc chọn một sự kiện trước khi thả video."); return; }
      const totalBytes = vids.reduce((s, f) => s + f.size, 0) || 1;
      let doneBytes = 0;
      for (let i = 0; i < vids.length; i++) {
        const f = vids[i];
        await new Promise((resolve, reject) => {
          const xhr = new XMLHttpRequest();
          xhr.open("POST", `/api/p/${encodeURIComponent(cur)}/upload?filename=${encodeURIComponent(f.name)}`);
          xhr.upload.onprogress = ev => {
            if (!ev.lengthComputable) return;
            const pct = Math.round(((doneBytes + ev.loaded) / totalBytes) * 100);
            $("#jobBar").style.width = pct + "%";
            toast(`Đang nhận video ${i + 1}/${vids.length}: ${f.name} (${pct}%)`);
          };
          xhr.onload = () => xhr.status < 300 ? resolve() : reject(new Error(xhr.responseText || "Upload lỗi"));
          xhr.onerror = () => reject(new Error("Lỗi kết nối khi tải video"));
          xhr.send(f);
        });
        doneBytes += f.size;
      }
      $("#jobBar").style.width = "0%";
      toast(`Đã nhận ${vids.length} video — đang đọc thông số…`);
      await api(`/api/p/${cur}/run/import`, {});
      await load(); poll();
    }
    if (!luts.length && !vids.length) {
      alert("Chỉ hỗ trợ kéo thả file Video (MP4, MOV, MXF, MKV…) hoặc file màu LUT (.cube).");
    }
  });
})();

function renderClips() {
  const st = {new: "mới", proxy: "có proxy", analyzed: "đã phân tích"};
  const empty = !P.clips.length;
  $("#dropEmpty").classList.toggle("hide", !empty);
  $("#hintFootage").innerHTML = empty
    ? "👉 <b>Bắt đầu:</b> Kéo thả video vào khung bên dưới hoặc bấm nút <b>Import</b> ở góc trên."
    : "👉 <b>Bước tiếp theo:</b> Tích chọn video cần làm rồi bấm <b>ADD LUT →</b> để kiểm tra màu, hoặc bấm <b>⚡ Delog nhanh</b> để xuất luôn file MP4 chuẩn gốc.";
  $("#clips tbody").innerHTML = P.clips.map(c => {
    const ck = footSel.has(c.id);
    const br = c.bitrate ? ` · ${c.bitrate}M` : "";
    const [ew, eh] = effDims(c);
    const rb = c.user_rot ? ` <span class="badge rot" title="Đã xoay ${c.user_rot}°">${rotLabel(c.user_rot)}</span>` : "";
    const ab = c.audio_fill ? ` <span class="badge afill" title="Fill Audio ${afillLabel(c.audio_fill)}">🔊 ${afillLabel(c.audio_fill)}</span>` : "";
    return `<tr data-id="${c.id}" class="${c.id === selClip ? "sel" : ""} ${ck ? "checked" : ""}">
      <td class="chkcol"><input type="checkbox" class="clip-chk" data-id="${c.id}" ${ck ? "checked" : ""}></td>
      <td>${hms(c.t || c.start)}</td><td title="${c.path}">${c.name}</td><td>${c.camera}</td>
      <td>${ew}×${eh} ${Math.round(c.fps)}p ${c.bit_depth}bit${br}${rb}${ab}</td><td>${fmtDur(c.duration)}</td>
      <td><span class="badge ${c.profile.is_log ? "log" : ""}">${c.profile.label}</span></td>
      <td>${st[c.status] || c.status}${c.metrics && c.metrics.shaky_head ? ' <span class="badge log">đầu rung</span>' : ""}</td></tr>`;
  }).join("");
  $$("#clips tbody .clip-chk").forEach(cb => {
    cb.onclick = e => e.stopPropagation();
    cb.onchange = e => {
      const id = cb.dataset.id;
      if (cb.checked) footSel.add(id); else footSel.delete(id);
      cb.closest("tr")?.classList.toggle("checked", cb.checked);
      syncFootSelUI();
    };
  });
  $$("#clips tbody tr").forEach(tr => tr.onclick = () => showClip(tr.dataset.id));
  syncFootSelUI();
  if (!selClip && P.clips.length) showClip(P.clips[0].id);
}
function showClip(id) {
  selClip = id; const c = P.clips.find(x => x.id === id); if (!c) return;
  $$("#clips tbody tr").forEach(tr => tr.classList.toggle("sel", tr.dataset.id === id));
  const pl = $("#player");
  const rawUrl = `/api/p/${encodeURIComponent(cur)}/clip/${encodeURIComponent(c.id)}/raw`;
  const streamUrl = `/api/p/${encodeURIComponent(cur)}/clip/${encodeURIComponent(c.id)}/stream`;
  pl.dataset.mode = "raw";
  pl.onerror = () => {
    if (pl.dataset.mode === "raw") {
      pl.dataset.mode = "stream";
      pl.src = streamUrl;
      const b = $("#clipStreamNote");
      if (b) b.textContent = " (chuyển mã tạm từ file gốc để xem trên trình duyệt)";
    }
  };
  if (pl.dataset.clipId !== c.id) {
    pl.dataset.clipId = c.id;
    pl.src = rawUrl;
  }
  applyPlayerRot(c.user_rot || 0);
  setPlayerAudioFill(c.audio_fill || "");
  syncFootToolsUI();
  const n = P.candidates.filter(k => k.clip === id);
  const [ew, eh] = effDims(c);
  const spec = `${ew}×${eh} · ${c.fps}fps · ${c.bitrate || "?"} Mbps · ${c.bit_depth}bit ${(c.vcodec || "").toUpperCase()}`;
  const rb = c.user_rot ? ` <span class="badge rot">${rotLabel(c.user_rot)}</span>` : "";
  const ab = c.audio_fill ? ` <span class="badge afill">🔊 Fill ${afillLabel(c.audio_fill)}</span>` : "";
  $("#clipInfo").innerHTML = `<b>${c.name}</b> · ${c.camera} · ${c.profile.label}<br>
    <span class="badge ok">File gốc</span> ${spec}${rb}${ab}<span id="clipStreamNote" class="muted"></span><br>${c.path}<br>
    ${n.length} khoảnh khắc: ${n.map(k => `<a class="jump" data-t="${k.in}">${k.id}</a>`).join(" ")}`;
  $$(".jump").forEach(a => { a.style.cursor = "pointer"; a.onclick = () => { $("#player").currentTime = +a.dataset.t; $("#player").play(); }; });
  drawChart(c);
}
function drawChart(c) {
  const cv = $("#qchart"), g = cv.getContext("2d"); g.clearRect(0, 0, cv.width, cv.height);
  if (!c.metrics) return;
  const line = (arr, col) => { g.strokeStyle = col; g.beginPath();
    arr.forEach((v, i) => { const x = i / Math.max(1, arr.length - 1) * cv.width, y = cv.height - v * cv.height; i ? g.lineTo(x, y) : g.moveTo(x, y); });
    g.stroke(); };
  line(c.metrics.quality_series, "#57c27a"); line(c.metrics.shake_series, "#e05a5a");
  g.fillStyle = "#2ea04355";
  P.candidates.filter(k => k.clip === c.id && isKept(k)).forEach(k => {
    g.fillRect(k.in / c.duration * cv.width, 0, (k.out - k.in) / c.duration * cv.width, 6); });
}

// ---------------- 2 mau
const lutOpts = (sel, sug) => `<option value="">— Không dùng LUT —</option>` + LUTS.map(l =>
  `<option value="${l.path}" ${l.path === sel ? "selected" : ""}>${l.path === sug ? "★ " : ""}${l.name} (${l.origin})</option>`).join("");

async function renderCams() {
  $("#optDelog").checked = P.settings.delog; $("#optProxyLut").checked = P.settings.proxy_with_lut;
  LUTS = await api("/api/luts");
  const used = P.clips.filter(c => c.use !== false).length;
  $("#useCount").textContent = `${used}/${P.clips.length} clip đang dùng`;
  $("#toSelect").textContent = `Đưa ${used} clip đã tick sang Chọn cảnh →`;
  const tv = P.thumb_v || 0;
  const camLut = cam => (cam.delog && cam.lut) || "";
  // moi video la mot o rieng: anh (da ap LUT) + tick dung + nhap de zoom to + LUT rieng
  const cell = (c, cam) => {
    const own = "clip_lut" in c, lut = own ? (c.clip_lut || "") : camLut(cam);
    return `<div class="lc ${c.use === false ? "off" : ""} ${own ? "own" : ""}" data-id="${c.id}" title="${c.path}">
      <div class="lc-img" title="Nhấp để phóng to xem màu">
        <input type="checkbox" class="use" ${c.use === false ? "" : "checked"} title="Tick dùng clip này">
        <img loading="lazy" src="${F("thumbs/" + c.id + ".jpg")}?v=${tv}" onerror="this.outerHTML='<span class=noimg>${c.name}</span>'">
        <span class="lc-zoom">⤢</span>
      </div>
      <div class="lc-name"><b>${c.name}</b><span class="muted small">${fmtDur(c.duration)}</span></div>
      <div class="lc-meta"><span class="badge ${c.profile.is_log ? "log" : "ok"}">${c.profile.label}</span>
        ${own ? `<a class="lc-reset" title="Dùng lại LUT chung của máy">↺ theo máy</a>` : ""}</div>
      <select class="lut">${lutOpts(lut, cam.suggested)}</select>
    </div>`;
  };
  $("#cams").innerHTML = Object.values(P.cameras).map(cam => `<div class="camgrp" data-key="${cam.key}">
    <div class="row camhead"><b>${cam.camera}</b><span class="badge ${cam.is_log ? "log" : "ok"}">${cam.profile}</span>
      <span class="muted small">${cam.count} clip</span><div class="spacer"></div>
      <label class="small">LUT cho cả máy <select class="camlut">${lutOpts(camLut(cam), cam.suggested)}</select></label>
      <label class="small" title="Khớp giờ giữa các máy">Lệch giờ (giây) <input type="number" class="off" value="${cam.offset || 0}" step="1" style="width:80px"></label>
    </div>
    <div class="lutgrid">${P.clips.filter(c => c.cam_key === cam.key).map(c => cell(c, cam)).join("")}</div></div>`).join("")
    || `<p class="muted">Chưa import footage.</p>`;
  $$("#cams .camgrp").forEach(el => {
    const key = el.dataset.key, send = async b => { toast("Đang áp LUT…"); await api(`/api/p/${cur}/camera`, {key, ...b}); load(); };
    el.querySelector(".camlut").onchange = e => send({lut: e.target.value || null, delog: !!e.target.value});
    el.querySelector(".off").onchange = e => send({offset: +e.target.value});
  });
  $$("#cams .lc").forEach(el => {
    const id = el.dataset.id, setLut = async b => {
      el.classList.add("busy"); await api(`/api/p/${cur}/clip`, {id, ...b}); load(); };
    el.querySelector(".lut").onchange = e => setLut({lut: e.target.value || null});
    const rs = el.querySelector(".lc-reset"); if (rs) rs.onclick = () => setLut({reset_lut: true});
    const cb = el.querySelector(".use");
    cb.onclick = e => e.stopPropagation();
    cb.onchange = async e => {
      const c = P.clips.find(x => x.id === id);
      c.use = e.target.checked; el.classList.toggle("off", !c.use);
      const u = P.clips.filter(x => x.use !== false).length;
      $("#useCount").textContent = `${u}/${P.clips.length} clip đang dùng`;
      $("#toSelect").textContent = `Đưa ${u} clip đã tick sang Chọn cảnh →`;
      await api(`/api/p/${cur}/clip`, {id, use: c.use});
    };
    el.querySelector(".lc-img").onclick = () => openLutZoom(id);
  });
}

function loadLutZoomImg() {
  if (!LZ) return;
  const img = $("#lzImg"), ld = $("#lzLoading");
  ld.classList.remove("hide");
  const u = `/api/p/${encodeURIComponent(cur)}/clip/${encodeURIComponent(LZ.id)}/look?split=${LZ.split}&t=${LZ.t.toFixed(2)}&v=${Date.now()}`;
  img.onload = () => ld.classList.add("hide");
  img.onerror = () => ld.classList.add("hide");
  img.src = u;
}
function openLutZoom(id) {
  const c = P.clips.find(x => x.id === id); if (!c) return;
  const cam = P.cameras[c.cam_key] || {};
  const own = "clip_lut" in c, lut = own ? (c.clip_lut || "") : ((cam.delog && cam.lut) || "");
  const defT = Math.max(0, Math.min(c.duration * 0.4, c.duration - 0.5));
  LZ = {id, split: 0, t: defT};
  const [ew, eh] = effDims(c);
  $("#lzName").textContent = c.name;
  $("#lzMeta").textContent = `${c.camera} · ${c.profile.label} · ${ew}×${eh} ${Math.round(c.fps)}p` + (c.user_rot ? ` · ${rotLabel(c.user_rot)}` : "");
  $$("#lzMode a").forEach(a => a.classList.toggle("on", a.dataset.sp === "0"));
  $("#lzTime").max = Math.max(0.1, c.duration - 0.05).toFixed(2);
  $("#lzTime").value = defT.toFixed(2);
  $("#lzTimeLbl").textContent = defT.toFixed(1) + "s";
  $("#lzLut").innerHTML = lutOpts(lut, cam.suggested);
  $("#lzReset").classList.toggle("hide", !own);
  loadLutZoomImg();
  $("#dlgLut").showModal();
}
$$("#lzMode a").forEach(a => a.onclick = () => {
  if (!LZ) return;
  LZ.split = +a.dataset.sp;
  $$("#lzMode a").forEach(x => x.classList.toggle("on", x === a));
  loadLutZoomImg();
});
$("#lzTime").oninput = e => { if (LZ) $("#lzTimeLbl").textContent = (+e.target.value).toFixed(1) + "s"; };
$("#lzTime").onchange = e => { if (!LZ) return; LZ.t = +e.target.value; loadLutZoomImg(); };
$("#lzLut").onchange = async e => {
  if (!LZ) return;
  $("#lzLoading").classList.remove("hide");
  await api(`/api/p/${cur}/clip`, {id: LZ.id, lut: e.target.value || null});
  P = await api(`/api/p/${encodeURIComponent(cur)}`);
  $("#lzReset").classList.remove("hide");
  loadLutZoomImg(); renderCams();
};
$("#lzReset").onclick = async () => {
  if (!LZ) return;
  $("#lzLoading").classList.remove("hide");
  await api(`/api/p/${cur}/clip`, {id: LZ.id, reset_lut: true});
  P = await api(`/api/p/${encodeURIComponent(cur)}`);
  const c = P.clips.find(x => x.id === LZ.id), cam = P.cameras[c.cam_key] || {};
  $("#lzLut").innerHTML = lutOpts((cam.delog && cam.lut) || "", cam.suggested);
  $("#lzReset").classList.add("hide");
  loadLutZoomImg(); renderCams();
};
$("#lzClose").onclick = () => $("#dlgLut").close();
$("#dlgLut").addEventListener("close", () => { LZ = null; });
bindBackdropClose($("#dlgLut"));
const setUse = async use => { await api(`/api/p/${cur}/clip`, {ids: P.clips.map(c => c.id), use}); load(); };
$("#useAll").onclick = () => setUse(true);
$("#useNone").onclick = () => setUse(false);
const gotoPage = pg => $(`#steps a[data-page=${pg}]`).click();
$("#toSelect").onclick = async () => {
  const uc = P.clips.filter(c => c.use !== false);
  if (!uc.length) { alert("Chưa tick clip nào."); return; }
  // tao proxy cho clip da tick (clip da co proxy dung LUT thi bo qua) de xem duoc tren trinh duyet
  await api(`/api/p/${cur}/run/proxy`, {}).catch(() => null);
  gotoPage("select"); poll();
};
$("#clearUnused").onclick = async () => {
  const n = P.clips.filter(c => c.use === false).length;
  if (!n) { alert("Chưa có clip nào bị bỏ tick."); return; }
  if (!confirm(`Loại ${n} clip không dùng khỏi sự kiện?\n(File gốc KHÔNG bị xóa; Import lại cũng không nạp lại các clip này.)`)) return;
  const r = await api(`/api/p/${cur}/clips/clear-unused`, {}); toast(`Đã loại ${r.removed} clip`); load();
};
$("#optDelog").onchange = e => api(`/api/p/${cur}/settings`, {settings: {delog: e.target.checked}});
$("#optProxyLut").onchange = e => api(`/api/p/${cur}/settings`, {settings: {proxy_with_lut: e.target.checked}});
$("#addLutFile").onclick = async () => {
  const r = await api("/api/pick-folder", {multi_lut: true});
  if (!r.paths?.length) return;
  const res = await api("/api/luts/import", {paths: r.paths});
  if (res.added?.length) {
    toast(`✓ Đã thêm ${res.added.length} file LUT: ${res.added.join(", ")}`);
    await renderCams();
  } else {
    alert("Vui lòng chọn file LUT định dạng .cube");
  }
};

// ---------------- 3 chon canh
const smode = () => (P?.settings?.select_mode) || "manual";
const usedClips = () => P.clips.filter(c => c.use !== false);
const hasProxy = c => !!c.proxy;
$$("#smode a").forEach(a => a.onclick = async () => {
  P.settings.select_mode = a.dataset.m; renderCands();
  await api(`/api/p/${cur}/settings`, {settings: {select_mode: a.dataset.m}});
});
$$("#filt a").forEach(a => a.onclick = () => { filt = a.dataset.f; $$("#filt a").forEach(x => x.classList.toggle("on", x === a)); renderCands(); });
$("#mProxy").onclick = async () => { await api(`/api/p/${cur}/run/proxy`, {}); poll(); };
$("#cPrep").onclick = async () => { await api(`/api/p/${cur}/run/prep`, {}); poll(); };
function proxyBadgeHTML(c) {
  const live = proxyLive[c.id];
  if (live && live.state === "running") {
    const pct = Math.round((live.progress || 0) * 100);
    return `<span class="pstate ing"><span>⏳ Đang tạo proxy ${pct}%</span><span class="pbar"><i style="width:${pct}%"></i></span></span>`;
  }
  if (live && live.state === "queued") {
    return `<span class="pstate wait"><span>⏳ Đang chờ tạo proxy…</span></span>`;
  }
  if (live && live.state === "error") {
    return `<span class="pstate err">⚠ Lỗi tạo proxy</span>`;
  }
  if (hasProxy(c) || (live && live.state === "done")) {
    return `<span class="pstate ok">✓ Đã tạo proxy</span>`;
  }
  return `<span class="pstate no">Chưa có proxy</span>`;
}
function updateProxyOverlays() {
  if (!P) return;
  $$("#mclips .ct").forEach(el => {
    const c = P.clips.find(x => x.id === el.dataset.id);
    if (!c) return;
    const old = el.querySelector(".pstate");
    if (old) old.outerHTML = proxyBadgeHTML(c);
  });
}
function showProxyDoneBanner(msg) {
  const b = $("#proxyDoneBanner");
  if (!b) return;
  b.innerHTML = `<span>✓ ${msg}</span><button class="ghost" onclick="this.parentElement.classList.add('hide')">✕</button>`;
  b.classList.remove("hide");
}
function renderSelectTop() {
  const m = smode(), uc = usedClips();
  $$("#smode a").forEach(x => x.classList.toggle("on", x.dataset.m === m));
  $("#manualPane").style.display = m === "manual" ? "" : "none";
  $("#claudePane").style.display = m === "claude" ? "" : "none";
  const np = uc.filter(c => !hasProxy(c)).length;
  $("#mInfo").textContent = `${uc.length} clip đã tick` + (np ? ` · ${np} chưa có proxy` : " · đã có đủ proxy");
  $("#mProxy").style.display = np ? "" : "none";
  const na = uc.filter(c => c.status === "analyzed").length;
  $("#cInfo").textContent = `${uc.length} clip đã tick · ${na} đã phân tích`;
  $("#cPrep").textContent = na < uc.length ? `Phân tích ${uc.length - na} clip còn lại` : "Phân tích lại";
  $("#cutsTitle").textContent = m === "manual" ? "Các đoạn đã cắt" : "Khoảnh khắc app / Claude chọn";
  if (m !== "manual") return;
  const cuts = {}; (P.candidates || []).filter(k => k.status === "manual").forEach(k => cuts[k.clip] = (cuts[k.clip] || 0) + 1);
  const tv = P.thumb_v || 0;
  $("#mclips").innerHTML = uc.map(c => `<div class="ct" data-id="${c.id}" title="${c.path}">
      <img loading="lazy" src="${F("thumbs/" + c.id + ".jpg")}?v=${tv}" onerror="this.outerHTML='<span class=noimg>${c.name}</span>'">
      ${cuts[c.id] ? `<span class="ncut">${cuts[c.id]} đoạn</span>` : ""}${proxyBadgeHTML(c)}
      <div>${hms(c.t || c.start)} · ${c.name} · ${fmtDur(c.duration)}</div></div>`).join("")
    || `<p class="muted">Chưa có clip nào được tick — sang mục <b>Màu &amp; LUT</b> tick clip rồi bấm “Đưa clip đã tick sang Chọn cảnh”.</p>`;
  $$("#mclips .ct").forEach(el => el.onclick = () => openClip(P.clips.find(c => c.id === el.dataset.id)));
}
function renderCands() {
  renderSelectTop();
  const m = smode();
  const all = (P.candidates || []).filter(c => (c.status === "manual") === (m === "manual"));
  const list = m === "manual" ? all : all.filter(c => filt === "all" ? true : filt === "keep" ? isKept(c) : c.status === filt);
  const kept = all.filter(isKept);
  $("#selCount").textContent = `${kept.length} cảnh giữ · ${fmtDur(kept.reduce((s, c) => s + ((c.out_f ?? c.out) - (c.in_f ?? c.in)), 0))}` +
    (m === "manual" ? "" : ` · ${all.length} khoảnh khắc`);
  $("#summary").textContent = m === "claude" && P.claude_summary ? "Claude: " + P.claude_summary : "";
  const cm = Object.fromEntries(P.clips.map(c => [c.id, c]));
  const bar = (v, col) => `<span><i style="width:${Math.round(v * 100)}%;background:${col}"></i></span>`;
  $("#cands").innerHTML = list.map(c => {
    const k = isKept(c), man = c.status === "manual";
    const cls = k ? "k" : c.status === "dup" ? "d" : c.status === "reject" ? "r" : "";
    const a = c.in_f ?? c.in, b = c.out_f ?? c.out;
    return `<div class="cand ${cls}" data-id="${c.id}">
      <div class="th">${c.frames.map(f => `<img loading="lazy" src="${F("frames/" + f)}">`).join("")}</div>
      <div class="meta"><b>${c.id}</b><span>${hms(c.time)}</span><span>${a.toFixed(1)}→${b.toFixed(1)}s (${fmtDur(b - a)})</span>
        <span class="tag ${c.status}">${{pick: "tự chọn", dup: "trùng " + (c.dup_of || ""), reject: "loại: " + c.reason, manual: "thủ công"}[c.status]}</span>
        ${c.loud ? '<span class="tag dup">ồn/vỗ tay</span>' : ""}${c.rating ? `<span>${"★".repeat(c.rating)}</span>` : ""}
        <span class="muted" title="${cm[c.clip]?.path}">${cm[c.clip]?.name || ""}</span></div>
      ${man ? "" : `<div class="bars" title="chất lượng · nét · ổn định · sáng">${bar(c.quality, "#57c27a")}${bar(c.sharp, "#5a9be0")}${bar(1 - c.shake, "#d0a040")}${bar(c.exposure, "#c0c0c0")}</div>`}
      <div class="act"><button class="tg">${k ? "✓ Giữ" : "Bỏ"}</button><input class="lb" value="${c.label || ""}" placeholder="nhãn (Trao giải, MC…)" title="${c.note || ""}">
        ${man ? '<button class="ghost del" title="Xóa đoạn này">✕</button>' : ""}</div>
    </div>`;
  }).join("") || `<p class="muted">${m === "manual" ? "Chưa cắt đoạn nào — bấm vào một clip ở trên để bắt đầu." : "Chưa có khoảnh khắc — bấm “Phân tích clip đã tick”."}</p>`;
  $$(".cand").forEach(el => {
    const id = el.dataset.id, c = all.find(x => x.id === id);
    el.querySelector(".tg").onclick = async () => { c.final = !isKept(c); await api(`/api/p/${cur}/cand`, {id, final: c.final}); renderCands(); };
    el.querySelector(".lb").onchange = e => { c.label = e.target.value; api(`/api/p/${cur}/cand`, {id, label: c.label}); };
    el.querySelector(".th").onclick = () => play(c);
    const d = el.querySelector(".del");
    if (d) d.onclick = async () => { if (!confirm(`Xóa đoạn ${id}?`)) return; await api(`/api/p/${cur}/cut/delete`, {id}); await load(); };
  });
}
// trinh xem + thanh cat dau/duoi keo tren player
// TR = {c: canh dang sua | null (che do them doan moi), clip, dur, a, b}
let TR = null;
function openPlayer(clip, c, a, b) {
  if (!hasProxy(clip)) {
    if (confirm(`${clip.name} chưa có proxy để xem trên trình duyệt. Tạo proxy cho các clip đã tick ngay?`))
      api(`/api/p/${cur}/run/proxy`, {}).then(poll);
    return;
  }
  const v = $("#pv");
  const pvKey = `${clip.proxy_lut || ""}|${clip.proxy_rot || 0}|${clip.proxy_afill || ""}`;
  v.src = F(`proxies/${clip.id}.mp4`) + `?v=${encodeURIComponent(pvKey)}`;
  TR = {c, clip, dur: clip.duration, a, b};
  $("#pvSave").textContent = c ? "Lưu điểm cắt" : "＋ Thêm đoạn";
  $("#pvReset").style.display = c && c.status !== "manual" ? "" : "none";
  $("#pvLabel").value = c?.label || "";
  v.onloadedmetadata = () => { TR.dur = v.duration || TR.dur; if (!c && TR.b > TR.dur) TR.b = TR.dur; drawTrim(); v.currentTime = TR.a; v.play(); };
  v.ontimeupdate = () => { if (TR && !TR.drag && !v.paused && v.currentTime >= TR.b) v.currentTime = TR.a; drawTrim(); };
  drawTrim(); $("#dlgPlay").showModal();
}
function openClip(clip) { openPlayer(clip, null, 0, clip.duration); }
function play(c) { const clip = P.clips.find(x => x.id === c.clip); playCand = c; openPlayer(clip, c, c.in_f ?? c.in, c.out_f ?? c.out); }
function drawTrim() {
  if (!TR) return;
  const pct = t => (t / TR.dur * 100) + "%", c = TR.c;
  const s0 = c && c.status !== "manual" ? c.seg_in : 0, s1 = c && c.status !== "manual" ? c.seg_out : 0;
  $("#trim .tseg").style.left = pct(s0); $("#trim .tseg").style.width = `calc(${pct(s1)} - ${pct(s0)})`;
  $("#trim .tcuts").innerHTML = (P.candidates || []).filter(k => k.status === "manual" && k.clip === TR.clip.id && k !== c)
    .map(k => `<span title="${k.id}" style="left:${pct(k.in_f ?? k.in)};width:calc(${pct(k.out_f ?? k.out)} - ${pct(k.in_f ?? k.in)})"></span>`).join("");
  $("#trim .trange").style.left = pct(TR.a); $("#trim .trange").style.width = `calc(${pct(TR.b)} - ${pct(TR.a)})`;
  $("#trim .tin").style.left = pct(TR.a); $("#trim .tout").style.left = pct(TR.b);
  $("#trim .tplay").style.left = pct($("#pv").currentTime || 0);
  $("#pvInfo").textContent = `${c ? c.id : TR.clip.name} · đang xem ${($("#pv").currentTime || 0).toFixed(2)}s · vào ${TR.a.toFixed(2)}s → ra ${TR.b.toFixed(2)}s · dài ${(TR.b - TR.a).toFixed(2)}s`;
}
(() => {
  const bar = $("#trim"), v = $("#pv");
  const tAt = e => { const r = bar.getBoundingClientRect(); return Math.max(0, Math.min(TR.dur, (e.clientX - r.left) / r.width * TR.dur)); };
  bar.onpointerdown = e => {
    if (!TR) return;
    const h = e.target.closest(".thandle");
    TR.drag = h ? (h.classList.contains("tin") ? "a" : "b") : "seek";
    bar.setPointerCapture(e.pointerId); v.pause(); move(e);
  };
  const move = e => {
    if (!TR?.drag) return;
    const t = +tAt(e).toFixed(2);
    if (TR.drag === "a") TR.a = Math.min(t, TR.b - 0.3);
    else if (TR.drag === "b") TR.b = Math.max(t, TR.a + 0.3);
    v.currentTime = TR.drag === "a" ? TR.a : TR.drag === "b" ? TR.b : t;   // xem ngay khung tai diem keo
    drawTrim();
  };
  bar.onpointermove = move;
  bar.onpointerup = () => { if (TR) { if (TR.drag === "a") v.currentTime = TR.a; TR.drag = null; } };
})();
$("#pvSave").onclick = async () => {
  const c = TR.c, a = +TR.a.toFixed(2), b = +TR.b.toFixed(2), label = $("#pvLabel").value.trim();
  if (!c || c.status === "manual") {
    // them moi (hoac sua) doan cat thu cong
    const k = await api(`/api/p/${cur}/cut`, {clip: TR.clip.id, in: a, out: b, label, id: c?.id});
    toast(`${c ? "Đã sửa" : "Đã thêm"} đoạn ${k.id}: ${a}s → ${b}s`);
    P = await api(`/api/p/${encodeURIComponent(cur)}`);
    if (c) TR.c = P.candidates.find(x => x.id === k.id);
    else { TR.a = Math.min(b, TR.dur - 0.5); TR.b = TR.dur; $("#pvLabel").value = ""; }  // goi y doan tiep theo
    renderCands(); drawTrim();
  } else {
    c.in_f = a; c.out_f = b;
    if (label !== (c.label || "")) { c.label = label; await api(`/api/p/${cur}/cand`, {id: c.id, label}); }
    await api(`/api/p/${cur}/cand`, {id: c.id, in_f: a, out_f: b}); toast(`Đã lưu điểm cắt ${c.id}: ${a}s → ${b}s`);
    renderCands();
  }
};
$("#pvReset").onclick = () => { TR.a = TR.c.in; TR.b = TR.c.out; $("#pv").currentTime = TR.a; drawTrim(); };
$("#pvPlay").onclick = () => { const v = $("#pv"); if (v.paused) { if (v.currentTime >= TR.b || v.currentTime < TR.a) v.currentTime = TR.a; v.play(); } else v.pause(); };
$("#pvClose").onclick = () => $("#dlgPlay").close();
$("#dlgPlay").addEventListener("close", () => { $("#pv").pause(); TR = null; });
bindBackdropClose($("#dlgPlay"), () => !TR?.drag);
bindBackdropClose($("#dlgNew"));
$("#dlgPlay").addEventListener("keydown", e => {
  if (!TR || e.target.tagName === "INPUT") return;
  const t = +$("#pv").currentTime.toFixed(2);
  if (e.key === "i" || e.key === "I") { TR.a = Math.min(t, TR.b - 0.3); drawTrim(); }
  else if (e.key === "o" || e.key === "O") { TR.b = Math.max(t, TR.a + 0.3); drawTrim(); }
  else if (e.key === " ") { e.preventDefault(); $("#pvPlay").click(); }
});

const copy = id => navigator.clipboard.writeText($(id).textContent).then(() =>
  toast(`Đã copy lệnh — dán vào ${S?.claude?.mode === "antigravity" ? "Antigravity" : "Claude Code"}`));
$("#copySelect").onclick = () => copy("#cmdSelect");
$("#copyRecap").onclick = () => copy("#cmdRecap");
const copyAndOpenAgy = async id => {
  await copy(id);
  await api("/api/antigravity/open", {});
  toast("Đã copy lệnh & mở Antigravity — dán (Ctrl+V) vào chat Antigravity rồi bấm Nạp kết quả");
};
$("#openAgy1").onclick = () => copyAndOpenAgy("#cmdSelect");
$("#openAgy2").onclick = () => copyAndOpenAgy("#cmdRecap");
const loadClaude = async () => {
  const r = await api(`/api/p/${cur}/claude/load`, {});
  toast(r.selection_error ? r.selection_error : `Đã nạp ${r.selection || 0} cảnh từ Claude · recap ${r.recap_items} shot`);
  await load(); recapPreview();
};
$("#loadClaude").onclick = loadClaude; $("#loadClaude2").onclick = loadClaude;

// ---------------- 4 recap
function renderRecapForm() {
  const r = P.recap;
  $("#rTitle").value = r.title || ""; $("#rSub").value = r.subtitle || ""; $("#rDur").value = r.duration;
  $("#rAspect").value = r.aspect; $("#rMusic").value = r.music || ""; $("#rLogo").value = r.logo || "";
  $("#rBeat").checked = r.beat_sync !== false; $("#rUseClaude").checked = r.use_claude !== false;
}
$("#saveRecap").onclick = async () => {
  await api(`/api/p/${cur}/settings`, {recap: {title: $("#rTitle").value, subtitle: $("#rSub").value, duration: +$("#rDur").value,
    aspect: $("#rAspect").value, music: $("#rMusic").value.trim(), logo: $("#rLogo").value.trim(),
    beat_sync: $("#rBeat").checked, use_claude: $("#rUseClaude").checked}});
  await load(); await api(`/api/p/${cur}/claude/package`, {}); recapPreview();
};
$$("[data-pickfile]").forEach(b => b.onclick = async () => {
  const types = b.dataset.types === "audio" ? [["Âm thanh", "*.mp3 *.wav *.m4a *.aac *.flac"]] : [["Ảnh", "*.png *.jpg *.jpeg"]];
  const r = await api("/api/pick-folder", {file: true, types}); if (r.path) $("#" + b.dataset.pickfile).value = r.path;
});
async function recapPreview() {
  if (!cur || !P || !P.candidates?.length) { $("#recapList").innerHTML = '<p class="muted">Chưa có cảnh — chạy Phân tích trước.</p>'; return; }
  const r = await api(`/api/p/${cur}/recap/preview`);
  $("#recapSrc").textContent = `${r.source === "claude" ? "Kịch bản Claude" : "Tự dựng"} · ${r.items.length} shot · ${fmtDur(r.total)}`;
  const cands = Object.fromEntries(P.candidates.map(c => [c.id, c]));
  let t = 0;
  $("#recapList").innerHTML = r.items.map(i => { const c = cands[i.cand], s = t; t += i.dur;
    return `<div class="shot ${i.audio === "source" ? "src" : ""}">${c ? `<img src="${F("frames/" + c.frames[1])}">` : `<div style="aspect-ratio:16/9;background:#000;display:grid;place-items:center">LOGO</div>`}
      <div><b>${i.cand || "logo"}</b> ${fmtDur(s)} +${i.dur.toFixed(1)}s ${i.audio === "source" ? "🎙" : "♪"} ${c?.label || ""}</div></div>`; }).join("");
}

// ---------------- 5 xuat
$$("#which a").forEach(a => a.onclick = () => { which = a.dataset.w; $$("#which a").forEach(x => x.classList.toggle("on", x === a)); whichUI(); });
function expBadgeHTML(c) {
  const live = exportLive[c.id];
  if (!live) return "";
  if (live.state === "running") {
    const pct = Math.round((live.progress || 0) * 100);
    return `<span class="pstate ing"><span>🎬 Đang xuất ${pct}%</span><span class="pbar"><i style="width:${pct}%"></i></span></span>`;
  }
  if (live.state === "queued") return `<span class="pstate wait"><span>⏳ Đang chờ xuất…</span></span>`;
  if (live.state === "done") return `<span class="pstate ok">✓ Đã xuất xong</span>`;
  if (live.state === "error") return `<span class="pstate err">⚠ Lỗi xuất</span>`;
  return "";
}
function renderExportClips() {
  const box = $("#exportClips");
  if (!box || !P) return;
  const clips = P.clips.filter(c => c.use !== false);
  const mode = $("[name=dmode]:checked")?.value || "each";
  const showThumbs = which === "delog" && clips.length > 0 && (clips.length === 1 || mode === "each");
  box.style.display = showThumbs ? "" : "none";
  if (!showThumbs) return;
  box.classList.toggle("single", clips.length === 1);
  const tv = P.thumb_v || 0;
  box.innerHTML = clips.map(c => `<div class="ct" data-id="${c.id}" title="${c.name}">
      <img loading="lazy" src="${F("thumbs/" + c.id + ".jpg")}?v=${tv}" onerror="this.outerHTML='<span class=noimg>${c.name}</span>'">
      ${expBadgeHTML(c)}
      <div>${c.name} · ${fmtDur(c.duration)}</div></div>`).join("");
}
function updateExportOverlays(s) {
  if (!P) return;
  const isExp = s && s.running && (s.task === "export_delog" || s.task === "export_mp4");
  const mode = $("[name=dmode]:checked")?.value || "each";
  const clips = P.clips.filter(c => c.use !== false);
  const useThumbBar = (exportModeLive === "each") || (which === "delog" && (clips.length === 1 || mode === "each") && exportModeLive !== "merge");
  $$("#exportClips .ct").forEach(el => {
    const c = P.clips.find(x => x.id === el.dataset.id);
    if (!c) return;
    const old = el.querySelector(".pstate");
    const html = expBadgeHTML(c);
    if (old) {
      if (html) old.outerHTML = html;
      else old.remove();
    } else if (html) {
      el.insertAdjacentHTML("beforeend", html);
    }
  });
  const mb = $("#mergeRenderBar");
  if (mb) {
    const showMerge = isExp && !useThumbBar;
    mb.classList.toggle("hide", !showMerge);
    if (showMerge) {
      const pct = Math.round((s.progress || 0) * 100);
      $("#mergeProgTxt").textContent = s.task === "export_delog" ? "🎬 Đang gom & xuất video…" : "🎬 Đang xuất video…";
      $("#mergeProgPct").textContent = pct + "%";
      $("#mergeProgFill").style.width = pct + "%";
    }
  }
}
function whichUI() {
  const d = which === "delog";
  $("#delogOpts").style.display = d ? "" : "none";
  $("#eAspectL").style.display = which === "selects" ? "" : "none";
  if (!P) return;
  const n = P.clips.filter(c => c.use !== false).length;
  $("#delogN").textContent = ` · ${n} clip được tick ở mục Màu & LUT` + (n === 1 ? " → xuất 1 video" : "");
  $$("[name=dmode]").forEach(r => r.disabled = n <= 1);
  renderExportClips();
}
$$("[name=dmode]").forEach(r => r.onchange = renderExportClips);
$("#pickOut").onclick = async () => { const r = await api("/api/pick-folder", {}); if (r.path) { $("#dOut").value = r.path; localStorage.ec_out = r.path; } };
$("#dOut").onchange = () => localStorage.ec_out = $("#dOut").value;
function srcSpecsSummary() {
  if (!P) return "";
  const clips = P.clips.filter(c => c.use !== false);
  const src = clips.length ? clips : P.clips;
  if (!src.length) return "Chưa có clip để nhận diện thông số gốc.";
  const resSet = [...new Set(src.map(c => effDims(c).join("×")))];
  const fpsSet = [...new Set(src.map(c => `${c.fps}fps`))];
  const brs = src.map(c => c.bitrate).filter(b => b > 0);
  const brTxt = !brs.length ? "tự tính" : (Math.min(...brs) === Math.max(...brs) ? `${brs[0]} Mbps` : `${Math.min(...brs)}–${Math.max(...brs)} Mbps`);
  const nRot = src.filter(c => (c.user_rot || 0) !== 0).length;
  const nAf = src.filter(c => !!c.audio_fill).length;
  const extra = (nRot ? ` · Đã xoay ${nRot} clip` : "") + (nAf ? ` · Fill Audio ${nAf} clip` : "");
  return `Nhận diện từ file gốc (${src.length} clip): ${resSet.join(", ")} · ${fpsSet.join(", ")} · ${brTxt} → H.264 / MP4${extra}`;
}
function applyAutoSrcUI(on) {
  $("#eAutoSrc").checked = on;
  if (on) {
    $("#eRes").value = "source"; $("#eFps").value = "source"; $("#eBr").value = "source";
    $("#eBrC").value = ""; $("#eCodec").value = "h264"; $("#eFmt").value = "mp4";
  }
  $("#eBrC").disabled = $("#eBr").value !== "custom";
}
$("#eAutoSrc").onchange = e => {
  applyAutoSrcUI(e.target.checked);
  saveExport();
};
["#eRes", "#eFps", "#eBr", "#eCodec", "#eFmt"].forEach(s => $(s).onchange = () => {
  const isMatch = $("#eRes").value === "source" && $("#eFps").value === "source" &&
    $("#eBr").value === "source" && $("#eCodec").value === "h264" && $("#eFmt").value === "mp4";
  $("#eAutoSrc").checked = isMatch;
  $("#eBrC").disabled = $("#eBr").value !== "custom";
});
function renderExport() {
  const e = P.export || {};
  const autoSrc = e.auto_source !== false;
  if (autoSrc) {
    applyAutoSrcUI(true);
  } else {
    $("#eAutoSrc").checked = false;
    $("#eRes").value = e.resolution || "source";
    $("#eFps").value = String(e.fps || "source");
    $("#eCodec").value = e.codec || "h264";
    $("#eFmt").value = e.format || "mp4";
    const custom = !isNaN(parseFloat(e.bitrate));
    $("#eBr").value = custom ? "custom" : (e.bitrate || "source");
    $("#eBrC").value = custom ? e.bitrate : "";
    $("#eBrC").disabled = !custom;
  }
  $("#eAspect").value = e.aspect || "16:9"; $("#eSrc").value = e.quality_source || "original";
  $("#srcExportInfo").textContent = srcSpecsSummary();
  $("#dOut").value = localStorage.ec_out || ""; whichUI();
  if (!$("#ccNewName").value) $("#ccNewName").value = P.name || "";
  $("#outputs").innerHTML = (P.outputs || []).slice(-10).reverse().map(o => `<div><a href="#" data-open="${o}">📁</a> ${o}</div>`).join("");
  $$("[data-open]").forEach(a => a.onclick = ev => { ev.preventDefault(); api("/api/open", {path: a.dataset.open}); });
}
const saveExport = () => api(`/api/p/${cur}/settings`, {export: {
  auto_source: $("#eAutoSrc").checked,
  resolution: $("#eRes").value,
  bitrate: $("#eBr").value === "custom" ? ($("#eBrC").value || "14") : $("#eBr").value,
  fps: $("#eFps").value === "source" ? "source" : +$("#eFps").value, codec: $("#eCodec").value,
  format: $("#eFmt").value, aspect: $("#eAspect").value, quality_source: $("#eSrc").value}});
$("#mp4").onclick = async () => {
  await saveExport();
  if (which === "delog") {
    const mode = $("[name=dmode]:checked").value;
    await api(`/api/p/${cur}/export/delog`, {mode, outdir: $("#dOut").value.trim()});
  } else await api(`/api/p/${cur}/export/mp4`, {which});
  poll();
};
let CC = [];
$$("#ccMode a").forEach(a => a.onclick = () => {
  ccMode = a.dataset.m;
  $$("#ccMode a").forEach(x => x.classList.toggle("on", x === a));
  $("#ccExistPane").style.display = ccMode === "existing" ? "" : "none";
  $("#ccNewPane").style.display = ccMode === "new" ? "" : "none";
  if (ccMode === "new" && !$("#ccNewName").value.trim() && P) $("#ccNewName").value = P.name;
});
async function loadCapcut() {
  const r = await api("/api/capcut/projects"); CC = r.projects;
  const hasAf = P && P.clips.some(c => c.use !== false && !!c.audio_fill);
  const warns = [];
  if (r.running) warns.push("⚠ CapCut đang mở — đóng hẳn CapCut trước khi tạo hoặc ghi.");
  if (hasAf) warns.push("ℹ Xoay video được áp tự động vào CapCut. Tính năng Fill Audio áp dụng khi xuất MP4 / Delog / Proxy.");
  $("#ccWarn").textContent = warns.join(" ");
  const keep = $("#ccProj").value || localStorage.ec_cc;
  $("#ccProj").innerHTML = `<option value="">— chọn project —</option>` + CC.map(p => `<option>${p.name}</option>`).join("");
  if (keep && CC.some(p => p.name === keep)) $("#ccProj").value = keep;
  fillTl();
}
function fillTl() { const p = CC.find(x => x.name === $("#ccProj").value);
  $("#ccTl").innerHTML = (p?.timelines || []).map(t => `<option>${t}</option>`).join(""); }
$("#ccProj").onchange = () => { localStorage.ec_cc = $("#ccProj").value; fillTl(); };
$("#ccRefresh").onclick = loadCapcut;
$("#ccWrite").onclick = async () => {
  await saveExport();
  if (!$("#ccProj").value || !$("#ccTl").value) { alert("Chọn project và timeline CapCut trước."); return; }
  if (!confirm(`Ghi timeline "${({recap: "Recap", selects: "Dải cảnh đã chọn", delog: "Delog (nguyên clip)"})[which]}" vào CapCut: ${$("#ccProj").value} / ${$("#ccTl").value}?\nNội dung cũ của timeline này sẽ được thay (có bản sao lưu).`)) return;
  await api(`/api/p/${cur}/export/capcut`, {which, project: $("#ccProj").value, timeline: $("#ccTl").value}); poll();
};
$("#ccCreateOnly").onclick = async () => {
  const name = $("#ccNewName").value.trim();
  if (!name) { alert("Nhập tên project CapCut mới."); return; }
  const r = await api("/api/capcut/projects", {name});
  toast(`Đã tạo project CapCut mới: ${r.name}`);
  localStorage.ec_cc = r.name;
  await loadCapcut();
  $("#ccProj").value = r.name; fillTl();
  $(`#ccMode a[data-m=existing]`).click();
};
$("#ccCreateWrite").onclick = async () => {
  await saveExport();
  const name = $("#ccNewName").value.trim();
  if (!name) { alert("Nhập tên project CapCut mới."); return; }
  if (!confirm(`Tạo project CapCut mới "${name}" và ghi timeline "${({recap: "Recap", selects: "Dải cảnh đã chọn", delog: "Delog (nguyên clip)"})[which]}" vào luôn?`)) return;
  await api(`/api/p/${cur}/export/capcut`, {which, project: name, timeline: "Timeline 01", create_new: true});
  localStorage.ec_cc = name;
  poll();
  setTimeout(loadCapcut, 1500);
};

// ---------------- cai dat chung (giao dien, ngon ngu, Claude)
let S = null;
const saveSet = async b => { S = await api("/api/settings", b); applySettings(); renderSettings(); };
function applySettings() {
  const h = document.documentElement, m = S.claude.mode, b = document.body.classList;
  h.dataset.theme = S.theme;
  h.classList.toggle("f-small", S.font === "small"); h.classList.toggle("f-large", S.font === "large");
  b.toggle("cl-off", m === "off"); b.toggle("cl-api", m === "api"); b.toggle("cl-code", m === "code"); b.toggle("cl-agy", m === "antigravity");
  const isAuto = (m === "code" && !!S.claude.code_auto && !!S.claude_cli) || (m === "antigravity" && !!S.claude.agy_auto && !!S.agy_cli);
  b.toggle("cl-auto", isAuto);
  const ai = m === "antigravity" ? "Antigravity" : "Claude";
  $("#smode [data-m=claude]").textContent = m === "off" ? "✦ Tự động" : `✦ ${ai} tự cắt`;
  $("#cBoxTitle").textContent = `Bước 2 · ${ai} chọn cảnh`;
  $("#cHintCode").textContent = m === "antigravity"
    ? "Copy lệnh, dán vào Antigravity (App/IDE/CLI). Antigravity xem ảnh tổng hợp rồi ghi kết quả; xong bấm “Nạp kết quả Antigravity”."
    : "Copy lệnh, dán vào Claude Code. Claude xem ảnh tổng hợp rồi ghi kết quả; xong bấm “Nạp kết quả Claude”.";
  $("#cHintRun").textContent = `App gửi ảnh tổng hợp + chỉ số cho ${ai}, ${ai} chọn cảnh đẹp nhất và gắn nhãn; kết quả tự nạp.`;
  $("#loadClaude").textContent = `Nạp kết quả ${ai}`;
  $("#loadClaude2").textContent = `Nạp kết quả ${ai}`;
  $("#runSelect").textContent = `✦ Chạy ${ai} chọn cảnh`;
  $("#rBoxTitle").textContent = `${ai} viết kịch bản recap`;
  $("#runRecap").textContent = `✦ Chạy ${ai} viết kịch bản`;
  const showOpenAgy = m === "antigravity" && !!S.antigravity_app && !isAuto;
  $$(".agy-only").forEach(el => el.classList.toggle("hide", !showOpenAgy));
  if (window.setLang) setLang(S.lang);
}
function renderSettings() {
  const on = (id, v) => $$(`#${id} a`).forEach(a => a.classList.toggle("on", a.dataset.v === v));
  on("sTheme", S.theme); on("sFont", S.font); on("sLang", S.lang);
  const c = S.claude;
  $$("[name=cmode]").forEach(r => r.checked = r.value === c.mode);
  $("#setAgy").style.display = c.mode === "antigravity" ? "" : "none";
  $("#setCode").style.display = c.mode === "code" ? "" : "none";
  $("#setApi").style.display = c.mode === "api" ? "" : "none";
  $("#sTest").style.display = c.mode === "off" ? "none" : "";
  $("#agyInfo").innerHTML = S.agy_cli
    ? `<span class="ok-msg">✓ Máy có Antigravity CLI</span> <span class="muted">${S.agy_cli}</span>`
    : S.antigravity_app
      ? `<span class="ok-msg">✓ Máy có Antigravity App</span> <span class="muted">${S.antigravity_app}</span> — dùng cách copy lệnh dán vào chat Antigravity.`
      : `<span class="muted">Máy này chưa có lệnh agy — dùng cách copy lệnh dán vào Antigravity (App hoặc IDE).</span>`;
  $("#sAgyAuto").checked = !!c.agy_auto; $("#sAgyAuto").disabled = !S.agy_cli;
  $("#cliInfo").innerHTML = S.claude_cli ? `<span class="ok-msg">✓ Máy có Claude Code</span> <span class="muted">${S.claude_cli}</span>`
    : `<span class="muted">Máy này chưa có lệnh claude — dùng cách copy lệnh dán vào Claude Code (app desktop hoặc terminal).</span>`;
  $("#sCodeAuto").checked = !!c.code_auto; $("#sCodeAuto").disabled = !S.claude_cli;
  $("#sModel").innerHTML = S.models.map(m => `<option value="${m.id}" ${m.id === c.model ? "selected" : ""}>${m.label}</option>`).join("");
  $("#keyInfo").innerHTML = c.has_key ? `<span class="ok-msg">✓ Đã lưu key</span> ${c.key_hint}`
    : c.env_key ? "Đang dùng biến môi trường ANTHROPIC_API_KEY" : "Chưa có key";
}
["sTheme", "sFont", "sLang"].forEach(id => $$(`#${id} a`).forEach(a => a.onclick = () =>
  saveSet({[{sTheme: "theme", sFont: "font", sLang: "lang"}[id]]: a.dataset.v})));
$$("[name=cmode]").forEach(r => r.onchange = () => { $("#sTestMsg").textContent = ""; saveSet({claude: {mode: r.value}}); });
$("#sAgyAuto").onchange = e => saveSet({claude: {agy_auto: e.target.checked}});
$("#sCodeAuto").onchange = e => saveSet({claude: {code_auto: e.target.checked}});
$("#sModel").onchange = e => saveSet({claude: {model: e.target.value}});
$("#sKeySave").onclick = async () => { const k = $("#sKey").value.trim(); if (!k) return; $("#sKey").value = ""; await saveSet({claude: {api_key: k}}); $("#sTest").click(); };
$("#sKeyClear").onclick = () => confirm("Xóa API key đã lưu trên máy này?") && saveSet({claude: {clear_key: true}});
$("#sTest").onclick = async () => {
  $("#sTestMsg").className = "small muted"; $("#sTestMsg").textContent = "Đang kiểm tra…";
  const r = await api("/api/settings/test", {});
  $("#sTestMsg").className = "small " + (r.ok ? "ok-msg" : "err-msg"); $("#sTestMsg").textContent = r.msg;
};
$$(".gosettings").forEach(a => a.onclick = () => gotoPage("settings"));
const runClaude = async task => { await api(`/api/p/${cur}/claude/run`, {task}); await poll(); if (task === "recap") recapPreview(); };
$("#quitApp").onclick = async () => {
  if (!confirm("Tắt Quick Delog? Các việc đang chạy sẽ dừng.")) return;
  await api("/api/quit", {});
  document.body.innerHTML = `<div style="padding:60px;text-align:center"><h2>${T("Quick Delog đã tắt.")}</h2><p class="muted">${T("Mở lại bằng biểu tượng Quick Delog trên Desktop.")}</p></div>`;
};
// ---------------- cap nhat tu dong tu GitHub Releases
let UPD_INFO = null;
const fmtSize = b => !b ? "" : b >= 1e6 ? (b / 1e6).toFixed(1) + " MB" : Math.round(b / 1024) + " KB";
$("#btnCheckUpd").onclick = async () => {
  const box = $("#updBox"), msg = $("#updMsg"), notes = $("#updNotes");
  box.classList.remove("hide"); notes.classList.add("hide");
  $("#btnDoUpd").classList.add("hide"); $("#btnDlInst").classList.add("hide");
  $("#updLink").classList.add("hide"); $("#updBarWrap").classList.add("hide");
  msg.className = "small muted"; msg.textContent = "Đang kiểm tra bản mới trên GitHub…";
  try {
    const r = await api("/api/update/check");
    UPD_INFO = r;
    if (!r.ok) { msg.className = "small err-msg"; msg.textContent = r.msg || "Không kiểm tra được."; return; }
    if (r.url) { $("#updLink").href = r.url; $("#updLink").classList.remove("hide"); }
    if (r.no_release) { msg.className = "small muted"; msg.textContent = r.msg; return; }
    if (!r.has_update) {
      msg.className = "small ok-msg";
      msg.textContent = `✓ Bạn đang dùng bản mới nhất (v${r.current}).`;
      return;
    }
    msg.className = "small ok-msg";
    msg.textContent = `✦ Có bản mới: v${r.latest} (hiện tại v${r.current})`;
    if (r.notes) { notes.textContent = r.notes; notes.classList.remove("hide"); }
    if (r.can_hot_update && r.patch_asset) {
      $("#btnDoUpd").textContent = `⬇ Cập nhật nhanh (${fmtSize(r.patch_asset.size)})`;
      $("#btnDoUpd").classList.remove("hide");
      if (r.installer_asset) {
        $("#btnDlInst").textContent = `Tải bộ cài (${fmtSize(r.installer_asset.size)})`;
        $("#btnDlInst").classList.remove("hide");
      }
    } else if (r.installer_asset) {
      $("#btnDoUpd").textContent = `⬇ Tải & mở bộ cài (${fmtSize(r.installer_asset.size)})`;
      $("#btnDoUpd").classList.remove("hide");
    } else {
      msg.textContent += " — chưa có tệp cài đặt đính kèm, bấm Xem trên GitHub.";
    }
  } catch (e) {
    msg.className = "small err-msg"; msg.textContent = "Không kiểm tra được bản cập nhật.";
  }
};
async function runUpdate(mode) {
  const msg = $("#updMsg"), bw = $("#updBarWrap"), bar = $("#updBar");
  $("#btnDoUpd").disabled = true; $("#btnDlInst").disabled = true; $("#btnCheckUpd").disabled = true;
  bw.classList.remove("hide"); bar.style.width = "5%";
  msg.className = "small muted"; msg.textContent = "Đang tải bản cập nhật…";
  try {
    await api("/api/update/apply", {mode});
    while (true) {
      const s = await api("/api/update/status");
      bar.style.width = Math.round((s.progress || 0) * 100) + "%";
      msg.className = "small " + (s.error ? "err-msg" : s.done ? "ok-msg" : "muted");
      msg.textContent = s.error || s.msg;
      if (s.restart) {
        // cho server khoi dong lai xong roi tu F5
        for (let i = 0; i < 40; i++) {
          await new Promise(r => setTimeout(r, 800));
          try {
            const inf = await fetch("/api/info", {cache: "no-store"}).then(x => x.ok ? x.json() : null);
            if (inf && inf.version) { location.reload(); return; }
          } catch {}
        }
        msg.textContent = "Đã cập nhật xong — hãy bấm F5 để tải lại trang.";
        break;
      }
      if (!s.running) break;
      await new Promise(r => setTimeout(r, 400));
    }
  } finally {
    $("#btnDoUpd").disabled = false; $("#btnDlInst").disabled = false; $("#btnCheckUpd").disabled = false;
  }
}
$("#btnDoUpd").onclick = () => runUpdate("auto");
$("#btnDlInst").onclick = () => runUpdate("installer");
$("#runSelect").onclick = () => runClaude("select");
$("#runRecap").onclick = () => runClaude("recap");

async function loadStorage() {
  const r = await api("/api/storage").catch(() => null);
  if (!r) return;
  const gb = (r.proxy_mb / 1000).toFixed(2);
  const rgb = (r.render_mb / 1000).toFixed(2);
  $("#stProxyInfo").innerHTML = `Proxy đang chiếm: <b>${r.proxy_mb >= 1000 ? gb + " GB" : r.proxy_mb + " MB"}</b> (${r.proxy_count} file, giới hạn tự dọn ${r.cap_gb} GB)<br>` +
    `File xuất (renders): <b>${r.render_mb >= 1000 ? rgb + " GB" : r.render_mb + " MB"}</b><br><span class="muted">${r.projects_dir}</span>`;
  $("#btnOpenProjects").dataset.path = r.projects_dir;
}
$("#btnClearProxy").onclick = async () => {
  if (!confirm("Xóa toàn bộ file proxy tạm của mọi sự kiện?\n(Video gốc và dự án KHÔNG bị mất; khi cần app sẽ tự tạo lại proxy.)")) return;
  const r = await api("/api/storage/clear-proxies", {});
  toast(`✓ Đã dọn ${r.removed} file proxy (giải phóng ${r.freed_mb} MB)`);
  await loadStorage();
  if (cur) await load();
};
$("#btnOpenProjects").onclick = () => { const p = $("#btnOpenProjects").dataset.path; if (p) api("/api/open", {path: p}); };
$("#btnCancelJob").onclick = async () => {
  if (!cur) return;
  $("#btnCancelJob").disabled = true;
  await api(`/api/p/${encodeURIComponent(cur)}/cancel`, {});
  toast("Đang dừng tác vụ…");
};

// ---------------- tien do
let polling = false;
async function poll() {
  if (polling) return; polling = true;
  let sawTask = "", finalStatus = null;
  while (true) {
    const s = await api(`/api/p/${encodeURIComponent(cur)}/status`);
    finalStatus = s;
    if (s.running && s.task) sawTask = s.task;
    proxyLive = s.running ? (s.proxy_clips || {}) : {};
    exportLive = (s.running && s.task === "export_delog") ? (s.export_clips || {}) : (s.last_task === "export_delog" ? (s.export_clips || {}) : {});
    exportModeLive = s.export_mode || "";
    updateHwBadge(!!(s.running && s.using_hw));
    updateProxyOverlays();
    updateExportOverlays(s);
    $("#jobTask").textContent = s.running ? `⏳ ${s.task}` : s.error ? "⚠ lỗi" : "";
    $("#jobBar").style.width = Math.round((s.running ? s.progress : 0) * 100) + "%";
    $("#btnCancelJob").classList.toggle("hide", !s.running);
    $("#btnCancelJob").disabled = false;
    $("#jobMsg").textContent = s.error || s.msg;
    $("#log").textContent = s.log.join("\n");
    if (!s.running) break;
    await new Promise(r => setTimeout(r, 600));
  }
  polling = false; proxyLive = {}; updateHwBadge(false); await load();
  if (finalStatus && finalStatus.last_task === "export_delog" && !finalStatus.error && !finalStatus.cancelled) {
    exportLive = finalStatus.export_clips || {};
    updateExportOverlays(finalStatus);
  } else {
    exportLive = {};
    $("#mergeRenderBar")?.classList.add("hide");
  }
  if (finalStatus && !finalStatus.error && !finalStatus.cancelled) {
    if (sawTask === "proxy" || sawTask === "prep" || sawTask === "all") {
      const nDone = Object.values(finalStatus.proxy_clips || {}).filter(x => x.state === "done").length;
      const msg = nDone ? `Đã tạo xong proxy cho ${nDone} video — bấm vào clip bên dưới để xem và cắt cảnh ngay!`
        : "Tất cả video đã có đủ proxy — sẵn sàng xem và cắt cảnh!";
      showProxyDoneBanner(msg);
      toast("✓ " + msg);
    }
    if ((sawTask === "export_delog" || sawTask === "export_mp4") && finalStatus.last_outputs?.length) {
      const outs = finalStatus.last_outputs;
      const eb = $("#exportDoneBanner");
      if (eb) {
        eb.innerHTML = `<span>✓ Xuất xong <b>${outs.length}</b> video!</span>
          <button class="primary" id="btnOpenLastOut">📁 Mở thư mục chứa file</button>
          <button class="ghost" onclick="this.parentElement.classList.add('hide')">✕</button>`;
        eb.classList.remove("hide");
        $("#btnOpenLastOut").onclick = () => api("/api/open", {path: outs[0]});
      }
      toast(`✓ Xuất xong ${outs.length} video!`);
    }
  }
}
$("#logBtn").onclick = () => $("#log").classList.toggle("hide");
function toast(m) { $("#jobMsg").textContent = m; }

(async () => {
  S = await api("/api/settings"); applySettings(); renderSettings();
  const i = await api("/api/info");
  HW = {hw: i.hw || (i.nvenc ? "nvenc" : "cpu"), gpu_name: i.gpu_name || ""};
  updateHwBadge(false);
  $("#aboutVer").textContent = `${i.app} · v${i.version} (${i.version_label || "Beta"}) · ${i.author}`;
  await loadProjects(); if (cur) poll();
})();
