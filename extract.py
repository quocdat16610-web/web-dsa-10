# -*- coding: utf-8 -*-
"""
Lấy chữ từ file đề (PDF / ảnh) khi KHÔNG dùng AI.
  - PDF: thử lần lượt `pdftotext` (Poppler), thư viện `pypdf` (nếu có), rồi bộ đọc PDF tự viết
         (chỉ dùng thư viện chuẩn, hiểu nén Flate, object stream và bảng ToUnicode -> đọc được tiếng Việt
         với đa số PDF xuất từ Word).
  - Ảnh: dùng `tesseract` nếu máy có cài (gói ngôn ngữ vie). Không có thì báo cần AI hoặc dán chữ.
PDF scan (chỉ có ảnh, không có chữ) cũng cần AI hoặc tesseract.
"""
import os
import re
import shutil
import subprocess
import tempfile
import zlib


class ExtractError(Exception):
    pass


# ================================================================== bộ đọc PDF tối giản

WS = b" \t\r\n\f\x00"
DELIM = b"()<>[]{}/%"


class Ref:
    __slots__ = ("num",)

    def __init__(self, num):
        self.num = num


class Name(str):
    pass


class Lexer:
    def __init__(self, data, pos=0):
        self.d = data
        self.i = pos

    def skip(self):
        d, n = self.d, len(self.d)
        while self.i < n:
            c = d[self.i]
            if c in WS:
                self.i += 1
            elif c == 37:  # %
                while self.i < n and d[self.i] not in b"\r\n":
                    self.i += 1
            else:
                break

    def token(self):
        """Trả về 1 token thô: ('num', x) ('name', s) ('str', bytes) ('op', s) ('[',) ..."""
        self.skip()
        d, n = self.d, len(self.d)
        if self.i >= n:
            return None
        c = d[self.i]
        if c == 47:  # /
            j = self.i + 1
            while j < n and d[j] not in WS and d[j] not in DELIM:
                j += 1
            raw = d[self.i + 1:j]
            raw = re.sub(rb"#([0-9a-fA-F]{2})", lambda m: bytes([int(m.group(1), 16)]), raw)
            self.i = j
            return ("name", Name(raw.decode("latin-1")))
        if c == 40:  # (
            depth, j, out = 1, self.i + 1, bytearray()
            while j < n and depth:
                ch = d[j]
                if ch == 92 and j + 1 < n:  # \
                    nx = d[j + 1]
                    esc = {110: 10, 114: 13, 116: 9, 98: 8, 102: 12, 40: 40, 41: 41, 92: 92}
                    if nx in esc:
                        out.append(esc[nx]); j += 2
                    elif 48 <= nx <= 55:
                        k = j + 1
                        oc = b""
                        while k < n and len(oc) < 3 and 48 <= d[k] <= 55:
                            oc += bytes([d[k]]); k += 1
                        out.append(int(oc, 8) & 255); j = k
                    elif nx in b"\r\n":
                        j += 2
                    else:
                        out.append(nx); j += 2
                    continue
                if ch == 40:
                    depth += 1
                elif ch == 41:
                    depth -= 1
                    if depth == 0:
                        break
                out.append(ch); j += 1
            self.i = j + 1
            return ("str", bytes(out))
        if c == 60:  # <
            if self.i + 1 < n and d[self.i + 1] == 60:
                self.i += 2
                return ("<<",)
            j = d.find(b">", self.i)
            hx = re.sub(rb"\s", b"", d[self.i + 1:j])
            if len(hx) % 2:
                hx += b"0"
            self.i = j + 1
            try:
                return ("str", bytes.fromhex(hx.decode("latin-1")))
            except ValueError:
                return ("str", b"")
        if c == 62 and self.i + 1 < n and d[self.i + 1] == 62:
            self.i += 2
            return (">>",)
        if c in b"[]{}":
            self.i += 1
            return (chr(c),)
        j = self.i
        while j < n and d[j] not in WS and d[j] not in DELIM:
            j += 1
        if j == self.i:
            self.i += 1
            return ("op", chr(c))
        w = d[self.i:j].decode("latin-1")
        self.i = j
        try:
            return ("num", float(w) if "." in w else int(w))
        except ValueError:
            return ("op", w)

    def obj(self, tok=None):
        """Đọc một đối tượng PDF đầy đủ (dict, mảng, tham chiếu 'a b R'...)."""
        t = tok or self.token()
        if t is None:
            return None
        k = t[0]
        if k == "<<":
            dct = {}
            while True:
                key = self.token()
                if key is None or key[0] == ">>":
                    return dct
                if key[0] != "name":
                    continue
                dct[str(key[1])] = self.obj()
        if k == "[":
            arr = []
            while True:
                t2 = self.token()
                if t2 is None or t2[0] == "]":
                    return arr
                arr.append(self.obj(t2))
        if k == "num" and isinstance(t[1], int):
            save = self.i
            t2 = self.token()
            if t2 and t2[0] == "num" and isinstance(t2[1], int):
                t3 = self.token()
                if t3 and t3 == ("op", "R"):
                    return Ref(t[1])
            self.i = save
            return t[1]
        if k in ("num", "name", "str"):
            return t[1]
        return t[1] if len(t) > 1 else t[0]


