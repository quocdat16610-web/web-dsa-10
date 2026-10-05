# -*- coding: utf-8 -*-
"""
Tạo contest tự động từ file đề (PDF / ảnh / văn bản).

Hai giai đoạn, mỗi giai đoạn chạy nền (job) để web hiện tiến độ:
  1. extract_job: đọc file -> BẢN NHÁP (tên đề, các bài: đề markdown, ví dụ, subtask, giới hạn).
     Có AI thì Claude đọc trực tiếp PDF/ảnh; không có AI thì lấy chữ (extract.py) rồi tách bài bằng heuristic.
     Bản nháp hiện lên web để bạn sửa lại trước khi tạo.
  2. build_job: tạo các bài trong problems/<mã>/ và đăng ký contest:
     - Có AI: lời giải chuẩn chia [BƯỚC n], lời giải trâu, bộ sinh test; TỰ KIỂM TRA (biên dịch, khớp ví dụ,
       đối chiếu lời giải trâu) và nhờ AI sửa tối đa 2 lần; sinh test + đáp án -> chấm như bài có sẵn.
     - Không có AI: phân tích dấu hiệu nhận biết (knowledge.py), khung code theo dạng bài, chấm trên test ví dụ.
"""
import ast
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid

import ai_gen
import extract
import judge_core as jc
import knowledge

ROOT = jc.ROOT
CONTESTS = os.path.join(ROOT, "content", "contests_imported.json")
_jobs = {}
_jobs_lock = threading.Lock()
_reg_lock = threading.Lock()


# ================================================================== job chạy nền

def start_job(kind, fn, *args):
    jid = uuid.uuid4().hex[:10]
    job = {"id": jid, "kind": kind, "status": "running", "log": [], "result": None, "error": None, "started": time.time()}
    with _jobs_lock:
        _jobs[jid] = job
        for k in [k for k, j in _jobs.items() if time.time() - j["started"] > 6 * 3600]:
            del _jobs[k]

    def log(msg):
        job["log"].append(msg)
        print("  [tạo đề] " + msg)

    def run():
        try:
            job["result"] = fn(*args, log=log)
            job["status"] = "done"
        except (ai_gen.AIError, extract.ExtractError, ValueError) as e:
            job["error"] = str(e)
            job["status"] = "error"
            log("LỖI: " + str(e))
        except Exception as e:      # pragma: no cover
            traceback.print_exc()
            job["error"] = f"Lỗi không mong muốn: {e}"
            job["status"] = "error"
            log("LỖI: " + str(e))

    threading.Thread(target=run, daemon=True).start()
    return jid


def get_job(jid):
    j = _jobs.get(jid)
    if not j:
        raise ValueError("Không tìm thấy tiến trình (server có thể đã khởi động lại).")
    return {k: j[k] for k in ("id", "kind", "status", "log", "result", "error")}


# ================================================================== giai đoạn 1: đọc đề -> bản nháp

def extract_draft(files, text, mode, log=print):
    st = ai_gen.status()
    use_ai = mode == "ai" or (mode == "auto" and st["ready"])
    if mode == "ai" and not st["ready"]:
        raise ValueError("Chưa sẵn sàng dùng AI: " + ("cần cài thư viện (pip install anthropic)" if not st["sdk"] else "chưa có API key"))
    if not files and not text.strip():
        raise ValueError("Hãy chọn file đề hoặc dán nội dung đề.")
    if use_ai:
        data = ai_gen.extract(files, text, log=log)
        probs = []
        for p in data["problems"]:
            probs.append({"title": p["title"].strip(), "code": _code(p.get("code") or p["title"]),
                          "statement": p["statement_md"].strip(), "samples": [{"input": s["input"], "output": s["output"], "explain": s.get("explain", "")} for s in p["samples"]],
                          "time_limit": float(p.get("time_limit") or 1), "memory_limit": int(p.get("memory_limit") or 256),
                          "subtasks": _fix_subtasks(p.get("subtasks"))})
        log(f"AI đã đọc xong: {len(probs)} bài.")
        return {"title": data.get("contest_title") or "Đề tải lên", "duration": int(data.get("duration_minutes") or 180),
                "problems": probs, "source": "ai", "raw": ""}
    # ---- không dùng AI
    parts = []
    for f in files:
        name = f["name"].lower()
        if name.endswith(".pdf"):
            t, tool = extract.pdf_text(f["bytes"])
            log(f"Đã lấy chữ từ {f['name']} bằng {tool}.")
        elif name.endswith((".txt", ".md")):
            t = f["bytes"].decode("utf-8", "replace")
        else:
            ext = os.path.splitext(name)[1] or ".png"
            t, tool = extract.image_text(f["bytes"], ext)
            log(f"Đã đọc chữ từ ảnh {f['name']} bằng {tool}.")
        parts.append(t)
    if text.strip():
        parts.append(text)
    raw = "\n\n".join(parts)
    draft = split_problems(raw)
    log(f"Đã tách được {len(draft['problems'])} bài (không dùng AI). Hãy kiểm tra lại đề và ví dụ trước khi tạo.")
    draft["source"] = "offline"
    draft["raw"] = raw
    return draft


