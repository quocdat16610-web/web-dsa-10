/* Mô phỏng chủ đề: Dijkstra (đồ thị có trọng số) */
(function () {
  "use strict";

  /** Vẽ đồ thị: các đỉnh trên một vòng tròn, cạnh có nhãn trọng số. Màu dùng biến CSS nên hợp cả nền sáng/tối. */
  function graphSVG(n, E, st) {
    const W = 360, R = 130, cx = W / 2, cy = 160;
    const pos = (i) => [cx + R * Math.cos((2 * Math.PI * (i - 1)) / n - Math.PI / 2), cy + R * Math.sin((2 * Math.PI * (i - 1)) / n - Math.PI / 2)];
    let s = `<svg viewBox="0 0 ${W} 320" style="width:100%;max-width:420px;display:block" role="img" aria-label="Đồ thị">`;
    E.forEach((e, k) => {
      const [x1, y1] = pos(e.u), [x2, y2] = pos(e.v);
      const on = st.edge === k, tree = st.tree && st.tree.has(k);
      s += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${on ? "var(--warn)" : tree ? "var(--ok)" : "var(--border)"}" stroke-width="${on || tree ? 4 : 2}"/>`;
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      s += `<rect x="${mx - 11}" y="${my - 10}" width="22" height="18" rx="4" fill="var(--surface)" stroke="var(--border)"/><text x="${mx}" y="${my + 4}" font-size="12" text-anchor="middle" fill="var(--text)">${e.w}</text>`;
    });
    for (let i = 1; i <= n; i++) {
      const [x, y] = pos(i);
      const fill = st.cur === i ? "var(--warn-soft)" : st.done.has(i) ? "var(--ok-soft)" : st.dist[i] < Infinity ? "var(--accent-soft)" : "var(--surface-2)";
      const stroke = st.cur === i ? "var(--warn)" : st.done.has(i) ? "var(--ok)" : st.dist[i] < Infinity ? "var(--accent)" : "var(--border)";
      s += `<circle cx="${x}" cy="${y}" r="19" fill="${fill}" stroke="${stroke}" stroke-width="2.5"/><text x="${x}" y="${y + 5}" font-size="14" font-weight="700" text-anchor="middle" fill="var(--text)">${i}</text>`;
      s += `<text x="${x}" y="${y - 25}" font-size="12" text-anchor="middle" fill="var(--text-2)">${st.dist[i] === Infinity ? "∞" : st.dist[i]}</text>`;
    }
    return s + "</svg>";
  }

  window.SIMS.dijkstra = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: Dijkstra với hàng đợi ưu tiên",
    inputs: [
      { id: "n", label: "Số đỉnh n (≤ 8)", value: "6", width: "60px" },
      { id: "s", label: "Nguồn", value: "1", width: "50px" },
      { id: "e", label: "Cạnh hai chiều \"u v w\" mỗi dòng (w ≥ 0)", type: "textarea", rows: 4, value: "1 2 7\n1 3 2\n3 2 3\n2 4 1\n3 5 8\n4 5 2\n4 6 6\n5 6 1" },
    ],
    code: [
      "dist[s] = 0; pq.push({0, s});",
      "while (!pq.empty()) {",
      "    auto [d, u] = pq.top(); pq.pop();",
      "    if (d > dist[u]) continue;     // bản ghi cũ",
      "    for (auto [v, w] : adj[u])",
      "        if (dist[u] + w < dist[v]) {",
      "            dist[v] = dist[u] + w;",
      "            pq.push({dist[v], v});",
      "        }",
      "}",
    ],
    render(f) { return f.html; },
    build(v) {
      const n = Number(v.n), s = Number(v.s);
      if (!Number.isInteger(n) || n < 2 || n > 8) throw new Error("n từ 2 đến 8");
      if (!Number.isInteger(s) || s < 1 || s > n) throw new Error("nguồn phải trong [1, n]");
      const E = v.e.trim().split("\n").filter((l) => l.trim()).map((l) => {
        const x = l.trim().split(/\s+/).map(Number);
        if (x.length !== 3 || x.some((y) => !Number.isInteger(y)) || x[0] < 1 || x[1] < 1 || x[0] > n || x[1] > n || x[2] < 0 || x[2] > 99) throw new Error(`dòng "${l}" không hợp lệ (w trong [0, 99])`);
        return { u: x[0], v: x[1], w: x[2] };
      });
      if (E.length > 16) throw new Error("tối đa 16 cạnh");
      const adj = Array.from({ length: n + 1 }, () => []);
      E.forEach((e, k) => { adj[e.u].push([e.v, e.w, k]); adj[e.v].push([e.u, e.w, k]); });
      const dist = new Array(n + 1).fill(Infinity);
      const trace = new Array(n + 1).fill(-1);
      const done = new Set();
      const pq = [];
      const F = [];
      const pqText = () => pq.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]).map((p) => `(${p[0]}, ${p[1]})`).join(" ");
      const frame = (line, msg, extra = {}) => {
        const tree = new Set(trace.filter((k) => k >= 0));
        F.push({
          line, msg, vars: Object.assign({ "pq (nhỏ trước)": pqText() || "(rỗng)" }, extra.vars || {}),
          html: graphSVG(n, E, { dist, done, cur: extra.cur, edge: extra.edge, tree }) +
            `<div class="small muted">Số trên mỗi đỉnh = dist hiện tại. Vàng = đang xét · xanh lá = đã chốt · cạnh xanh = cạnh tạo đường đi ngắn nhất.</div>`,
        });
      };
      dist[s] = 0; pq.push([0, s]);
      frame(1, `dist[${s}] = 0, các đỉnh khác ∞. Đẩy (0, ${s}) vào hàng đợi ưu tiên.`);
      while (pq.length) {
        pq.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        const [d, u] = pq.shift();
        if (d > dist[u]) { frame(4, `Lấy (${d}, ${u}) nhưng dist[${u}] = ${dist[u]} nhỏ hơn → bản ghi cũ, bỏ qua.`, { cur: u, vars: { d, u } }); continue; }
        done.add(u);
        frame(3, `Lấy đỉnh gần nhất: u = ${u} với d = ${d}. Đây là khoảng cách <b>chắc chắn ngắn nhất</b> tới ${u} → chốt.`, { cur: u, vars: { d, u } });
        for (const [w2, w, k] of adj[u]) {
          if (dist[u] + w < dist[w2]) {
            const old = dist[w2];
            dist[w2] = dist[u] + w; trace[w2] = k; pq.push([dist[w2], w2]);
            frame(7, `Nới lỏng cạnh ${u}–${w2} (w = ${w}): ${dist[u]} + ${w} = ${dist[w2]} &lt; ${old === Infinity ? "∞" : old} → cập nhật dist[${w2}].`, { cur: u, edge: k, vars: { u, v: w2, w } });
          } else if (!done.has(w2)) {
            frame(6, `Cạnh ${u}–${w2}: ${dist[u]} + ${w} = ${dist[u] + w} không nhỏ hơn dist[${w2}] = ${dist[w2]} → giữ nguyên.`, { cur: u, edge: k, vars: { u, v: w2, w } });
          }
        }
      }
      frame(10, "Hàng đợi rỗng: dist[v] là đường ngắn nhất từ nguồn tới mọi đỉnh (∞ = không tới được).");
      return F;
    },
  });

  window.SIMS.gridcost = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: lưới có chi phí — vì sao BFS sai, Dijkstra đúng",
    inputs: [
      { id: "g", label: "Chi phí đi vào mỗi ô (1–9), tối đa 6×7", type: "textarea", rows: 4, value: "1 1 1 1 1\n9 9 9 9 1\n1 1 1 9 1\n1 9 1 1 1" },
    ],
    code: [
      "dist[0][0] = 0; pq.push({0, 0, 0});",
      "while (!pq.empty()) {",
      "    lấy ô (x, y) có dist nhỏ nhất;",
      "    for (4 ô kề (nx, ny))",
      "        if (dist[x][y] + c[nx][ny] < dist[nx][ny])",
      "            cập nhật & push;",
      "}",
    ],
    build(v) {
      const G = v.g.trim().split("\n").map((r) => r.trim().split(/\s+/).map(Number));
      const n = G.length, m = G[0].length;
      if (n < 1 || n > 6 || m < 1 || m > 7 || G.some((r) => r.length !== m || r.some((x) => !Number.isInteger(x) || x < 1 || x > 9))) throw new Error("lưới tối đa 6×7, mỗi ô là số 1–9, các hàng cùng độ dài");
      const dist = G.map((r) => r.map(() => Infinity));
      const done = G.map((r) => r.map(() => false));
      const pq = [[0, 0, 0]];
      dist[0][0] = 0;
      const F = [];
      const view = (cx, cy) => {
        const cells = G.map((r, i) => r.map((c, j) => (dist[i][j] === Infinity ? `(${c})` : `${dist[i][j]}`)));
        const marks = {};
        G.forEach((r, i) => r.forEach((c, j) => { marks[i + "," + j] = done[i][j] ? "done" : dist[i][j] < Infinity ? "range" : c >= 5 ? "bad" : "dim"; }));
        if (cx !== undefined) marks[cx + "," + cy] = "cur";
        return [{ name: "dist (ngoặc = chi phí ô, chưa tới)", cells, marks }];
      };
      F.push({ line: 1, vars: {}, grids: view(0, 0), msg: "Đi từ góc trên trái tới góc dưới phải. Chi phí đường đi = tổng chi phí các ô đi vào. Ô đỏ nhạt là ô đắt." });
      const dx = [-1, 1, 0, 0], dy = [0, 0, -1, 1];
      while (pq.length) {
        pq.sort((a, b) => a[0] - b[0]);
        const [d, x, y] = pq.shift();
        if (done[x][y]) continue;
        done[x][y] = true;
        F.push({ line: 3, vars: { "ô": `(${x},${y})`, dist: d }, grids: view(x, y), msg: `Chốt ô (${x}, ${y}) với chi phí ${d}.` });
        for (let k = 0; k < 4; k++) {
          const nx = x + dx[k], ny = y + dy[k];
          if (nx < 0 || ny < 0 || nx >= n || ny >= m || done[nx][ny]) continue;
          if (d + G[nx][ny] < dist[nx][ny]) { dist[nx][ny] = d + G[nx][ny]; pq.push([dist[nx][ny], nx, ny]); }
        }
      }
      // BFS (số bước ít nhất) để so sánh
      const steps = (n - 1) + (m - 1);
      F.push({ line: 7, vars: { "chi phí Dijkstra": dist[n - 1][m - 1], "BFS: số bước ít nhất": steps }, grids: view(), msg: `Đường rẻ nhất tốn <b>${dist[n - 1][m - 1]}</b>. BFS chỉ tìm đường <b>ít bước</b> nhất (${steps} bước) — đường đó có thể đi qua ô đắt, nên BFS không dùng được khi các bước có chi phí khác nhau.` });
      return F;
    },
  });
})();
