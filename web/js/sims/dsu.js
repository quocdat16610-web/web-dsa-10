/* Mô phỏng chủ đề: DSU (Union-Find) và Kruskal */
(function () {
  "use strict";
  const { esc } = window.HSG;

  function groupsHTML(parent, sz, hl) {
    const n = parent.length - 1;
    const root = (x) => { while (parent[x] !== x) x = parent[x]; return x; };
    const g = {};
    for (let i = 1; i <= n; i++) (g[root(i)] = g[root(i)] || []).push(i);
    return `<div class="small" style="margin-top:6px">Các nhóm hiện tại (★ = gốc / đại diện):</div><div class="row" style="gap:8px;margin-top:4px">` +
      Object.entries(g).map(([r, mem]) => `<span class="badge ${hl && hl.includes(+r) ? "warn" : ""}" style="font-family:var(--mono)">{ ${mem.map((x) => (x === +r ? "★" + x : x)).join(", ")} }</span>`).join("") + "</div>";
  }

  function parseOps(text, n) {
    const ops = [];
    for (const raw of text.split(/[\n,;]+/)) {
      const t = raw.trim();
      if (!t) continue;
      const m = t.match(/^(\?)?\s*(\d+)\s+(\d+)$/);
      if (!m) throw new Error(`không hiểu thao tác "${t}" (viết "u v" để nối, "? u v" để hỏi)`);
      const u = +m[2], v = +m[3];
      if (u < 1 || v < 1 || u > n || v > n) throw new Error(`đỉnh phải trong [1, ${n}]`);
      ops.push({ ask: !!m[1], u, v });
    }
    if (ops.length > 14) throw new Error("tối đa 14 thao tác");
    return ops;
  }

  window.SIMS.dsu = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: DSU với nén đường đi + gộp theo kích thước",
    inputs: [
      { id: "n", label: "Số phần tử n (≤ 10)", value: "8", width: "60px" },
      { id: "ops", label: "Thao tác (\"u v\" = nối, \"? u v\" = hỏi), cách nhau dấu phẩy", value: "1 2, 3 4, 2 4, ? 1 3, 5 6, 7 8, 6 8, 4 8, ? 1 7, ? 2 5" },
    ],
    code: [
      "int find(int x) {",
      "    while (parent[x] != x) {",
      "        parent[x] = parent[parent[x]];  // nén đường đi",
      "        x = parent[x];",
      "    }",
      "    return x;",
      "}",
      "void unite(int a, int b) {",
      "    a = find(a); b = find(b);",
      "    if (a == b) return;",
      "    if (sz[a] < sz[b]) swap(a, b);",
      "    parent[b] = a; sz[a] += sz[b];",
      "}",
    ],
    build(v) {
      const n = Number(v.n);
      if (!Number.isInteger(n) || n < 2 || n > 10) throw new Error("n từ 2 đến 10");
      const ops = parseOps(v.ops, n);
      const parent = Array.from({ length: n + 1 }, (_, i) => i);
      const sz = new Array(n + 1).fill(1);
      const F = [];
      const arrs = (marks = {}) => [
        { name: "parent", values: parent.slice(1), marks, base: 1 },
        { name: "sz (chỉ có nghĩa ở gốc)", values: sz.slice(1).map((s, i) => (parent[i + 1] === i + 1 ? s : "")), base: 1 },
      ];
      const find = (x, label) => {
        const path = [x];
        while (parent[x] !== x) {
          const old = parent[x];
          parent[x] = parent[parent[x]];
          F.push({ line: 3, vars: { x, "parent cũ": old, "parent mới": parent[x] }, arrays: arrs({ [x - 1]: "cur", [old - 1]: "pur" }), html: groupsHTML(parent, sz), msg: `${label}: đang ở ${x}. Nén đường: nối ${x} lên ông của nó (${parent[x]}).` });
          x = parent[x];
          path.push(x);
        }
        F.push({ line: 6, vars: { [`find → gốc`]: x }, arrays: arrs({ [x - 1]: "done" }), html: groupsHTML(parent, sz, [x]), msg: `${label}: gốc (đại diện) là ${x}. Đường đi: ${path.join(" → ")}.` });
        return x;
      };
      F.push({ line: 1, vars: { n }, arrays: arrs(), html: groupsHTML(parent, sz), msg: "Ban đầu mỗi phần tử là một nhóm riêng: parent[i] = i." });
      for (const op of ops) {
        if (op.ask) {
          const a = find(op.u, `find(${op.u})`), b = find(op.v, `find(${op.v})`);
          F.push({ line: 6, vars: { u: op.u, v: op.v, "gốc u": a, "gốc v": b }, arrays: arrs({ [a - 1]: a === b ? "done" : "bad", [b - 1]: a === b ? "done" : "bad" }), html: groupsHTML(parent, sz, [a, b]), msg: `Hỏi ${op.u} và ${op.v}: ${a === b ? "cùng gốc → <b>CÙNG nhóm</b>" : "khác gốc → <b>KHÁC nhóm</b>"}.` });
          continue;
        }
        let a = find(op.u, `unite(${op.u}, ${op.v}) — find(${op.u})`), b = find(op.v, `unite(${op.u}, ${op.v}) — find(${op.v})`);
        if (a === b) {
          F.push({ line: 10, vars: { a, b }, arrays: arrs({ [a - 1]: "done" }), html: groupsHTML(parent, sz, [a]), msg: `${op.u} và ${op.v} đã cùng nhóm, không làm gì.` });
          continue;
        }
        if (sz[a] < sz[b]) [a, b] = [b, a];
        parent[b] = a; sz[a] += sz[b];
        F.push({ line: 12, vars: { "gốc lớn": a, "gốc nhỏ": b, [`sz[${a}]`]: sz[a] }, arrays: arrs({ [a - 1]: "done", [b - 1]: "cur" }), html: groupsHTML(parent, sz, [a]), msg: `Gộp: gốc nhóm nhỏ hơn (${b}) làm con của gốc nhóm lớn (${a}) để cây không bị cao.` });
      }
      return F;
    },
  });

  window.SIMS.kruskal = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: Kruskal — cây khung nhỏ nhất bằng DSU",
    inputs: [
      { id: "n", label: "Số đỉnh n (≤ 8)", value: "6", width: "60px" },
      { id: "e", label: "Cạnh \"u v w\" mỗi dòng", type: "textarea", rows: 4, value: "1 2 4\n1 3 1\n2 3 2\n2 4 5\n3 5 8\n4 5 3\n4 6 6\n5 6 7" },
    ],
    code: [
      "sort(edges) theo w tăng dần;",
      "for (auto [w, u, v] : edges)",
      "    if (find(u) != find(v)) {",
      "        unite(u, v);",
      "        total += w;      // nhận cạnh",
      "    }                    // ngược lại: bỏ (tạo chu trình)",
    ],
    build(v) {
      const n = Number(v.n);
      if (!Number.isInteger(n) || n < 2 || n > 8) throw new Error("n từ 2 đến 8");
      const E = v.e.trim().split("\n").filter((l) => l.trim()).map((l) => {
        const x = l.trim().split(/\s+/).map(Number);
        if (x.length !== 3 || x.some((y) => !Number.isInteger(y)) || x[0] < 1 || x[1] < 1 || x[0] > n || x[1] > n) throw new Error(`dòng "${l}" không hợp lệ`);
        return { u: x[0], v: x[1], w: x[2] };
      });
      if (E.length > 14) throw new Error("tối đa 14 cạnh");
      E.sort((a, b) => a.w - b.w);
      const parent = Array.from({ length: n + 1 }, (_, i) => i);
      const find = (x) => { while (parent[x] !== x) x = parent[x] = parent[parent[x]]; return x; };
      const status = E.map(() => "");
      let total = 0;
      const F = [];
      const arr = (cur) => [{ name: "cạnh đã sort (u-v:w)", values: E.map((e) => `${e.u}-${e.v}:${e.w}`), marks: Object.fromEntries(E.map((_, k) => [k, k === cur ? "cur" : status[k] === "ok" ? "done" : status[k] === "skip" ? "bad" : "dim"])) },
        { name: "parent", values: parent.slice(1), base: 1 }];
      F.push({ line: 1, vars: { total }, arrays: arr(-1), html: groupsHTML(parent, []), msg: "Sắp cạnh theo trọng số tăng dần. Tham lam: luôn thử cạnh rẻ nhất trước." });
      E.forEach((e, k) => {
        const a = find(e.u), b = find(e.v);
        if (a !== b) {
          parent[b] = a; total += e.w; status[k] = "ok";
          F.push({ line: 5, vars: { u: e.u, v: e.v, w: e.w, total }, arrays: arr(k), html: groupsHTML(parent, [], [a]), msg: `${e.u} và ${e.v} ở hai nhóm khác nhau → <b>nhận</b> cạnh, gộp nhóm. Tổng = ${total}.` });
        } else {
          status[k] = "skip";
          F.push({ line: 6, vars: { u: e.u, v: e.v, w: e.w, total }, arrays: arr(k), html: groupsHTML(parent, [], [a]), msg: `${e.u} và ${e.v} đã cùng nhóm → thêm cạnh sẽ tạo <b>chu trình</b>, bỏ qua.` });
        }
      });
      const roots = new Set(Array.from({ length: n }, (_, i) => find(i + 1)));
      F.push({ line: 6, vars: { total, "số cạnh nhận": status.filter((s) => s === "ok").length }, arrays: arr(-1), html: groupsHTML(parent, []), msg: roots.size === 1 ? `Xong: cây khung nhỏ nhất có tổng trọng số <b>${total}</b> (n − 1 = ${n - 1} cạnh).` : `Đồ thị không liên thông (${roots.size} nhóm) nên không có cây khung.` });
      return F;
    },
  });
})();