def _decode_stream(dct, raw):
    filt = dct.get("Filter")
    filters = filt if isinstance(filt, list) else [filt] if filt else []
    data = raw
    for f in filters:
        if f == "FlateDecode":
            try:
                data = zlib.decompress(data)
            except zlib.error:
                try:
                    data = zlib.decompressobj().decompress(data)
                except zlib.error:
                    return b""
            parms = dct.get("DecodeParms")
            if isinstance(parms, dict) and parms.get("Predictor", 1) >= 10:
                data = _png_unpredict(data, parms.get("Columns", 1))
        elif f in ("DCTDecode", "JPXDecode", "CCITTFaxDecode"):
            return b""     # ảnh, bỏ qua
        else:
            return b""
    return data


def _png_unpredict(data, cols):
    out, prev, row = bytearray(), bytearray(cols), cols + 1
    for k in range(0, len(data), row):
        ft, line = data[k], bytearray(data[k + 1:k + row])
        for i in range(len(line)):
            left = line[i - 1] if i else 0
            if ft == 2:
                line[i] = (line[i] + prev[i]) & 255
            elif ft == 1:
                line[i] = (line[i] + left) & 255
        out += line
        prev = line
    return bytes(out)


class PDF:
    def __init__(self, data):
        self.d = data
        self.objs = {}      # num -> (dict/obj, stream bytes|None)
        self._scan()

    def _scan(self):
        d = self.d
        for m in re.finditer(rb"(\d+)\s+(\d+)\s+obj\b", d):
            num = int(m.group(1))
            lx = Lexer(d, m.end())
            try:
                o = lx.obj()
            except Exception:
                continue
            stream = None
            lx.skip()
            if d.startswith(b"stream", lx.i):
                s = lx.i + 6
                if d[s:s + 2] == b"\r\n":
                    s += 2
                elif d[s:s + 1] in (b"\n", b"\r"):
                    s += 1
                ln = o.get("Length") if isinstance(o, dict) else None
                if isinstance(ln, int) and d[s + ln:s + ln + 30].lstrip().startswith(b"endstream"):
                    e = s + ln
                else:
                    e = d.find(b"endstream", s)
                stream = _decode_stream(o if isinstance(o, dict) else {}, d[s:e])
            self.objs[num] = (o, stream)
        # object stream (PDF 1.5+): nhiều object nén chung một stream
        for num, (o, st) in list(self.objs.items()):
            if isinstance(o, dict) and o.get("Type") == "ObjStm" and st:
                try:
                    n, first = int(o["N"]), int(o["First"])
                    head = Lexer(st, 0)
                    pairs = [(head.obj(), head.obj()) for _ in range(n)]
                    for onum, off in pairs:
                        if onum not in self.objs:
                            self.objs[onum] = (Lexer(st, first + off).obj(), None)
                except Exception:
                    continue

    def get(self, x):
        seen = 0
        while isinstance(x, Ref) and seen < 20:
            x = self.objs.get(x.num, (None, None))[0]
            seen += 1
        return x

    def stream(self, x):
        if isinstance(x, Ref):
            return self.objs.get(x.num, (None, None))[1]
        return None

    def pages(self):
        root = None
        for o, _ in self.objs.values():
            if isinstance(o, dict) and o.get("Type") == "Catalog":
                root = o
                break
        out = []

        def walk(node, inherited, depth=0):
            node = self.get(node)
            if not isinstance(node, dict) or depth > 30:
                return
            res = node.get("Resources", inherited)
            if node.get("Type") == "Pages" or "Kids" in node:
                for k in self.get(node.get("Kids")) or []:
                    walk(k, res, depth + 1)
            else:
                out.append((node, res))

        if root:
            walk(root.get("Pages"), None)
        if not out:     # không có cây trang: lấy mọi object Page
            out = [(o, o.get("Resources")) for o, _ in self.objs.values() if isinstance(o, dict) and o.get("Type") == "Page"]
        return out


