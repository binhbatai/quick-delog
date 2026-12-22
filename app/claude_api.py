# -*- coding: utf-8 -*-
"""Ket noi Claude cho Quick Delog (tuy chon - app van chay day du khi tat).
- mode "api":  goi Claude API truc tiep bang SDK anthropic (API key trong Cai dat, hoac ANTHROPIC_API_KEY / `ant auth login`).
- mode "code": Claude Code - copy lenh dan vao Claude Code, hoac tu chay `claude -p` neu may co CLI.
Ca hai deu doc goi viec claude/BRIEF.md + candidates.json + contact sheet va ghi selection.json / recap_plan.json."""
import base64, json, os, subprocess
from . import appsettings, claude_bridge, config, project

SEL_FORMAT = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "complete": {"type": "boolean"},
        "items": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id": {"type": "string"}, "keep": {"type": "boolean"}, "label": {"type": "string"},
                "rating": {"type": "integer"},
                "in": {"anyOf": [{"type": "number"}, {"type": "null"}]},
                "out": {"anyOf": [{"type": "number"}, {"type": "null"}]},
                "note": {"type": "string"}},
            "required": ["id", "keep", "label", "rating", "in", "out", "note"],
            "additionalProperties": False}},
    },
    "required": ["summary", "complete", "items"],
    "additionalProperties": False,
}

RECAP_FORMAT = {
    "type": "object",
    "properties": {
        "title": {"type": "string"}, "subtitle": {"type": "string"},
        "items": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "cand": {"type": "string"}, "in": {"type": "number"}, "out": {"type": "number"},
                "audio": {"type": "string", "enum": ["music", "source"]},
                "text": {"type": "string"}, "sub": {"type": "string"}},
            "required": ["cand", "in", "out", "audio", "text", "sub"],
            "additionalProperties": False}},
    },
    "required": ["title", "subtitle", "items"],
    "additionalProperties": False,
}

TASK = {"select": ("Viec 1", "selection.json"), "recap": ("Viec 2", "recap_plan.json")}


def prompt_text(st, task):
    """Lenh tu du cho Claude Code (khong can cai skill /eventcut tren may nhan vien)."""
    viec, out = TASK[task]
    d = project.pdir(st["name"])
    return (f'Doc "{os.path.join(d, "claude", "BRIEF.md")}" (va cac anh contact sheet + candidates.json no nhac toi), '
            f'lam {viec} roi ghi ket qua JSON vao "{os.path.join(d, "claude", out)}".')


# ------------------------------------------------------------------ Claude API
def _client():
    import anthropic
    key = appsettings.load()["claude"].get("api_key")
    # khong co key trong Cai dat -> SDK tu doc ANTHROPIC_API_KEY hoac profile `ant auth login`
    return anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()


def _friendly(e):
    import anthropic
    if isinstance(e, anthropic.AuthenticationError):
        return "API key không hợp lệ — kiểm tra lại trong Cài đặt."
    if isinstance(e, anthropic.PermissionDeniedError):
        return "API key không có quyền dùng model này."
    if isinstance(e, anthropic.NotFoundError):
        return "Không tìm thấy model — chọn model khác trong Cài đặt."
    if isinstance(e, anthropic.RateLimitError):
        return "Claude đang giới hạn tốc độ / hết hạn mức — thử lại sau."
    if isinstance(e, anthropic.APIConnectionError):
        return "Không kết nối được Claude — kiểm tra mạng Internet."
    if isinstance(e, anthropic.APIStatusError):
        return f"Lỗi Claude API ({e.status_code}): {e.message}"
    if isinstance(e, TypeError) and "api_key" in str(e).lower():
        return "Chưa có API key — nhập key trong Cài đặt."
    return str(e)


def test():
    """Kiem tra key + model (goi Models API, khong ton token)."""
    s = appsettings.load()["claude"]
    try:
        m = _client().models.retrieve(s.get("model") or "claude-opus-5-5")
        return {"ok": True, "msg": f"Kết nối được: {m.display_name}"}
    except Exception as e:
        return {"ok": False, "msg": _friendly(e)}


def _img(p):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.standard_b64encode(open(p, "rb").read()).decode()}}


