# -*- coding: utf-8 -*-
"""
Dùng Claude (Anthropic API) để:
  1. extract(): đọc file đề PDF / ảnh / văn bản -> danh sách bài (đề markdown, ví dụ, subtask, giới hạn).
  2. solve():   với từng bài -> lời giải chuẩn chia [BƯỚC n], lời giải trâu, bộ sinh test gen.py,
                dấu hiệu nhận biết, thuật toán + lý do, gợi ý theo cấp, lỗi hay gặp, gợi ý tối ưu cho Trợ lý code.
  3. repair():  sửa lời giải khi bộ kiểm tra tự động phát hiện sai (lệch ví dụ, lỗi biên dịch, lệch lời giải trâu).
Cần:  pip install anthropic   và một API key (đặt trong trang "Tạo đề" hoặc biến môi trường ANTHROPIC_API_KEY).
"""
import base64
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(ROOT, "config.local.json")
DEFAULT_MODEL = "claude-opus-5-5"
MODELS = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-1", "claude-haiku-4-5"]

TOPICS = ["complexity", "prefix", "binsearch", "twoptr", "number", "greedy", "dp1", "dp2", "bitmask",
          "string", "graph", "stackqueue", "dsu", "dijkstra", "fenwick"]
APPROACHES = ["nested", "nested3", "recursion", "perm", "subset", "linear"]


class AIError(Exception):
    pass


# ------------------------------------------------------------------ cấu hình

def load_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(api_key=None, model=None):
    cfg = load_config()
    if api_key is not None:
        api_key = api_key.strip()
        if api_key:
            cfg["api_key"] = api_key
        else:
            cfg.pop("api_key", None)
    if model:
        cfg["model"] = model
    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return status()


def status():
    try:
        import anthropic  # noqa: F401
        sdk = True
    except Exception:
        sdk = False
    cfg = load_config()
    key = bool(cfg.get("api_key") or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
    return {"sdk": sdk, "key": key, "key_source": "file" if cfg.get("api_key") else ("env" if key else None),
            "model": cfg.get("model", DEFAULT_MODEL), "models": MODELS, "ready": sdk and key}


def _client():
    try:
        import anthropic
    except ImportError:
        raise AIError("Chưa cài thư viện anthropic. Mở cmd và gõ:  pip install anthropic   rồi chạy lại CHAY_WEB.bat.")
    cfg = load_config()
    if cfg.get("api_key"):
        return anthropic, anthropic.Anthropic(api_key=cfg["api_key"], max_retries=3)
    return anthropic, anthropic.Anthropic(max_retries=3)


def _call(system, content, schema, effort="high", max_tokens=64000, log=print):
    """Gọi Claude (streaming), ép đầu ra đúng JSON schema, trả về dict."""
    anthropic, client = _client()
    model = load_config().get("model", DEFAULT_MODEL)
    params = dict(
        model=model, max_tokens=max_tokens, system=system,
        messages=[{"role": "user", "content": content}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    if model != "claude-haiku-4-5":
        params["thinking"] = {"type": "adaptive"}
    try:
        try:
            # Tự chuyển sang model dự phòng nếu model chính từ chối yêu cầu (server-side fallback).
            with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **params) as stream:
                msg = stream.get_final_message()
        except TypeError:          # bản SDK cũ chưa có tham số fallbacks
            with client.messages.stream(**params) as stream:
                msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        raise AIError("API key không hợp lệ. Hãy kiểm tra lại key trong trang Tạo đề.")
    except anthropic.PermissionDeniedError:
        raise AIError("API key không có quyền dùng model này.")
    except anthropic.NotFoundError:
        raise AIError(f"Không tìm thấy model {model}.")
    except anthropic.RateLimitError:
        raise AIError("Đang bị giới hạn tốc độ gọi API (rate limit). Hãy đợi một lúc rồi thử lại.")
    except anthropic.BadRequestError as e:
        raise AIError(f"Yêu cầu không hợp lệ: {e.message}")
    except anthropic.APIStatusError as e:
        raise AIError(f"Lỗi từ máy chủ AI ({e.status_code}). Thử lại sau.")
    except anthropic.APIConnectionError:
        raise AIError("Không kết nối được tới máy chủ AI. Kiểm tra mạng Internet.")
    if msg.stop_reason == "refusal":
        raise AIError("AI từ chối xử lý nội dung này.")
    if msg.stop_reason == "max_tokens":
        raise AIError("Câu trả lời của AI quá dài, bị cắt giữa chừng. Hãy thử tách đề thành ít bài hơn.")
    text = next((b.text for b in msg.content if b.type == "text"), "")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise AIError("AI trả về dữ liệu không đúng định dạng.")
    u = getattr(msg, "usage", None)
    if u is not None:
        log(f"  (AI {msg.model}: {u.input_tokens} token vào, {u.output_tokens} token ra)")
    return data


# ------------------------------------------------------------------ 1. đọc đề

S_STR = {"type": "string"}
S_INT = {"type": "integer"}

EXTRACT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["contest_title", "duration_minutes", "problems"],
    "properties": {
        "contest_title": S_STR,
        "duration_minutes": S_INT,
        "problems": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["title", "code", "statement_md", "samples", "time_limit", "memory_limit", "subtasks"],
            "properties": {
                "title": S_STR, "code": S_STR, "statement_md": S_STR,
                "samples": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                                       "required": ["input", "output", "explain"],
                                                       "properties": {"input": S_STR, "output": S_STR, "explain": S_STR}}},
                "time_limit": {"type": "number"}, "memory_limit": S_INT,
                "subtasks": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                                        "required": ["points", "desc"],
                                                        "properties": {"points": S_INT, "desc": S_STR}}},
            }}},
    },
}