def _parse_cmap(data):
    """ToUnicode CMap -> (dict mã -> chuỗi, số byte mỗi mã)."""
    m, nbytes = {}, 1
    txt = data.decode("latin-1")
    cs = re.search(r"begincodespacerange\s*<([0-9a-fA-F]+)>", txt)
    if cs:
        nbytes = max(1, len(cs.group(1)) // 2)

    def u(h):
        b = bytes.fromhex(h)
        try:
            return b.decode("utf-16-be")
        except UnicodeDecodeError:
            return ""
    for blk in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.S):
        for a, b in re.findall(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]*)>", blk):
            m[int(a, 16)] = u(b)
    for blk in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.S):
        for a, b, rest in re.findall(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*(\[[^\]]*\]|<[0-9a-fA-F]+>)", blk):
            lo, hi = int(a, 16), int(b, 16)
            if rest.startswith("["):
                for k, h in enumerate(re.findall(r"<([0-9a-fA-F]+)>", rest)):
                    m[lo + k] = u(h)
            else:
                base = int(rest[1:-1], 16)
                width = len(rest) - 2
                for k in range(0, min(hi - lo, 65535) + 1):
                    m[lo + k] = u(format(base + k, "0%dx" % width))
    return m, nbytes


def _font_widths(pdf, f):
    """Bảng độ rộng ký tự (đơn vị 1/1000 cỡ chữ) -> hàm mã -> độ rộng."""
    if f.get("Subtype") == "Type0":
        desc = pdf.get(f.get("DescendantFonts")) or [{}]
        d0 = pdf.get(desc[0]) or {}
        dw = d0.get("DW", 1000)
        w = pdf.get(d0.get("W")) or []
        table, k = {}, 0
        while k < len(w) - 1:
            c0 = w[k]
            nxt = pdf.get(w[k + 1])
            if isinstance(nxt, list):
                for j, v in enumerate(nxt):
                    table[c0 + j] = v
                k += 2
            elif k + 2 < len(w):
                for c in range(int(c0), int(nxt) + 1):
                    table[c] = w[k + 2]
                k += 3
            else:
                break
        return lambda c: table.get(c, dw)
    first = f.get("FirstChar", 0)
    ws = pdf.get(f.get("Widths")) or []
    return lambda c: ws[c - first] if 0 <= c - first < len(ws) and isinstance(ws[c - first], (int, float)) else 500