def _code(s):
    s = knowledge.norm(s).upper()
    s = re.sub(r"\.(CPP|PAS|PY|INP|OUT|\*)\b", "", s)
    s = re.sub(r"[^A-Z0-9]+", "", s)
    return (s or "BAI")[:16]


def _fix_subtasks(subs):
    subs = [s for s in (subs or []) if int(s.get("points", 0)) > 0]
    if not subs:
        return [{"points": 100, "desc": "Không có giới hạn gì thêm"}]
    tot = sum(int(s["points"]) for s in subs)
    out = [{"points": int(s["points"]), "desc": (s.get("desc") or "").strip() or "—"} for s in subs]
    if tot != 100:     # quy đổi về thang 100
        acc = 0
        for s in out[:-1]:
            s["points"] = max(1, round(s["points"] * 100 / tot))
            acc += s["points"]
        out[-1]["points"] = max(1, 100 - acc)
    return out


# ---------------------------------------------------------------- tách bài không cần AI

HEAD = re.compile(r"^\s*(?:#+\s*)?(bai|cau|problem|task)\s*(\d+|[ivx]{1,4}|[a-h])\s*[.:)\-–—]?\s*(.*)$", re.I)
SEC = [
    ("input", re.compile(r"^\s*(?:#+\s*)?(du lieu vao|du lieu|dau vao|input|inp)\b\s*[:.]?\s*", re.I)),
    ("output", re.compile(r"^\s*(?:#+\s*)?(ket qua|du lieu ra|dau ra|output|out)\b\s*[:.]?\s*", re.I)),
    ("sample", re.compile(r"^\s*(?:#+\s*)?(vi du|vd|example|sample|test vi du)\b\s*\d*\s*[:.]?\s*", re.I)),
    ("explain", re.compile(r"^\s*(?:#+\s*)?(giai thich|explanation|note)\b\s*[:.]?\s*", re.I)),
    ("limits", re.compile(r"^\s*(?:#+\s*)?(rang buoc|gioi han|subtask|cham diem|constraints?|scoring)\b\s*[:.]?\s*", re.I)),
]
TABLE_HEAD = re.compile(r"^\s*(input|du lieu vao|vao|\w+\.inp)\s*[|\t ]+\s*(output|ket qua|ra|\w+\.out)\s*$", re.I)


def split_problems(raw):
    lines = raw.replace("\r", "").split("\n")
    heads = []
    for i, ln in enumerate(lines):
        m = HEAD.match(knowledge.norm(ln))
        if m and len(ln.strip()) < 120:
            heads.append(i)
    if not heads:
        blocks, title_lines = [lines], []
    else:
        title_lines = lines[:heads[0]]
        blocks = [lines[a:b] for a, b in zip(heads, heads[1:] + [len(lines)])]
    title = " ".join(l.strip() for l in title_lines if l.strip())[:120] or "Đề tải lên"
    dur = re.search(r"(\d{2,3})\s*phut", knowledge.norm(raw))
    probs = [parse_block(b, k) for k, b in enumerate(blocks, 1)]
    return {"title": title, "duration": int(dur.group(1)) if dur else 180, "problems": probs}


def _paragraphs(ls):
    """Nối các dòng bị ngắt do PDF thành đoạn văn; giữ gạch đầu dòng."""
    out, cur = [], ""
    for l in ls:
        s = l.strip()
        if not s:
            if cur:
                out.append(cur); cur = ""
            continue
        if re.match(r"^([-•+*]|\d+[.)]|[a-z][.)])\s", s) or (cur and cur.rstrip().endswith(":")):
            if cur:
                out.append(cur)
            cur = "- " + re.sub(r"^[-•+*]\s*", "", s) if re.match(r"^[-•+*]\s", s) else s
        else:
            cur = (cur + " " + s).strip() if cur else s
    if cur:
        out.append(cur)
    return "\n\n".join(out)