def run_api(st, task, log=print):
    """Gui goi viec len Claude API, ghi selection.json / recap_plan.json. Tra ve duong dan file."""
    claude_bridge.write_package(st)
    cdir = project.pdir(st["name"], "claude")
    sdir = project.pdir(st["name"], "sheets")
    brief = open(os.path.join(cdir, "BRIEF.md"), encoding="utf-8").read()
    cands = open(os.path.join(cdir, "candidates.json"), encoding="utf-8").read()
    if cands.strip() in ("[]", ""):
        raise RuntimeError("Chưa có khoảnh khắc nào — bấm Phân tích trước.")
    sheets = sorted(f for f in os.listdir(sdir) if f.startswith("sheet_")) if os.path.isdir(sdir) else []
    viec, out = TASK[task]
    content = []
    for i, f in enumerate(sheets, 1):
        content += [{"type": "text", "text": f"Contact sheet {i}/{len(sheets)}: sheets/{f}"}, _img(os.path.join(sdir, f))]
    content.append({"type": "text", "text":
                    f"{brief}\n\n## candidates.json\n```json\n{cands}\n```\n\n"
                    f"Hay lam {viec}. Tra ve DUY NHAT JSON dung schema (truong khong dung: in/out = null, text/sub = \"\")."})
    s = appsettings.load()["claude"]
    model = s.get("model") or "claude-opus-5-5"
    kw = {}
    if not model.startswith("claude-haiku"):
        # tu dong chay lai tren model du phong neu bi tu choi vi chinh sach
        kw = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    log(f"Gui {len(sheets)} contact sheet len {model}…")
    try:
        r = _client().beta.messages.create(
            model=model, max_tokens=16000,
            output_config={"effort": "medium",
                           "format": {"type": "json_schema", "schema": SEL_FORMAT if task == "select" else RECAP_FORMAT}},
            messages=[{"role": "user", "content": content}], **kw)
    except Exception as e:
        raise RuntimeError(_friendly(e))
    if r.stop_reason == "refusal":
        raise RuntimeError("Claude từ chối yêu cầu này.")
    if r.stop_reason == "max_tokens":
        raise RuntimeError("Kết quả quá dài, bị cắt — thử lại với ít clip hơn.")
    data = json.loads(next(b.text for b in r.content if b.type == "text"))
    # bo cac truong rong cho dung dinh dang file cu
    for it in data.get("items", []):
        for k in ("in", "out", "text", "sub", "note"):
            if it.get(k) in (None, ""):
                it.pop(k, None)
    p = os.path.join(cdir, out)
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    u = r.usage
    log(f"Claude xong ({u.input_tokens} token vào, {u.output_tokens} token ra) -> {p}")
    return p


# ------------------------------------------------------------------ Claude Code CLI
def run_code(st, task, log=print):
    cli = appsettings.claude_cli()
    if not cli:
        raise RuntimeError("Máy này chưa cài Claude Code (lệnh `claude`). Dùng cách copy lệnh, hoặc chọn Claude API trong Cài đặt.")
    claude_bridge.write_package(st)
    d = project.pdir(st["name"])
    p = os.path.join(d, "claude", TASK[task][1])
    if os.path.exists(p):
        os.replace(p, p + ".old")  # tranh nap nham ket qua cu
    log("Đang chạy Claude Code…")
    r = subprocess.run([cli, "-p", prompt_text(st, task), "--allowedTools", "Read", "Write", "Glob"],
                       cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=1800, **config.NO_WIN)
    if r.returncode != 0 or not os.path.exists(p):
        raise RuntimeError("Claude Code không ghi được kết quả: " + (r.stderr or r.stdout)[-300:])
    return p


# ------------------------------------------------------------------ Antigravity CLI
def run_antigravity(st, task, log=print):
    cli = appsettings.agy_cli()
    if not cli:
        raise RuntimeError("Máy này chưa cài Antigravity CLI (lệnh `agy`). Dùng cách copy lệnh dán vào Antigravity App/IDE.")
    claude_bridge.write_package(st)
    d = project.pdir(st["name"])
    p = os.path.join(d, "claude", TASK[task][1])
    if os.path.exists(p):
        os.replace(p, p + ".old")  # tranh nap nham ket qua cu
    log("Đang chạy Antigravity CLI…")
    r = subprocess.run([cli, "-p", prompt_text(st, task), "--dangerously-skip-permissions"],
                       cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=1800, **config.NO_WIN)
    if r.returncode != 0 or not os.path.exists(p):
        raise RuntimeError("Antigravity không ghi được kết quả: " + (r.stderr or r.stdout)[-300:])
    return p