def _page_text(pdf, page, res):
    res = pdf.get(res) or {}
    fonts = pdf.get(res.get("Font")) or {}
    fmap = {}
    for fname, fref in fonts.items():
        f = pdf.get(fref) or {}
        tu = f.get("ToUnicode")
        st = pdf.stream(tu) if tu is not None else None
        cm, nb = _parse_cmap(st) if st else ({}, 2 if f.get("Subtype") == "Type0" else 1)
        fmap[fname] = (cm, nb, _font_widths(pdf, f))
    contents = page.get("Contents")
    contents = pdf.get(contents) if not isinstance(contents, Ref) else contents
    refs = contents if isinstance(contents, list) else [contents]
    data = b"\n".join(pdf.stream(r) or b"" for r in refs if r is not None)
    lx = Lexer(data)
    lines = [{"x": None, "parts": []}]
    out = lines[0]["parts"]
    stack = []
    st = {"font": ({}, 1, lambda c: 500), "fs": 12.0, "a": 1.0, "d": 1.0, "lx": 0.0, "ly": 0.0, "x": 0.0, "lead": 0.0}
    last = {"x": None, "y": None, "fs": None}

    def codes(b):
        nb = st["font"][1]
        return [int.from_bytes(b[k:k + nb], "big") for k in range(0, len(b) - nb + 1, nb)]

    def dec(cs):
        cm = st["font"][0]
        if not cm:
            return "".join(chr(c) for c in cs)
        return "".join(cm.get(c, "") for c in cs)

    def emit(b):
        out = lines[-1]["parts"]
        cs = codes(b)
        txt = dec(cs)
        fs = st["fs"] * abs(st["a"])
        x, y = st["x"], st["ly"]
        if last["y"] is not None and txt:
            dy = abs(y - last["y"])
            pfs = last["fs"] or fs
            if dy > 0.55 * max(fs, pfs):
                lines.append({"x": None, "parts": []})
            elif fs < 0.92 * pfs and dy > 0.12 * pfs:          # chỉ số trên/dưới (10⁵, aᵢ)
                if re.match(r"^\d{1,2}$", txt.strip()) and "".join(out[-2:]).endswith("10"):
                    out.append("^")
            elif x - last["x"] > 0.18 * fs and not (out and out[-1].endswith(" ")) and not txt.startswith(" "):
                out.append(" ")
        out = lines[-1]["parts"]
        if lines[-1]["x"] is None and txt.strip():
            lines[-1]["x"], lines[-1]["fs"] = x, fs
        out.append(txt)
        w = sum(st["font"][2](c) for c in cs) / 1000.0 * st["fs"] * st["a"]
        st["x"] += w
        if txt:
            last["x"], last["y"], last["fs"] = st["x"], y, fs if not (last["fs"] and fs < 0.92 * last["fs"]) else last["fs"]

    def newline_td(tx, ty):
        st["lx"] += tx * st["a"]
        st["ly"] += ty * st["d"]
        st["x"] = st["lx"]

    while True:
        t = lx.token()
        if t is None:
            break
        if t[0] == "op":
            op = t[1]
            num = [v for v in stack if isinstance(v, (int, float))]
            if op == "Tf" and len(stack) >= 2:
                st["font"] = fmap.get(str(stack[-2]), ({}, 1, lambda c: 500))
                if isinstance(stack[-1], (int, float)):
                    st["fs"] = float(stack[-1])
            elif op == "Tm" and len(num) >= 6:
                a_, b_, c_, d_, e_, f_ = num[-6:]
                st["a"], st["d"] = a_ or 1.0, d_ or 1.0
                st["lx"], st["ly"], st["x"] = e_, f_, e_
            elif op in ("Td", "TD") and len(num) >= 2:
                if op == "TD":
                    st["lead"] = -num[-1]
                newline_td(num[-2], num[-1])
            elif op == "TL" and num:
                st["lead"] = num[-1]
            elif op == "T*":
                newline_td(0, -(st["lead"] or st["fs"]))
            elif op == "BT":
                st["a"], st["d"], st["lx"], st["ly"], st["x"] = 1.0, 1.0, 0.0, 0.0, 0.0
            elif op == "Tj" and stack and isinstance(stack[-1], bytes):
                emit(stack[-1])
            elif op in ("'", '"') and stack:
                newline_td(0, -(st["lead"] or st["fs"]))
                if isinstance(stack[-1], bytes):
                    emit(stack[-1])
            elif op == "TJ" and stack and isinstance(stack[-1], list):
                for x in stack[-1]:
                    if isinstance(x, bytes):
                        emit(x)
                    elif isinstance(x, (int, float)):
                        st["x"] -= x / 1000.0 * st["fs"] * st["a"]
            elif op == "BI":     # ảnh nhúng: bỏ qua tới EI
                j = data.find(b"EI", lx.i)
                lx.i = len(data) if j < 0 else j + 2
            stack = []
        elif t[0] == "[":
            arr = []
            while True:
                t2 = lx.token()
                if t2 is None or t2[0] == "]":
                    break
                if t2[0] in ("str", "num"):
                    arr.append(t2[1])
            stack.append(arr)
        elif t[0] in ("num", "str", "name"):
            stack.append(t[1])
        elif t[0] == "<<":       # dict nội tuyến (BDC ...)
            depth = 1
            while depth:
                t2 = lx.token()
                if t2 is None:
                    break
                depth += (t2[0] == "<<") - (t2[0] == ">>")
    # dòng bắt đầu lệch hẳn sang phải (cột OUTPUT của bảng ví dụ) được đánh dấu bằng ký tự tab ở đầu
    xs = [ln["x"] for ln in lines if ln["x"] is not None]
    left = min(xs) if xs else 0
    sizes = sorted(ln.get("fs", 12) for ln in lines if ln["x"] is not None) or [12]
    body_fs = sizes[len(sizes) // 2]
    res_lines = []
    for ln in lines:
        t = re.sub(r"[ \t]+", " ", "".join(ln["parts"])).strip()
        if not t:
            continue
        shift = ln["x"] is not None and abs(ln["x"] - left) > 4 * body_fs
        res_lines.append(("\t" if shift else "") + t)
    return "\n".join(res_lines)


def pdf_text_builtin(data):
    pdf = PDF(data)
    pages = []
    for page, res in pdf.pages():
        try:
            pages.append(_page_text(pdf, page, res))
        except Exception:
            pages.append("")
    return "\n\n".join(p for p in pages if p)


# ================================================================== giao diện chung

def _quality(txt):
    """Tỉ lệ ký tự 'đọc được' — để phát hiện chữ rác (font không có bảng ToUnicode)."""
    if not txt:
        return 0.0
    good = sum(1 for c in txt if c.isalnum() or c in " \n.,;:()[]{}+-*/=<>≤≥!?%'\"_|^·…–—")
    return good / len(txt)


def pdf_text(data):
    """Trả về (văn bản, tên công cụ đã dùng)."""
    tries = []
    exe = shutil.which("pdftotext")
    if exe:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "de.pdf")
            with open(p, "wb") as f:
                f.write(data)
            try:
                r = subprocess.run([exe, "-enc", "UTF-8", p, "-"], capture_output=True, timeout=60)
                tries.append((r.stdout.decode("utf-8", "replace"), "pdftotext"))
            except Exception:
                pass
    try:
        import io
        import pypdf  # type: ignore
        rd = pypdf.PdfReader(io.BytesIO(data))
        tries.append(("\n\n".join((pg.extract_text() or "") for pg in rd.pages), "pypdf"))
    except Exception:
        pass
    try:
        tries.append((pdf_text_builtin(data), "bộ đọc PDF có sẵn"))
    except Exception:
        pass
    tries = [(t.replace("\x0c", "\n"), n) for t, n in tries if t and len(t.strip()) > 20]
    tries.sort(key=lambda x: x[1] != "bộ đọc PDF có sẵn")     # ưu tiên bộ đọc có sẵn (giữ đúng bảng ví dụ)
    if not tries:
        raise ExtractError("PDF không có lớp chữ (có thể là bản scan). Hãy bật AI, cài tesseract, hoặc dán nội dung đề vào ô văn bản.")
    best = next((t for t in tries if _quality(t[0]) > 0.85), tries[0])
    if _quality(best[0]) < 0.6:
        raise ExtractError("Chữ đọc từ PDF bị lỗi phông (không giải mã được). Hãy dùng AI hoặc dán nội dung đề vào ô văn bản.")
    return best


def image_text(data, ext=".png"):
    exe = shutil.which("tesseract")
    if not exe:
        for c in (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
            if os.path.isfile(c):
                exe = c
                break
    if not exe:
        raise ExtractError("Đọc chữ từ ẢNH cần AI (Claude) hoặc phần mềm tesseract. Bạn cũng có thể gõ/dán nội dung đề vào ô văn bản.")
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "anh" + ext)
        with open(p, "wb") as f:
            f.write(data)
        for lang in ("vie+eng", "eng"):
            try:
                r = subprocess.run([exe, p, "stdout", "-l", lang], capture_output=True, timeout=120)
            except Exception as e:
                raise ExtractError(f"tesseract lỗi: {e}")
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.decode("utf-8", "replace"), "tesseract (" + lang + ")"
    raise ExtractError("tesseract không đọc được chữ trong ảnh.")