def parse_block(block, k):
    head = block[0] if block else ""
    m = HEAD.match(knowledge.norm(head)) if block else None
    title = head[m.start(3):].strip() if m else f"Bài {k}"
    title = re.sub(r"\(\s*\d+([.,]\d+)?\s*(điểm|đ)\s*\)", "", title, flags=re.I).strip(" .:-–—")
    codem = re.search(r"\b([A-Z][A-Z0-9_]{2,})\.(?:CPP|PAS|PY|INP|OUT|\*)", title) or re.search(r"\(\s*([A-Z][A-Z0-9_]{2,})\s*\)", title)
    code = _code(codem.group(1)) if codem else _code(title)
    pretty = re.sub(r"\(?\b[A-Z0-9_]{3,}\.(?:CPP|PAS|PY|INP|OUT|\*)\)?", "", title).strip(" -–—:()") or f"Bài {k}"
    if pretty.isupper():
        pretty = pretty.capitalize()
    body = block[1:] if m else block
    sec = {"desc": [], "input": [], "output": [], "sample": [], "explain": [], "limits": []}
    cur = "desc"
    for ln in body:
        n = knowledge.norm(ln)
        if cur == "sample" and TABLE_HEAD.match(n.strip()):
            sec["sample"].append("@@HEAD@@")
            continue
        hit = None
        for name, rx in SEC:
            mm = rx.match(n)
            if mm and not (cur == "sample" and name in ("input", "output") and len(ln.strip()) <= 14):
                hit = (name, mm)
                break
        if hit:
            cur = hit[0]
            rest = ln[hit[1].end():].strip()
            if cur == "sample":
                sec["sample"].append("@@NEW@@")
            if rest:
                sec[cur].append(rest)
            continue
        if cur == "sample" and re.match(r"^\s*(input|output|du lieu vao|ket qua)\s*[:.]?\s*$", n.strip()):
            sec["sample"].append("@@" + ("IN" if knowledge.norm(ln).strip().startswith(("input", "du lieu vao")) else "OUT") + "@@")
            continue
        sec[cur].append(ln)
    samples, warn = parse_samples(sec["sample"])
    md = _paragraphs(sec["desc"])
    if sec["input"]:
        md += "\n\n## Dữ liệu vào\n" + _paragraphs(sec["input"])
    if sec["output"]:
        md += "\n\n## Kết quả\n" + _paragraphs(sec["output"])
    if sec["limits"]:
        md += "\n\n## Giới hạn\n" + _paragraphs(sec["limits"])
    explain = _paragraphs(sec["explain"])
    if explain and samples:
        samples[-1]["explain"] = explain
    info = knowledge.norm("\n".join([head] + sec["desc"] + sec["input"] + sec["output"] + sec["limits"]))
    tl = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:giay|second)", info) or re.search(r"(?:thoi gian|time)[^\n]{0,30}?(\d+(?:[.,]\d+)?)\s*s\b", info)
    ml = re.search(r"(\d+)\s*mb\b", info)
    subs = []
    for mm in re.finditer(r"(\d{1,3})\s*%\s*(?:so )?(?:diem|test|bo test)?[^\n.;]*?(?:co|voi|thoa man|ung voi)\s+([^\n;]+)", knowledge.norm("\n".join(sec["limits"] + sec["desc"]))):
        pts = int(mm.group(1))
        if 0 < pts < 100:
            subs.append({"points": pts, "desc": _orig_slice("\n".join(sec["limits"] + sec["desc"]), mm.start(2), mm.end(2))})
    if subs:
        rest = 100 - sum(s["points"] for s in subs)
        if rest > 0:
            subs.append({"points": rest, "desc": "Không có giới hạn gì thêm"})
    return {"title": pretty, "code": code, "statement": md.strip(), "samples": samples, "warn": warn,
            "time_limit": min(10.0, float(tl.group(1).replace(",", "."))) if tl else 1.0,
            "memory_limit": int(ml.group(1)) if ml else 256, "subtasks": _fix_subtasks(subs)}


def _orig_slice(text, a, b):
    return re.sub(r"\s+", " ", text[a:b]).strip(" .")[:120]