EXTRACT_SYSTEM = """Bạn là trợ lý số hóa đề thi Tin học (học sinh giỏi THPT Việt Nam). Bạn nhận file đề (PDF, ảnh chụp hoặc văn bản) và chép lại CHÍNH XÁC từng bài sang dữ liệu có cấu trúc. Không bịa thêm nội dung, không giải bài.

Quy tắc:
- Mỗi bài trong đề là một phần tử của "problems", giữ đúng thứ tự.
- "title": tên bài (ví dụ "Tổng đoạn"), không kèm số điểm. "code": tên file/mã bài viết HOA không dấu (ví dụ TONGDOAN); nếu đề không có thì tự đặt từ tên bài.
- "statement_md": đề bài bằng tiếng Việt dạng Markdown, gồm phần mô tả, rồi các mục "## Dữ liệu vào", "## Kết quả", và nếu có thì "## Giới hạn" / "## Subtask" (bảng Markdown | Subtask | Điểm | Giới hạn thêm |). KHÔNG đưa phần ví dụ vào statement_md (ví dụ đi vào "samples"). Viết biến bằng **in đậm**, dùng ký hiệu ≤ ≥ ·, lũy thừa dạng 10⁵ hoặc 10^5, chỉ số dưới dạng aᵢ hoặc a_i. Đề bằng tiếng Anh thì dịch sang tiếng Việt.
- "samples": mọi bộ ví dụ, giữ nguyên từng dòng và khoảng trắng của input/output (dòng phân cách bằng \\n). "explain": phần giải thích ví dụ nếu có, không có thì để "".
- "time_limit" (giây) và "memory_limit" (MB): lấy từ đề; không có thì 1 và 256.
- "subtasks": các nhóm test/ràng buộc kèm % điểm, quy đổi sao cho tổng điểm = 100; nếu đề không chia thì một subtask {"points": 100, "desc": "Không có giới hạn gì thêm"}. Subtask cuối cùng luôn là giới hạn đầy đủ của đề.
- "contest_title": tên kỳ thi/đề (ví dụ "Đề HSG Tin 10 tỉnh X năm 2024"); "duration_minutes": thời gian làm bài, không ghi thì 180.
- Ảnh bị mờ hoặc mất chữ: suy luận hợp lý từ ngữ cảnh nhưng giữ nguyên số liệu đọc được."""


