/* Mô phỏng chủ đề: cây Fenwick (BIT) */
(function () {
  "use strict";
  const { parseNums } = window.SimUtil;

  window.SIMS.fenwick = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: Fenwick — cập nhật đi lên, hỏi tổng đi xuống",
    inputs: [
      { id: "a", label: "Dãy ban đầu a[1..n] (tối đa 12 số)", value: "3 1 4 1 5 9 2 6" },
      { id: "ops", label: "Thao tác: \"+ i v\" (a[i] += v) hoặc \"? l r\" (tổng), cách nhau dấu phẩy", value: "? 1 8, ? 3 6, + 5 10, ? 3 6, ? 7 7" },
    ],
    code: [
      "void update(int i, long long v) {",
      "    for (; i <= n; i += i & -i) bit[i] += v;",
      "}",
      "long long query(int i) {",
      "    long long s = 0;",
      "    for (; i > 0; i -= i & -i) s += bit[i];",
      "    return s;",
      "}",
      "// tổng [l, r] = query(r) - query(l - 1)",
    ],
    build(v) {
      const a = parseNums(v.a, { max: 12, lo: -99, hi: 99 });
      const n = a.length;
      const ops = v.ops.split(/[,;\n]+/).map((x) => x.trim()).filter(Boolean).map((t) => {
        const m = t.match(/^([+?])\s*(-?\d+)\s+(-?\d+)$/);
        if (!m) throw new Error(`không hiểu "${t}"`);
        const x = +m[2], y = +m[3];
        if (m[1] === "+" && (x < 1 || x > n)) throw new Error(`vị trí ${x} ngoài [1, ${n}]`);
        if (m[1] === "?" && (x < 1 || y > n || x > y)) throw new Error(`đoạn [${x}, ${y}] không hợp lệ`);
        return { t: m[1], x, y };
      });
      if (ops.length > 8) throw new Error("tối đa 8 thao tác");
      const bit = new Array(n + 1).fill(0);
      const arr = a.slice();
      const F = [];
      const lowbit = (i) => i & -i;
      const range = (i) => `[${i - lowbit(i) + 1},${i}]`;
      const view = (marks = {}, amarks = {}) => [
        { name: "a", values: arr, marks: amarks, base: 1 },
        { name: "bit", values: bit.slice(1), marks, base: 1, tags: Object.fromEntries(bit.slice(1).map((_, k) => [k, range(k + 1)])) },
      ];
      const update = (i, val, silent) => {
        const path = [];
        for (; i <= n; i += lowbit(i)) {
          bit[i] += val; path.push(i);
          if (!silent) F.push({ line: 2, vars: { i, "i & -i": lowbit(i), v: val }, arrays: view(Object.fromEntries(path.map((p) => [p - 1, p === i ? "cur" : "done"]))), msg: `bit[${i}] quản lý đoạn ${range(i)} chứa vị trí cần sửa → cộng ${val}. Nhảy i += ${lowbit(i)}.` });
        }
        return path;
      };
      const query = (i, label) => {
        let s = 0;
        const path = [];
        const i0 = i;
        for (; i > 0; i -= lowbit(i)) {
          s += bit[i]; path.push(i);
          F.push({ line: 6, vars: { i, "i & -i": lowbit(i), s }, arrays: view(Object.fromEntries(path.map((p) => [p - 1, p === i ? "cur" : "pur"]))), msg: `${label}: cộng bit[${i}] (đoạn ${range(i)}) → s = ${s}. Nhảy i -= ${lowbit(i)}.` });
        }
        F.push({ line: 7, vars: { [`query(${i0})`]: s, "số ô đã chạm": path.length }, arrays: view(Object.fromEntries(path.map((p) => [p - 1, "pur"]))), msg: `${label} = ${s}, chỉ chạm ${path.length} ô (≈ log₂ n).` });
        return s;
      };
      for (let i = 1; i <= n; i++) update(i, a[i - 1], true);
      F.push({ line: 1, vars: { n }, arrays: view(), msg: "Đã nạp dãy ban đầu (update từng phần tử). Nhãn trên mỗi ô bit cho biết đoạn mà ô đó quản lý." });
      for (const op of ops) {
        if (op.t === "+") {
          F.push({ line: 1, vars: { i: op.x, v: op.y }, arrays: view({}, { [op.x - 1]: "cur" }), msg: `update(${op.x}, ${op.y}): a[${op.x}] += ${op.y}. Đi LÊN qua các ô có đoạn chứa ${op.x}.` });
          arr[op.x - 1] += op.y;
          const p = update(op.x, op.y);
          F.push({ line: 3, vars: { "số ô đã sửa": p.length }, arrays: view(Object.fromEntries(p.map((q) => [q - 1, "done"])), { [op.x - 1]: "done" }), msg: `Xong: chỉ sửa ${p.length} ô bit: ${p.join(", ")}.` });
        } else {
          const amarks = {};
          for (let k = op.x; k <= op.y; k++) amarks[k - 1] = "range";
          F.push({ line: 9, vars: { l: op.x, r: op.y }, arrays: view({}, amarks), msg: `Tổng [${op.x}, ${op.y}] = query(${op.y}) − query(${op.x - 1}).` });
          const R = query(op.y, `query(${op.y})`);
          const L = op.x > 1 ? query(op.x - 1, `query(${op.x - 1})`) : 0;
          F.push({ line: 9, vars: { [`query(${op.y})`]: R, [`query(${op.x - 1})`]: L, "tổng": R - L }, arrays: view({}, amarks), msg: `Tổng đoạn [${op.x}, ${op.y}] = ${R} − ${L} = <b>${R - L}</b>.` });
        }
      }
      return F;
    },
  });
})();