def parse_samples(ls):
    """Tách các dòng trong mục Ví dụ thành [{input, output}].
    Hỗ trợ: bảng 2 cột (dòng cột OUTPUT có tab ở đầu do extract.py đánh dấu), hoặc các nhãn Input:/Output: riêng."""
    samples, warn = [], ""
    groups, cur = [], []
    for l in ls:
        if l in ("@@NEW@@", "@@HEAD@@"):
            if any(x.strip() and not x.startswith("@@") for x in cur):
                groups.append(cur)
            cur = [] if l == "@@NEW@@" else ["@@HEAD@@"]
            continue
        cur.append(l)
    if any(x.strip() and not x.startswith("@@") for x in cur):
        groups.append(cur)
    for g in groups:
        g = [x for x in g if x != "@@HEAD@@"]
        if "@@IN@@" in g or "@@OUT@@" in g:
            ins, outs, mode = [], [], "in"
            for x in g:
                if x == "@@IN@@":
                    if outs:
                        samples.append({"input": _clean(ins), "output": _clean(outs), "explain": ""})
                        ins, outs = [], []
                    mode = "in"
                elif x == "@@OUT@@":
                    mode = "out"
                else:
                    (ins if mode == "in" else outs).append(x)
            if ins or outs:
                samples.append({"input": _clean(ins), "output": _clean(outs), "explain": ""})
        elif any(x.startswith("\t") for x in g):
            ins = [x for x in g if not x.startswith("\t")]
            outs = [x[1:] for x in g if x.startswith("\t")]
            samples.append({"input": _clean(ins), "output": _clean(outs), "explain": ""})
        else:
            body = [x for x in g if x.strip()]
            if len(body) >= 2:
                samples.append({"input": _clean(body[:-1]), "output": _clean(body[-1:]), "explain": ""})
                warn = "Không phân biệt được input/output của ví dụ — đã đoán dòng cuối là output. Hãy kiểm tra lại."
            elif body:
                samples.append({"input": _clean(body), "output": "", "explain": ""})
                warn = "Ví dụ thiếu output — hãy điền lại."
    samples = [s for s in samples if s["input"].strip() or s["output"].strip()]
    if not samples:
        warn = "Không tìm thấy ví dụ trong đề — hãy thêm ví dụ (cần để chấm bài)."
    return samples, warn


def _clean(ls):
    return "\n".join(l.rstrip() for l in ls if l.strip() != "").strip("\n")


# ================================================================== giai đoạn 2: tạo bài + contest