def _media_type(name, ctype):
    n = (name or "").lower()
    if ctype in ("application/pdf",) or n.endswith(".pdf"):
        return "application/pdf"
    for ext, mt in ((".png", "image/png"), (".jpg", "image/jpeg"), (".jpeg", "image/jpeg"), (".webp", "image/webp"), (".gif", "image/gif")):
        if n.endswith(ext):
            return mt
    if ctype in ("image/png", "image/jpeg", "image/webp", "image/gif"):
        return ctype
    return None


def extract(files, text="", log=print):
    """files: [{name, type, bytes}] -> dict theo EXTRACT_SCHEMA."""
    content = []
    for f in files:
        mt = _media_type(f["name"], f.get("type"))
        data = base64.standard_b64encode(f["bytes"]).decode("ascii")
        if mt == "application/pdf":
            content.append({"type": "document", "source": {"type": "base64", "media_type": mt, "data": data}})
        elif mt:
            content.append({"type": "image", "source": {"type": "base64", "media_type": mt, "data": data}})
        else:
            raise AIError(f"Không hỗ trợ loại file {f['name']} (chỉ PDF, PNG, JPG, WEBP, GIF).")
    msg = "Hãy chép lại các bài trong đề thi đính kèm theo đúng định dạng yêu cầu."
    if text.strip():
        msg += "\n\nNội dung đề (dạng văn bản):\n" + text.strip()
    if len(files) > 1:
        msg += f"\n\nCó {len(files)} file/ảnh, là các trang liên tiếp của cùng một đề (theo thứ tự)."
    content.append({"type": "text", "text": msg})
    log("Đang gửi đề cho AI đọc…")
    data = _call(EXTRACT_SYSTEM, content, EXTRACT_SCHEMA, effort="medium", log=log)
    if not data.get("problems"):
        raise AIError("AI không tìm thấy bài nào trong file. File có đúng là đề thi không?")
    return data


# ------------------------------------------------------------------ 2. giải bài

SOLVE_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["topic", "difficulty", "signs", "algorithm", "alternatives", "hints", "pitfalls", "code_hint",
                 "flags", "opt", "sol_cpp", "brute_cpp", "gen_py"],
    "properties": {
        "topic": {"type": "string", "enum": TOPICS},
        "difficulty": S_INT,
        "signs": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["sign", "quote", "algo"],
                                             "properties": {"sign": S_STR, "quote": S_STR, "algo": S_STR}}},
        "algorithm": {"type": "object", "additionalProperties": False, "required": ["name", "reason", "complexity"],
                      "properties": {"name": S_STR, "reason": S_STR, "complexity": S_STR}},
        "alternatives": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["name", "why"],
                                                    "properties": {"name": S_STR, "why": S_STR}}},
        "hints": {"type": "array", "items": S_STR},
        "pitfalls": {"type": "array", "items": S_STR},
        "code_hint": {"type": "object", "additionalProperties": False, "required": ["title", "code", "why"],
                      "properties": {"title": S_STR, "code": S_STR, "why": S_STR}},
        "flags": {"type": "object", "additionalProperties": False, "required": ["ll", "neg", "mod", "big_input", "big_value"],
                  "properties": {k: {"type": "boolean"} for k in ("ll", "neg", "mod", "big_input", "big_value")}},
        "opt": {"type": "object", "additionalProperties": False, "required": ["slow", "name", "idea", "code", "why"],
                "properties": {"slow": {"type": "array", "items": {"type": "string", "enum": APPROACHES}},
                               "name": S_STR, "idea": S_STR, "code": S_STR, "why": S_STR}},
        "sol_cpp": S_STR, "brute_cpp": S_STR, "gen_py": S_STR,
    },
}

