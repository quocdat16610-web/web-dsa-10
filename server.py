# -*- coding: utf-8 -*-
"""
Server chạy trên máy bạn: mở website ôn thi + nhận code C++ để chấm.
Chạy:  python server.py      (hoặc nhấp đúp CHAY_WEB.bat)
Chỉ lắng nghe ở 127.0.0.1 nên máy khác trong mạng không truy cập được.
"""
import json
import mimetypes
import os
import sys
import threading
import traceback
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote, parse_qs

import analyzer
import ai_gen
import debugger
import importer
import judge_core as jc
import knowledge
import steps

ROOT = jc.ROOT
WEB = os.path.join(ROOT, "web")
CONTENT = os.path.join(ROOT, "content")
PORT = int(os.environ.get("PORT", "8686"))
VERSION = 5          # tăng mỗi khi thêm API; web dùng để phát hiện server cũ còn chạy
MAX_BODY = 60 * 1024 * 1024     # tải file đề tối đa ~40 MB (sau khi mã hóa base64)


def simulate(pid, inp):
    """Mô phỏng LỜI GIẢI CHUẨN chạy trên một input: ghi lại từng bước (dùng bộ gỡ lỗi) + vị trí các [BƯỚC n]."""
    import hashlib
    jc.load_problem(pid)
    path = os.path.join(jc.PROBLEMS_DIR, pid, "sol.cpp")
    if not os.path.isfile(path):
        return {"status": "NOSOL", "error": "Bài này chưa có lời giải chuẩn để mô phỏng. Hãy dùng tab Gỡ lỗi để mô phỏng code của chính bạn."}
    code = jc.read_text(path)
    key = hashlib.sha1((code + "\0" + inp).encode("utf-8")).hexdigest()[:16]
    cache = os.path.join(jc.BUILD_DIR, f"sim_{pid}_{key}.json")
    if os.path.isfile(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    res = debugger.debug_run(code, inp)
    res["code"] = code
    res["steps"] = steps.step_ranges(code)
    if res.get("status") in ("OK", "RE", "TLE"):
        os.makedirs(jc.BUILD_DIR, exist_ok=True)
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False)
    return res


def all_contests():
    with open(os.path.join(CONTENT, "exams.json"), encoding="utf-8") as f:
        base = json.load(f)
    return importer.list_contests_imported() + base


def stop_old_server(port):
    """Nếu cổng đang bị một server ôn thi bản CŨ chiếm thì yêu cầu nó tắt. Trả về True nếu đã giải phóng."""
    import urllib.request
    import json as _json
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as r:
            info = _json.loads(r.read().decode("utf-8"))
    except Exception:
        return False
    if info.get("version", 0) >= VERSION:
        return False
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/shutdown", data=b"{}", method="POST")
        urllib.request.urlopen(req, timeout=2)
    except Exception:
        print(f"  [!] Cổng {port} đang bị server bản CŨ chiếm. Hãy đóng cửa sổ đen cũ (hoặc nhấn Ctrl+C trong đó).")
        return False
    import time as _t
    _t.sleep(1.0)
    return True

mimetypes.add_type("text/markdown; charset=utf-8", ".md")
mimetypes.add_type("application/javascript; charset=utf-8", ".js")
mimetypes.add_type("text/css; charset=utf-8", ".css")
mimetypes.add_type("application/json; charset=utf-8", ".json")


def safe_join(base, rel):
    p = os.path.normpath(os.path.join(base, rel.lstrip("/\\")))
    if not p.startswith(os.path.normpath(base)):
        return None
    return p