def build_contest(draft, mode, log=print):
    probs = draft.get("problems") or []
    if not probs:
        raise ValueError("Bản nháp không có bài nào.")
    for i, p in enumerate(probs, 1):
        if not (p.get("statement") or "").strip():
            raise ValueError(f"Bài {i} chưa có nội dung đề.")
    st = ai_gen.status()
    use_ai = mode == "ai" or (mode == "auto" and st["ready"])
    if use_ai and not st["ready"]:
        raise ValueError("Chưa sẵn sàng dùng AI (thiếu thư viện anthropic hoặc API key).")
    if use_ai and not jc.GPP:
        log("Cảnh báo: không có g++ nên không tự kiểm tra được lời giải của AI.")
    cid = "up" + time.strftime("%y%m%d%H%M%S") + uuid.uuid4().hex[:3]
    pids = [f"{cid}_{k}" for k in range(1, len(probs) + 1)]
    results = [None] * len(probs)

    def work(k):
        p = dict(probs[k])
        p["subtasks"] = _fix_subtasks(p.get("subtasks"))
        p["samples"] = [s for s in (p.get("samples") or []) if (s.get("input") or "").strip()]
        try:
            results[k] = make_problem(pids[k], p, k + 1, cid, use_ai, log)
        except Exception as e:
            traceback.print_exc()
            log(f"[{p.get('title')}] lỗi: {e} — tạo bài ở chế độ không AI.")
            results[k] = make_problem(pids[k], p, k + 1, cid, False, log)

    threads = [threading.Thread(target=work, args=(k,)) for k in range(len(probs))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    contest = {"id": cid, "title": (draft.get("title") or "Đề tải lên").strip(), "duration": int(draft.get("duration") or 180),
               "problems": pids, "status": "ready", "imported": True, "source": "ai" if use_ai else "offline",
               "created": time.strftime("%Y-%m-%d %H:%M"),
               "note": f"{len(pids)} bài, tạo tự động từ file đề" + (" bằng AI" if use_ai else " (không AI, chấm trên test ví dụ)")}
    with _reg_lock:
        lst = list_contests_imported()
        lst.insert(0, contest)
        _save_contests(lst)
    log(f"Xong! Đã tạo contest \"{contest['title']}\" gồm {len(pids)} bài.")
    return {"contest": contest, "problems": results}


def list_contests_imported():
    try:
        with open(CONTESTS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_contests(lst):
    os.makedirs(os.path.dirname(CONTESTS), exist_ok=True)
    tmp = CONTESTS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lst, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CONTESTS)


def delete_contest(cid):
    with _reg_lock:
        lst = list_contests_imported()
        c = next((x for x in lst if x["id"] == cid), None)
        if not c:
            raise ValueError("Không tìm thấy contest")
        for pid in c["problems"]:
            d = os.path.join(jc.PROBLEMS_DIR, pid)
            meta = os.path.join(d, "problem.json")
            if pid.startswith(cid) and os.path.isfile(meta):
                shutil.rmtree(d, ignore_errors=True)
        _save_contests([x for x in lst if x["id"] != cid])
    return {"ok": True}


def statement_with_samples(p):
    md = p["statement"].strip()
    md = re.sub(r"\n#+\s*V[íi] d[ụu][\s\S]*?(?=\n#+\s|\Z)", "\n", md).strip()   # bỏ mục ví dụ cũ nếu có
    for k, s in enumerate(p["samples"], 1):
        md += f"\n\n## Ví dụ{' ' + str(k) if len(p['samples']) > 1 else ''}\n```input\n{s['input'].rstrip()}\n```\n```output\n{s['output'].rstrip()}\n```"
        if s.get("explain"):
            md += f"\n\n**Giải thích:** {s['explain'].strip()}"
    if len(p["subtasks"]) > 1 and "| Subtask" not in md:
        md += "\n\n## Subtask\n| Subtask | Điểm | Giới hạn thêm |\n|---|---|---|\n" + "\n".join(
            f"| {i} | {s['points']} | {s['desc'].replace('|', '/')} |" for i, s in enumerate(p["subtasks"], 1))
    return md + "\n"


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def make_problem(pid, p, order, cid, use_ai, log):
    d = os.path.join(jc.PROBLEMS_DIR, pid)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    title = p["title"].strip() or f"Bài {order}"
    meta = {"title": title, "code": _code(p.get("code") or title), "topic": None, "order": order, "difficulty": 2,
            "time_limit": float(p.get("time_limit") or 1), "memory_limit": int(p.get("memory_limit") or 256),
            "subtasks": p["subtasks"], "source": "upload", "contest": cid, "tests_mode": "static"}
    _write(os.path.join(d, "statement.md"), statement_with_samples(p))
    plain = p["statement"] + "\n" + "\n".join(s["input"] for s in p["samples"])
    sol = None
    if use_ai:
        sol, report = ai_problem(pid, d, p, meta, log)
    if sol is None:
        for fn in ("sol.cpp", "brute.cpp", "gen.py", "hints.json"):
            if os.path.isfile(os.path.join(d, fn)):
                os.remove(os.path.join(d, fn))
        an = knowledge.analyze_text(plain)
        meta["topic"] = an["algorithm"].get("topic") or "complexity"
        meta["verified"] = {"mode": "offline", "note": "Không có lời giải chuẩn — chỉ chấm trên test ví dụ của đề."}
        an["skeleton"] = True
        _write(os.path.join(d, "analysis.json"), json.dumps(an, ensure_ascii=False, indent=1))
        _write(os.path.join(d, "skeleton.cpp"), knowledge.TEMPLATES[an.get("template") or "brute"])
        tests = [(1, s["input"].rstrip("\n") + "\n", f"ví dụ {k}", s["output"]) for k, s in enumerate(p["samples"], 1)]
        meta["subtasks"] = [{"points": 100, "desc": "Các test ví dụ trong đề"}]
        save_static_tests(d, [(1, inp, note, out) for _, inp, note, out in tests])
        log(f"[{title}] Tạo xong (không AI): dạng bài gợi ý = {an['algorithm']['name']}, chấm trên {len(tests)} test ví dụ.")
        report = meta["verified"]
    _write(os.path.join(d, "problem.json"), json.dumps(meta, ensure_ascii=False, indent=1))
    return {"id": pid, "title": title, "verified": report}


# ---------------------------------------------------------------- bài có AI

def ai_problem(pid, d, p, meta, log):
    """Gọi AI giải + tự kiểm tra. Trả về (dict lời giải, báo cáo) hoặc (None, None) nếu thất bại hẳn."""
    title = p["title"]
    try:
        ans = ai_gen.solve(p, log=log)
    except ai_gen.AIError as e:
        log(f"[{title}] AI không giải được: {e}")
        return None, None
    report, state = {}, {"gen_retry": False}
    for attempt in range(3):
        report, feedback = verify(pid, d, p, meta, ans, log, state)
        if not feedback:
            break
        if attempt == 2:
            log(f"[{title}] Vẫn còn vấn đề sau 2 lần sửa: {feedback.splitlines()[0]}")
            break
        try:
            ans = ai_gen.repair(p, ans, feedback, log=log)
        except ai_gen.AIError as e:
            log(f"[{title}] Không sửa được: {e}")
            break
    if not report.get("sol_ok"):
        return None, None
    # ghi các file dạy học
    meta["topic"] = ans.get("topic") or "complexity"
    meta["difficulty"] = max(1, min(4, int(ans.get("difficulty") or 2)))
    meta["verified"] = report
    analysis = {k: ans.get(k) for k in ("signs", "algorithm", "alternatives", "hints", "pitfalls", "code_hint", "flags")}
    analysis["algorithm"] = dict(analysis.get("algorithm") or {}, topic=meta["topic"])
    analysis["knowledge"] = list(dict.fromkeys([meta["topic"], "complexity"]))
    analysis["source"] = "ai"
    _write(os.path.join(d, "analysis.json"), json.dumps(analysis, ensure_ascii=False, indent=1))
    opt = ans.get("opt") or {}
    hints = {"flags": {k: v for k, v in (ans.get("flags") or {}).items() if v}, "rules": []}
    if opt.get("name"):
        hints["opt"] = {"slow": opt.get("slow") or [], "name": opt["name"], "idea": opt.get("idea", ""),
                        "code": opt.get("code", ""), "why": opt.get("why", "")}
    _write(os.path.join(d, "hints.json"), json.dumps(hints, ensure_ascii=False, indent=1))
    return ans, report


GEN_RUNNER = r'''
import json, os, random, sys
sys.path.insert(0, sys.argv[1])
import importlib.util
spec = importlib.util.spec_from_file_location("gen_mod", sys.argv[2])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
rng = random.Random(getattr(mod, "SEED", 2024))
out = open(sys.argv[3], "w", encoding="utf-8")
total = cnt = 0
for t in mod.tests(rng):
    sub, inp, note = t[0], t[1], (t[2] if len(t) > 2 else "")
    if hasattr(mod, "validate"):
        mod.validate(inp, sub)
    cnt += 1; total += len(inp)
    if cnt > 150 or total > 60_000_000:
        raise SystemExit("Bộ sinh test tạo quá nhiều dữ liệu")
    out.write(json.dumps([int(sub), str(inp), str(note)], ensure_ascii=False) + "\n")
out.close()
'''

ALLOWED_IMPORTS = {"os", "sys", "random", "math", "string", "itertools", "collections", "genlib", "functools", "heapq", "bisect"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "getattr", "setattr",
                "delattr", "vars", "breakpoint", "help", "memoryview", "exit", "quit"}


def check_gen_safe(code):
    """Bộ sinh test do AI viết sẽ được chạy trên máy bạn -> chỉ cho phép một tập lệnh an toàn."""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    raise ValueError(f"gen.py import {a.name} (không được phép)")
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                raise ValueError(f"gen.py import từ {node.module} (không được phép)")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            raise ValueError(f"gen.py dùng {node.id} (không được phép)")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr not in ("__file__",):
                raise ValueError("gen.py truy cập thuộc tính ẩn")
            if isinstance(node.value, ast.Name) and node.value.id in ("os", "sys") and node.attr not in ("path",):
                raise ValueError(f"gen.py dùng {node.value.id}.{node.attr} (không được phép)")
            if isinstance(node.value, ast.Attribute) and getattr(node.value.value, "id", "") == "os" and \
                    node.attr not in ("dirname", "abspath", "join", "basename"):
                raise ValueError(f"gen.py dùng os.path.{node.attr} (không được phép)")


def run_gen(d, code, log):
    check_gen_safe(code)
    _write(os.path.join(d, "gen.py"), code)
    with tempfile.TemporaryDirectory() as td:
        runner = os.path.join(td, "runner.py")
        outp = os.path.join(td, "tests.jsonl")
        _write(runner, GEN_RUNNER)
        env = {k: v for k, v in os.environ.items() if k.upper() in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME", "USERPROFILE")}
        env["PYTHONIOENCODING"] = "utf-8"
        r = subprocess.run([sys.executable, "-I", runner, jc.PROBLEMS_DIR, os.path.join(d, "gen.py"), outp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, cwd=td, env=env)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout or "lỗi không rõ")[-1500:])
        tests = []
        with open(outp, encoding="utf-8") as f:
            for ln in f:
                sub, inp, note = json.loads(ln)
                tests.append((sub, inp, note))
    return tests


def verify(pid, d, p, meta, ans, log, state):
    """Kiểm tra lời giải AI. Trả về (báo cáo, phản hồi lỗi cho AI hoặc '' nếu ổn)."""
    title = p["title"]
    report = {"mode": "ai", "sol_ok": False, "samples_ok": False, "tests": 0, "brute_checked": 0, "brute_mismatch": 0, "notes": []}
    sol = ans.get("sol_cpp") or ""
    _write(os.path.join(d, "sol.cpp"), sol)
    if ans.get("brute_cpp"):
        _write(os.path.join(d, "brute.cpp"), ans["brute_cpp"])
    if not jc.GPP:
        report["sol_ok"] = True
        report["notes"].append("Không có g++ nên chưa kiểm tra được lời giải; chỉ chấm trên test ví dụ.")
        meta["subtasks"] = [{"points": 100, "desc": "Các test ví dụ trong đề"}]
        save_static_tests(d, [(1, s["input"].rstrip("\n") + "\n", f"ví dụ {k}", s["output"]) for k, s in enumerate(p["samples"], 1)])
        report["tests"] = len(p["samples"])
        return report, ""
    exe, err = jc.compile_cpp(sol, tag=f"sol_{pid}")
    if err:
        return report, "Lời giải chuẩn sol_cpp bị LỖI BIÊN DỊCH (g++ -std=c++17):\n" + err[-2500:]
    tl = float(meta["time_limit"])
    # 1) khớp ví dụ
    for k, s in enumerate(p["samples"], 1):
        r = jc.run_exe(exe, s["input"].rstrip("\n") + "\n", time_limit=max(5.0, tl * 3))
        if r["status"] != "OK" or not jc.same_output(r["out"], s["output"]):
            return report, (f"Lời giải chuẩn chạy SAI ví dụ {k} của đề.\nInput:\n{s['input']}\nĐáp án đúng:\n{s['output']}\n"
                            f"Lời giải in ra ({r['status']}):\n{r['out'][:2000]}\n{r.get('err', '')[:500]}")
    report["samples_ok"] = bool(p["samples"])
    log(f"[{title}] Lời giải AI khớp {len(p['samples'])} ví dụ của đề.")
    # 2) sinh test
    try:
        raw = run_gen(d, ans.get("gen_py") or "", log)
    except Exception as e:
        report["notes"].append(f"Bộ sinh test lỗi ({str(e).splitlines()[-1][:200] if str(e) else e}) — dùng test ví dụ.")
        log(f"[{title}] Bộ sinh test của AI lỗi: {str(e)[-300:]}")
        raw = []
        if not state["gen_retry"]:
            state["gen_retry"] = True
            return report, "Bộ sinh test gen_py bị lỗi khi chạy:\n" + str(e)[-2000:] + "\nHãy sửa gen_py (giữ nguyên lời giải nếu đúng)."
    nsub = len(meta["subtasks"])
    seen, tests = set(), []
    for k, s in enumerate(p["samples"], 1):
        inp = s["input"].rstrip("\n") + "\n"
        seen.add(" ".join(inp.split()))
        tests.append([1, inp, f"ví dụ {k}"])
    for sub, inp, note in raw:
        key = " ".join(inp.split())
        if key in seen:
            continue
        seen.add(key)
        tests.append([min(max(1, int(sub)), nsub), inp if inp.endswith("\n") else inp + "\n", note])
    # 3) đáp án bằng lời giải chuẩn
    final, slow = [], 0
    for sub, inp, note in tests:
        r = jc.run_exe(exe, inp, time_limit=max(10.0, tl * 5))
        if r["status"] != "OK":
            return report, (f"Lời giải chuẩn bị {r['status']} trên một test hợp lệ ({note}, {len(inp)} ký tự). {r.get('err', '')[:300]}\n"
                            f"Đầu input: {inp[:500]}")
        if r["time_ms"] > tl * 1000:
            slow += 1
        final.append((sub, inp, note, r["out"]))
    if slow:
        report["notes"].append(f"{slow} test lời giải chuẩn chạy quá {tl}s trên máy này.")
    # 4) đối chiếu lời giải trâu trên test nhỏ
    if ans.get("brute_cpp"):
        bexe, berr = jc.compile_cpp(ans["brute_cpp"], tag=f"brute_{pid}")
        if berr:
            report["notes"].append("Lời giải trâu lỗi biên dịch nên không đối chiếu được.")
        else:
            small = [t for t in final if len(t[1]) <= 3000][:40]
            bad = None
            for sub, inp, note, out in small:
                r = jc.run_exe(bexe, inp, time_limit=4)
                if r["status"] != "OK":
                    continue
                report["brute_checked"] += 1
                if not jc.same_output(r["out"], out):
                    report["brute_mismatch"] += 1
                    bad = bad or (inp, out, r["out"], note)
            if bad:
                return report, (f"Lời giải chuẩn và lời giải trâu cho KẾT QUẢ KHÁC NHAU trên {report['brute_mismatch']} test nhỏ.\n"
                                f"Ví dụ ({bad[3]}):\nInput:\n{bad[0][:1500]}\nLời giải chuẩn in:\n{bad[1][:500]}\nLời giải trâu in:\n{bad[2][:500]}\n"
                                "Hãy xác định bên nào sai rồi sửa.")
            log(f"[{title}] Đối chiếu lời giải trâu: khớp {report['brute_checked']} test nhỏ.")
    final = merge_empty_subtasks(meta, final, report)
    save_static_tests(d, final)
    report["tests"] = len(final)
    report["sol_ok"] = True
    log(f"[{title}] Đã tạo {len(final)} test có đáp án.")
    return report, ""


def merge_empty_subtasks(meta, tests, report):
    """Subtask không có test nào thì không bao giờ lấy được điểm -> gộp điểm của nó vào subtask kế tiếp."""
    subs = meta["subtasks"]
    have = {t[0] for t in tests}
    if all(i in have for i in range(1, len(subs) + 1)):
        return tests
    keep, remap, carry = [], {}, 0
    for i, s in enumerate(subs, 1):
        if i in have:
            keep.append({"points": s["points"] + carry, "desc": s["desc"]})
            remap[i] = len(keep)
            carry = 0
        else:
            carry += s["points"]
            report["notes"].append(f"Subtask {i} ({s['desc']}) không có test riêng nên được gộp vào subtask sau.")
    if not keep:
        keep = [{"points": 100, "desc": "Các test ví dụ trong đề"}]
    keep[-1]["points"] += carry
    meta["subtasks"] = keep
    return [(remap.get(t[0], len(keep)),) + tuple(t[1:]) for t in tests]


def save_static_tests(d, tests):
    """tests: [(subtask, input, ghi chú, output)] -> problems/<mã>/data/NNN.in/.out + manifest.json"""
    tdir = os.path.join(d, "data")
    if os.path.isdir(tdir):
        shutil.rmtree(tdir)
    os.makedirs(tdir)
    items = []
    for i, (sub, inp, note, out) in enumerate(tests, 1):
        name = f"{i:03d}"
        _write(os.path.join(tdir, name + ".in"), inp)
        _write(os.path.join(tdir, name + ".out"), out if out.endswith("\n") else out + "\n")
        items.append({"name": name, "subtask": sub, "note": note, "size": len(inp)})
    with open(os.path.join(tdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"static": True, "tests": items, "count": len(items)}, f, ensure_ascii=False, indent=1)


# ================================================================== phân tích cho khung "Phân tích & gợi ý"

def analysis_for(pid):
    """Phân tích của một bài: file analysis.json (bài tải lên) hoặc tự động từ đề + hints_data (bài có sẵn)."""
    meta = jc.load_problem(pid)
    d = os.path.join(jc.PROBLEMS_DIR, pid)
    path = os.path.join(d, "analysis.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            an = json.load(f)
    else:
        an = knowledge.analyze_text(meta["statement"], meta.get("topic"))
        an["source"] = "auto"
        try:
            from hints_data import HINTS
            opt = HINTS.get(pid, {}).get("opt")
        except Exception:
            opt = None
        if opt:
            an["algorithm"] = {"name": opt["name"], "reason": opt.get("why", "") + (" " + opt.get("idea", "") if opt.get("idea") else ""),
                               "complexity": an["algorithm"].get("complexity", ""), "topic": meta.get("topic")}
            an["code_hint"] = {"title": opt["name"], "code": opt.get("code", ""), "why": opt.get("why", "")}
        an["knowledge"] = list(dict.fromkeys([meta.get("topic")] + an.get("knowledge", [])))
    tpl = an.get("template")
    if not an.get("code_hint") and tpl in knowledge.TEMPLATES:
        an["code_hint"] = {"title": "Khung code theo dạng bài", "code": knowledge.TEMPLATES[tpl], "why": "Khung chung của dạng bài, cần sửa phần đọc dữ liệu và điều kiện cho đúng đề."}
    an["knowledge"] = knowledge.topic_list([k for k in an.get("knowledge", []) if k])
    an["has_solution"] = os.path.isfile(os.path.join(d, "sol.cpp"))
    an["verified"] = meta.get("verified")
    return an