GENLIB_DOC = """Thư viện genlib (đã có sẵn, chỉ dùng các hàm này):
  line(*xs) -> "x1 x2 ..."            arr_line(a) -> các số cách nhau dấu cách
  rand_arr(rng, n, lo, hi) -> list     build(*lines) -> nối các dòng bằng \\n, thêm \\n cuối
  ints(s) -> list số nguyên trong s    check(cond, msg) / check_range(xs, lo, hi, name): báo test sai giới hạn
  rand_str(rng, n, alphabet="a..z")    rand_grid(rng, n, m, wall_prob, wall="#", free=".") -> list list ký tự
  grid_lines(g) -> list xâu            snake_grid(n, m) -> mê cung hình rắn (đường đi dài nhất)"""

GEN_EXAMPLE = '''# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from genlib import *

SEED = 2024
NMAX = 2 * 10**5


def tests(rng):
    yield 1, build(line(3), arr_line([1, 2, 3])), "ví dụ đề bài"
    for _ in range(15):
        n = rng.randint(1, 10)
        yield 1, build(line(n), arr_line(rand_arr(rng, n, -10, 10))), "ngẫu nhiên nhỏ"
    yield 2, build(line(NMAX), arr_line([10**9] * NMAX)), "n lớn nhất, giá trị lớn nhất"
    ...


def validate(inp, sub):
    v = ints(inp)
    lim = 1000 if sub == 1 else NMAX
    check(1 <= v[0] <= lim, f"n={v[0]}")
'''

SOLVE_SYSTEM = """Bạn là huấn luyện viên đội tuyển Tin học học sinh giỏi THPT Việt Nam, chuyên viết lời giải C++ CHÍNH XÁC và tài liệu dạy học. Với một bài, hãy trả về:

1. "sol_cpp": lời giải chuẩn C++17 đạt 100 điểm, đọc từ bàn phím (cin) và in ra màn hình (cout), chạy trong giới hạn thời gian với dữ liệu lớn nhất, dùng long long khi cần, bật ios::sync_with_stdio(false); cin.tie(nullptr). Lời giải PHẢI được chia thành 3–6 bước bằng các dòng mốc đúng định dạng:
       // [BƯỚC 1] Tiêu đề ngắn của bước
       // > Giải thích bước này làm gì và VÌ SAO (có thể nhiều dòng "// >")
   ngay trước đoạn code của bước. Bước 1 luôn là khung chương trình (#include, main, đọc dữ liệu). Chú thích tiếng Việt, dễ hiểu với học sinh lớp 10. Không dùng #define phức tạp, không dùng template lập trình thi đấu khó đọc. Biến toàn cục cho mảng lớn. Không đọc/ghi file (không freopen).
2. "brute_cpp": lời giải trâu đơn giản, CHẮC CHẮN ĐÚNG với dữ liệu nhỏ (thử mọi khả năng), dùng để đối chiếu; không cần nhanh.
3. "gen_py": bộ sinh test Python theo đúng mẫu dưới đây. Hàm tests(rng) yield (chỉ số subtask từ 1, input dạng chuỗi, ghi chú tiếng Việt). Sinh 40–80 test: ví dụ đề bài trước, test biên (n nhỏ nhất, giá trị lớn nhất/nhỏ nhất, số âm nếu đề cho phép, toàn bằng nhau...), test ngẫu nhiên nhỏ cho subtask nhỏ, test lớn (chỉ 2–4 test đạt kích thước tối đa) cho subtask lớn, và test "anti" bắt lời giải sai hay gặp (tràn int, O(n²), tham lam sai). Mỗi subtask phải có ít nhất 5 test. Mọi test phải ĐÚNG ràng buộc của subtask được gán. Tổng dung lượng input < 30 MB. Có hàm validate(inp, sub) kiểm tra giới hạn. CHỈ được import os, sys, random, math, string, itertools, collections và genlib; không đọc/ghi file, không gọi lệnh hệ thống.
4. Phần dạy học (tiếng Việt, ngắn gọn, cụ thể cho bài này):
   - "signs": 2–4 DẤU HIỆU NHẬN BIẾT trong đề dẫn tới thuật toán ("sign"), kèm câu trích nguyên văn từ đề ("quote") và thuật toán nó gợi ý ("algo"). Luôn có một dấu hiệu về giới hạn n → độ phức tạp cần đạt.
   - "algorithm": tên thuật toán chính, "reason" = LÝ DO chọn (vì sao đúng, vì sao đủ nhanh, so với cách trâu), "complexity".
   - "alternatives": 1–3 hướng khác (gồm cách trâu) và vì sao không dùng / dùng được cho subtask nào.
   - "hints": đúng 3 gợi ý từ gợi mở đến gần lời giải.
   - "pitfalls": 3–5 lỗi hay gặp ở bài này.
   - "code_hint": đoạn code ngắn (≤ 15 dòng) thể hiện ý chính, kèm "why".
   - "flags": ll (cần long long), neg (có số âm nên khởi tạo max = 0 là sai), mod (in kết quả modulo), big_input (input ≥ 10⁵ số, cần đọc nhanh), big_value (giá trị tới 10¹²+).
   - "opt": gợi ý tối ưu cho trợ lý code: "slow" = các hướng làm bị coi là chậm với bài này (nested = 2 vòng for lồng, nested3 = 3 vòng, recursion = đệ quy thử hết, perm = thử hoán vị, subset = thử tập con, linear = duyệt tuyến tính mỗi truy vấn); name/idea/code/why của cách tối ưu.
   - "topic": chủ đề gần nhất; "difficulty": 1 (dễ) đến 4 (khó).

""" + GENLIB_DOC + "\n\nMẫu gen_py:\n```python\n" + GEN_EXAMPLE + "```"