class Handler(BaseHTTPRequestHandler):
    server_version = "HSGJudge/1.0"

    def log_message(self, fmt, *args):
        if args and "/api/" in str(args[0]):
            sys.stdout.write("  " + (fmt % args) + "\n")

    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path):
        if not path or not os.path.isfile(path):
            self.send_error(404, "Không tìm thấy")
            return
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") and "charset" not in ctype:
            ctype += "; charset=utf-8"
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    # ------------------------------------------------------------ GET
    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        try:
            if path == "/api/status":
                return self.send_json({"ok": True, "gpp": jc.gpp_version(), "gpp_path": jc.GPP, "version": VERSION})
            if path == "/api/problems":
                return self.send_json(jc.list_problems())
            if path.startswith("/api/problem/"):
                return self.send_json(jc.load_problem(path.split("/")[-1]))
            if path.startswith("/api/steps/"):
                pid = path.split("/")[-1]
                jc.load_problem(pid)
                return self.send_json(steps.parse_steps(pid))
            if path == "/api/knowledge":
                return self.send_json(knowledge.public_data())
            if path.startswith("/api/analysis/"):
                return self.send_json(importer.analysis_for(path.split("/")[-1]))
            if path == "/api/contests":
                return self.send_json(all_contests())
            if path == "/api/ai/status":
                return self.send_json(ai_gen.status())
            if path.startswith("/api/import/job/"):
                return self.send_json(importer.get_job(path.split("/")[-1]))
            if path.startswith("/api/simulate/"):
                pid = path.split("/")[-1]
                p = jc.load_problem(pid)
                k = int((parse_qs(urlparse(self.path).query).get("k") or ["0"])[0])
                ins = [m.group(1) for m in __import__("re").finditer(r"```input\n([\s\S]*?)```", p["statement"])]
                if not ins:
                    return self.send_json({"status": "ERR", "error": "Đề không có ví dụ để mô phỏng."})
                return self.send_json(simulate(pid, ins[min(k, len(ins) - 1)]))
            if path.startswith("/api/solution/"):
                pid = path.split("/")[-1]
                jc.load_problem(pid)  # kiểm tra mã bài hợp lệ
                d = os.path.join(jc.PROBLEMS_DIR, pid)
                brute = os.path.join(d, "brute.cpp")
                sol = os.path.join(d, "sol.cpp")
                if not os.path.isfile(sol):
                    sk = os.path.join(d, "skeleton.cpp")
                    return self.send_json({"code": "", "skeleton": jc.read_text(sk) if os.path.isfile(sk) else "", "brute": ""})
                return self.send_json({
                    "code": jc.read_text(sol),
                    "brute": "\n".join(l for l in jc.read_text(brute).splitlines()
                                       if "KY_VONG" not in l) if os.path.isfile(brute) else "",
                })
            if path.startswith("/content/"):
                return self.send_file(safe_join(CONTENT, path[len("/content/"):]))
            if path == "/":
                path = "/index.html"
            if path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            return self.send_file(safe_join(WEB, path))
        except Exception as e:
            traceback.print_exc()
            return self.send_json({"error": str(e)}, 500)

    # ------------------------------------------------------------ POST
    def do_POST(self):
        path = urlparse(self.path).path
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > MAX_BODY:
                return self.send_json({"error": "Dữ liệu gửi lên quá lớn (tối đa khoảng 40 MB)."}, 413)
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            if path == "/api/judge":
                print(f"  -> Chấm bài {body.get('id')}")
                res = jc.judge(body["id"], body["code"], log=lambda m: print("  " + m))
                print(f"  <- {res['verdict']}  {res['score']}/{res['max_score']} điểm")
                try:
                    res["analysis"] = analyzer.analyze(body["id"], body["code"], res["verdict"],
                                                       res.get("score"), res.get("max_score"))
                except Exception:
                    traceback.print_exc()
                return self.send_json(res)
            if path == "/api/shutdown":          # bản server mới hơn yêu cầu bản cũ tắt để nhường cổng
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return self.send_json({"ok": True})
            if path == "/api/debug":
                inp = body.get("input", "")
                if len(inp) > 20000:
                    return self.send_json({"status": "ERR", "error": "Input quá lớn để gỡ lỗi (tối đa 20.000 ký tự). Hãy dùng test nhỏ."})
                return self.send_json(debugger.debug_run(body.get("code", ""), inp))
            if path == "/api/analyze":
                return self.send_json(analyzer.analyze(body.get("id", ""), body.get("code", ""),
                                                       body.get("verdict"), body.get("score"), body.get("max_score")))
            if path == "/api/simulate":
                inp = body.get("input", "")
                if len(inp) > 5000:
                    return self.send_json({"status": "ERR", "error": "Input quá lớn để mô phỏng (tối đa 5.000 ký tự)."})
                return self.send_json(simulate(body.get("id", ""), inp))
            if path == "/api/detect":
                return self.send_json(knowledge.analyze_text(body.get("text", "")))
            if path == "/api/ai/config":
                return self.send_json(ai_gen.save_config(body.get("api_key"), body.get("model")))
            if path == "/api/import/extract":
                import base64
                files = [{"name": f.get("name", "file"), "type": f.get("type", ""), "bytes": base64.b64decode(f.get("data", ""))}
                         for f in body.get("files", [])]
                jid = importer.start_job("extract", importer.extract_draft, files, body.get("text", ""), body.get("mode", "auto"))
                return self.send_json({"job": jid})
            if path == "/api/import/build":
                jid = importer.start_job("build", importer.build_contest, body.get("draft") or {}, body.get("mode", "auto"))
                return self.send_json({"job": jid})
            if path == "/api/contest/delete":
                return self.send_json(importer.delete_contest(body.get("id", "")))
            if path == "/api/run":
                return self.send_json(jc.run_custom(body.get("code", ""), body.get("input", "")))
            return self.send_json({"error": "Không có API này"}, 404)
        except Exception as e:
            traceback.print_exc()
            return self.send_json({"error": str(e)}, 500)


def main():
    print("=" * 60)
    print("  WEBSITE ÔN THI HSG TIN HỌC - DSA")
    print("=" * 60)
    v = jc.gpp_version()
    if v:
        print(f"  g++ : {v}\n        ({jc.GPP})")
    else:
        print("  [!] KHÔNG tìm thấy g++. Website vẫn chạy nhưng không chấm được bài.")
        print("      Xem phần 'Cài g++' trong HUONG_DAN.md")
    port = PORT
    httpd = None
    if stop_old_server(PORT):
        print("  Đã tắt server bản cũ đang chạy.")
    for p in range(port, port + 20):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            port = p
            break
        except OSError:
            continue
    if httpd is None:
        print("Không mở được cổng mạng nào từ", PORT)
        return
    url = f"http://127.0.0.1:{port}/"
    print(f"  Website: {url}")
    print("  Giữ cửa sổ này mở trong lúc học. Nhấn Ctrl+C để tắt.")
    print("=" * 60)
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã tắt server.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    main()