def _problem_text(p):
    s = f"# {p['title']}\n\n{p['statement_md']}\n\n"
    for k, sm in enumerate(p.get("samples", []), 1):
        s += f"## Ví dụ {k}\nInput:\n```\n{sm['input']}\n```\nOutput:\n```\n{sm['output']}\n```\n"
        if sm.get("explain"):
            s += f"Giải thích: {sm['explain']}\n"
    s += f"\nGiới hạn thời gian: {p.get('time_limit', 1)} giây. Bộ nhớ: {p.get('memory_limit', 256)} MB.\n"
    s += "Subtask (chỉ số từ 1):\n" + "\n".join(f"  {i}. {st['points']} điểm: {st['desc']}" for i, st in enumerate(p["subtasks"], 1))
    return s


def solve(p, log=print):
    log(f"[{p['title']}] AI đang giải bài và soạn hướng dẫn…")
    return _call(SOLVE_SYSTEM, [{"type": "text", "text": "Đề bài:\n\n" + _problem_text(p)}], SOLVE_SCHEMA, effort="high", log=log)


def repair(p, prev, feedback, log=print):
    log(f"[{p['title']}] Bộ kiểm tra phát hiện lỗi, nhờ AI sửa…")
    keep = {k: prev.get(k, "") for k in ("sol_cpp", "brute_cpp", "gen_py")}
    text = ("Đề bài:\n\n" + _problem_text(p) +
            "\n\nĐây là bản trả lời trước của bạn (chỉ phần code):\n" + json.dumps(keep, ensure_ascii=False) +
            "\n\nBộ chấm tự động đã chạy và phát hiện vấn đề sau:\n" + feedback +
            "\n\nHãy suy nghĩ kỹ xem lời giải chuẩn, lời giải trâu hay bộ sinh test sai, rồi trả về TOÀN BỘ câu trả lời đã sửa đúng định dạng.")
    return _call(SOLVE_SYSTEM, [{"type": "text", "text": text}], SOLVE_SCHEMA, effort="high", log=log)
