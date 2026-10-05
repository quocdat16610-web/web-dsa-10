/* ============================================================
   Khung "Phân tích & gợi ý" dưới đề bài (chế độ luyện tập, không hiện khi thi thử):
     1. Dấu hiệu nhận biết (trích nguyên văn từ đề) → thuật toán gợi ý
     2. Thuật toán & lý do chọn, độ phức tạp, các hướng khác và vì sao không dùng
     3. Gợi ý theo 3 cấp + lỗi hay gặp
     4. Gợi ý code
     5. Mô phỏng lời giải: chạy LỜI GIẢI CHUẨN từng dòng trên ví dụ của đề, biết đang ở [BƯỚC] nào,
        xem biến / mảng / output thay đổi ra sao
     6. Kiến thức liên quan (link sang chủ đề)
   ============================================================ */
(function () {
  "use strict";
  const H = window.HSG;
  const { esc } = H;

  const TABS = [
    ["signs", "🔎 Dấu hiệu nhận biết"],
    ["algo", "🧠 Thuật toán & lý do"],
    ["hints", "💡 Gợi ý từng cấp"],
    ["code", "🧩 Gợi ý code"],
    ["sim", "▶ Mô phỏng lời giải"],
    ["know", "📚 Kiến thức liên quan"],
  ];

  function render(host, p, samples) {
    host.innerHTML = `<section class="card an-box" style="margin-top:20px">
      <div class="row" style="margin-bottom:6px"><h2 style="margin:0;font-size:19px">Phân tích & gợi ý</h2><span class="an-src"></span><span class="grow"></span>
        <span class="small muted">Hãy tự nghĩ ít nhất 10 phút rồi mới mở từng tab.</span></div>
      <div class="tabs an-tabs">${TABS.map(([k, t]) => `<button data-an="${k}">${t}</button>`).join("")}</div>
      <div class="an-pane"><div class="empty small">Chọn một tab ở trên. Nên đi theo thứ tự từ trái sang phải: nhận dấu hiệu → tự đoán thuật toán → mới xem lý do và gợi ý.</div></div>
    </section>`;
    const pane = host.querySelector(".an-pane");
    let data = null, sim = null;
    const load = async () => {
      if (data) return data;
      data = await H.api("/api/analysis/" + encodeURIComponent(p.id));
      const src = host.querySelector(".an-src");
      src.innerHTML = data.source === "ai" ? '<span class="badge pur" title="Do AI soạn khi tạo đề">AI soạn</span>'
        : '<span class="badge" title="Phân tích tự động từ từ khóa và giới hạn trong đề">tự động</span>';
      const v = data.verified;
      if (v && v.mode === "ai") src.innerHTML += ` <span class="badge ${v.brute_mismatch ? "warn" : "ok"}" title="${esc((v.notes || []).join(" "))}">lời giải đã kiểm tra: khớp ví dụ${v.brute_checked ? ` + ${v.brute_checked} test với lời giải trâu` : ""} · ${v.tests} test</span>`;
      if (v && v.mode === "offline") src.innerHTML += ` <span class="badge warn" title="${esc(v.note || "")}">chấm trên test ví dụ</span>`;
      return data;
    };
    host.querySelector(".an-tabs").addEventListener("click", async (e) => {
      const b = e.target.closest("[data-an]");
      if (!b) return;
      host.querySelectorAll("[data-an]").forEach((x) => x.classList.toggle("on", x === b));
      pane.innerHTML = '<div class="empty"><span class="spinner"></span></div>';
      let d;
      try { d = await load(); } catch (err) { pane.innerHTML = `<div class="banner">Không tải được phân tích: ${esc(err.message)}</div>`; return; }
      const k = b.dataset.an;
      if (k === "signs") pane.innerHTML = signsHTML(d);
      if (k === "algo") pane.innerHTML = algoHTML(d);
      if (k === "hints") { pane.innerHTML = hintsHTML(d); wireHints(pane); }
      if (k === "code") { pane.innerHTML = codeHTML(d); H.wireCopy(pane); }
      if (k === "know") pane.innerHTML = knowHTML(d);
      if (k === "sim") {
        if (!d.has_solution) { pane.innerHTML = '<div class="empty">Bài này chưa có lời giải chuẩn (đề tải lên không dùng AI), nên chưa mô phỏng được lời giải.<br>Bạn vẫn có thể mô phỏng <b>code của chính mình</b> ở tab <b>Gỡ lỗi</b> bên phải.</div>'; return; }
        pane.innerHTML = "";
        sim = new SolutionSim(pane, p, samples);
      }
    });
  }

  function signsHTML(d) {
    const s = d.signs || [];
    if (!s.length) return '<div class="empty">Chưa nhận ra dấu hiệu đặc trưng nào. Hãy bắt đầu từ giới hạn n (tab Thuật toán).</div>';
    return `<p class="small muted" style="margin-top:0">Những chi tiết trong đề "tố cáo" thuật toán. Đọc từng dấu hiệu và <b>tự đoán thuật toán trước</b> khi bấm "Hiện thuật toán".</p>` +
      s.map((x, i) => `<div class="sign-card">
        <div class="sign-n">${i + 1}</div>
        <div class="grow"><b>${esc(x.sign)}</b>
          ${x.quote ? `<div class="sign-quote">“${esc(x.quote)}”</div>` : ""}
          <details class="small"><summary>Hiện thuật toán gợi ý</summary>→ <b>${esc(x.algo || "")}</b></details></div></div>`).join("");
  }

  function algoHTML(d) {
    const a = d.algorithm || {};
    const lim = d.limits || {};
    let h = `<div class="algo-card"><div class="row"><span class="badge acc">Thuật toán chính</span><b style="font-size:17px">${esc(a.name || "?")}</b><span class="grow"></span>${a.complexity ? `<span class="badge ok">${esc(a.complexity)}</span>` : ""}</div>
      <div class="lbl">Vì sao chọn cách này?</div><p>${esc(a.reason || "")}</p>
      ${lim.why ? `<div class="lbl">Đọc giới hạn</div><p>${esc((lim.found || []).join(", "))}${lim.found && lim.found.length ? " → " : ""}${esc(lim.why)}</p>` : ""}</div>`;
    const alt = d.alternatives || [];
    if (alt.length) h += `<h4 style="margin:14px 0 6px">Các hướng khác</h4><table class="tbl"><tr><th>Hướng</th><th>Đánh giá</th></tr>${alt.map((x) => `<tr><td><b>${esc(x.name)}</b></td><td>${esc(x.why)}</td></tr>`).join("")}</table>`;
    const f = d.flags || {};
    const fl = [f.ll && "cần long long", f.neg && "có số âm", f.mod && "in theo modulo", f.big_input && "input lớn → đọc nhanh", f.big_value && "giá trị rất lớn"].filter(Boolean);
    if (fl.length) h += `<p class="small" style="margin-top:10px">Lưu ý kỹ thuật: ${fl.map((x) => `<span class="badge warn">${x}</span>`).join(" ")}</p>`;
    return h;
  }

  function hintsHTML(d) {
    const hs = d.hints || [];
    return `<p class="small muted" style="margin-top:0">Mở lần lượt từng gợi ý; mỗi gợi ý tiết lộ nhiều hơn gợi ý trước.</p>
      ${hs.map((x, i) => `<div class="hint-lv" data-lv="${i}" ${i ? "hidden" : ""}><button class="btn sm" data-show="${i}">Gợi ý ${i + 1}${i === hs.length - 1 ? " (gần lời giải)" : ""}</button><div class="hint-body" hidden>${esc(x)}</div></div>`).join("")}
      ${(d.pitfalls || []).length ? `<h4 style="margin:16px 0 6px">⚠️ Lỗi hay gặp ở bài này</h4><ul class="pit">${d.pitfalls.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}`;
  }
  function wireHints(pane) {
    pane.addEventListener("click", (e) => {
      const b = e.target.closest("[data-show]");
      if (!b) return;
      const box = b.parentElement;
      box.querySelector(".hint-body").hidden = false;
      b.disabled = true;
      const nx = pane.querySelector(`[data-lv="${+b.dataset.show + 1}"]`);
      if (nx) nx.hidden = false;
    });
  }

  let cbn = 0;
  function codeHTML(d) {
    const c = d.code_hint;
    if (!c || !c.code) return '<div class="empty">Chưa có gợi ý code cho bài này.</div>';
    const id = "anc" + (++cbn);
    return `<div class="lbl" style="margin-top:0">${esc(c.title || "Đoạn code ý chính")}</div>
      <div class="codebox"><div class="codebox-h"><span>C++</span><button class="btn sm ghost" data-copy="${id}">Sao chép</button></div><pre id="${id}">${H.highlight(c.code)}</pre></div>
      ${c.why ? `<div class="lbl">Vì sao viết như vậy</div><p>${esc(c.why)}</p>` : ""}
      <p class="small muted">Muốn code cùng từng bước? Mở tab <b>Từng bước</b> ở khung bên phải. Khi gõ code, tab <b>Gợi ý code</b> sẽ gạch chân lỗi hay gặp.</p>`;
  }

  function knowHTML(d) {
    const ks = d.knowledge || [];
    return `<p class="small muted" style="margin-top:0">Ôn lại lý thuyết và mô phỏng tương tác của các chủ đề này:</p>
      <div class="prob-list">${ks.map((k) => `<a class="prob-item" href="topic.html?id=${k.id}"><b>📘</b><span>${esc(k.title)}</span></a>`).join("")}
      <a class="prob-item" href="topic.html?id=recognize"><b>🔎</b><span>Bảng nhận diện dạng bài (dấu hiệu → thuật toán)</span></a></div>`;
  }

  // ------------------------------------------------------------------ mô phỏng lời giải chuẩn
  class SolutionSim {
    constructor(host, p, samples) {
      this.p = p;
      this.samples = samples || [];
      host.innerHTML = `
        <p class="small muted" style="margin-top:0">Máy chạy <b>lời giải chuẩn</b> trên ví dụ của đề và ghi lại từng dòng lệnh. Bấm <b>Bước ▶</b> (hoặc phím →) để xem
          dòng nào đang chạy, thuộc <b>bước giải</b> nào, và biến / mảng thay đổi ra sao (ô vừa đổi tô đỏ).</p>
        <div class="row small" style="margin-bottom:8px">
          ${this.samples.map((s, k) => `<button class="btn sm" data-k="${k}">Ví dụ ${k + 1}</button>`).join("")}
          <button class="btn sm" data-custom>Input khác…</button>
          <span class="grow"></span><span class="ss-status muted"></span></div>
        <div class="ss-custom" hidden><textarea class="ss-in" spellcheck="false" style="width:100%;height:70px;font-family:var(--mono)"></textarea>
          <div class="row" style="margin:6px 0"><button class="btn sm primary" data-runcustom>Mô phỏng với input này</button><span class="small muted">tối đa 5.000 ký tự — nên dùng test nhỏ</span></div></div>
        <div class="ss-main" hidden>
          <div class="ss-step"></div>
          <div class="ss-grid">
            <div class="ss-code"></div>
            <div class="ss-side"><div class="lbl">Biến & mảng</div><div class="ss-vars"></div>
              <div class="lbl">Output tới lúc này</div><pre class="dbg-out ss-out"></pre></div>
          </div>
          <div class="dbg-bar">
            <button class="btn sm" data-c="first" title="Về đầu">⏮</button>
            <button class="btn sm" data-c="prevstep" title="Về đầu bước giải trước">⇤ Bước giải trước</button>
            <button class="btn sm" data-c="back" title="Phím ←">◀</button>
            <button class="btn sm primary" data-c="next" title="Phím →">Bước ▶</button>
            <button class="btn sm" data-c="nextstep" title="Nhảy tới bước giải tiếp theo">Bước giải sau ⇥</button>
            <button class="btn sm" data-c="play">▶▶ Tự chạy</button>
            <input type="range" class="ss-speed" min="1" max="10" value="5" title="Tốc độ">
            <input type="range" class="ss-scrub" min="0" value="0">
            <span class="small muted ss-pos"></span>
          </div>
        </div>`;
      this.host = host;
      this.$ = (s) => host.querySelector(s);
      host.addEventListener("click", (e) => {
        const k = e.target.closest("[data-k]");
        if (k) { this.$(".ss-custom").hidden = true; this.loadSample(+k.dataset.k); }
        if (e.target.closest("[data-custom]")) { this.$(".ss-custom").hidden = false; if (!this.$(".ss-in").value) this.$(".ss-in").value = (this.samples[0] || {}).input || ""; }
        if (e.target.closest("[data-runcustom]")) this.loadCustom(this.$(".ss-in").value);
        const c = e.target.closest("[data-c]");
        if (c) this.ctrl(c.dataset.c);
      });
      this.$(".ss-scrub").addEventListener("input", (e) => { this.stop(); this.go(+e.target.value); });
      host.tabIndex = 0;
      host.addEventListener("keydown", (e) => {
        if (/INPUT|TEXTAREA/.test(e.target.tagName) || !this.d) return;
        if (e.key === "ArrowRight") { e.preventDefault(); this.ctrl("next"); }
        if (e.key === "ArrowLeft") { e.preventDefault(); this.ctrl("back"); }
        if (e.key === " ") { e.preventDefault(); this.ctrl("play"); }
      });
      if (this.samples.length) this.loadSample(0);
      else this.$(".ss-custom").hidden = false;
    }
    async loadSample(k) {
      this.host.querySelectorAll("[data-k]").forEach((b) => b.classList.toggle("primary", +b.dataset.k === k));
      await this.fetch(() => H.api(`/api/simulate/${encodeURIComponent(this.p.id)}?k=${k}`));
    }
    async loadCustom(inp) {
      this.host.querySelectorAll("[data-k]").forEach((b) => b.classList.remove("primary"));
      await this.fetch(() => H.api("/api/simulate", { id: this.p.id, input: inp }));
    }
    async fetch(fn) {
      this.stop();
      const st = this.$(".ss-status");
      st.innerHTML = '<span class="spinner"></span> Đang biên dịch & ghi lại từng bước… (lần đầu mất vài giây)';
      let r;
      try { r = await fn(); } catch (e) { st.textContent = "Lỗi: " + e.message; return; }
      if (r.status === "CE" || r.status === "ERR" || r.status === "NOSOL") { st.textContent = r.error || "Không mô phỏng được."; this.$(".ss-main").hidden = true; return; }
      this.d = r;
      const lines = r.code.split("\n");
      this.lineStep = new Array(lines.length + 2).fill(-1);
      (r.steps || []).forEach((s, i) => { for (let l = s.from; l <= s.to; l++) this.lineStep[l] = i; });
      this.$(".ss-code").innerHTML = lines.map((l, i) => {
        const si = this.lineStep[i + 1];
        const mark = /\/\/\s*\[BƯỚC/.test(l);
        return `<div data-l="${i + 1}" class="${si >= 0 ? "st" + (si % 2) : ""} ${mark ? "mark" : ""}"><span class="ln">${i + 1}</span>${H.highlight(l) || " "}</div>`;
      }).join("");
      this.$(".ss-main").hidden = !r.events.length;
      this.$(".ss-scrub").max = Math.max(0, r.events.length - 1);
      const msg = { OK: "Chạy xong", RE: "Lời giải bị lỗi khi chạy với input này", TLE: "Chạy quá lâu với input này" }[r.status] || r.status;
      st.textContent = `${msg} · ${r.events.length} bước được ghi lại${r.truncated ? " (chỉ hiện các bước đầu)" : ""}`;
      this.go(0);
    }
    ctrl(c) {
      if (!this.d) return;
      if (c !== "play") this.stop();
      const ev = this.d.events;
      if (c === "first") this.go(0);
      if (c === "back") this.go(this.idx - 1);
      if (c === "next") this.go(this.idx + 1);
      if (c === "nextstep" || c === "prevstep") {
        const cur = this.lineStep[ev[this.idx].line];
        if (c === "nextstep") {
          for (let k = this.idx + 1; k < ev.length; k++) if (this.lineStep[ev[k].line] !== cur) { this.go(k); return; }
          this.go(ev.length - 1);
        } else {
          let k = this.idx - 1;
          while (k > 0 && this.lineStep[ev[k].line] === cur) k--;
          const prev = this.lineStep[ev[Math.max(0, k)].line];
          while (k > 0 && this.lineStep[ev[k - 1].line] === prev) k--;
          this.go(Math.max(0, k));
        }
      }
      if (c === "play") {
        if (this.timer) { this.stop(); return; }
        if (this.idx >= ev.length - 1) this.go(0);
        this.$('[data-c="play"]').textContent = "⏸ Dừng";
        const delay = Math.round(1500 / +this.$(".ss-speed").value);
        this.timer = setInterval(() => { if (this.idx >= ev.length - 1) { this.stop(); return; } this.go(this.idx + 1); }, delay);
      }
    }
    stop() { if (this.timer) clearInterval(this.timer); this.timer = null; const b = this.$('[data-c="play"]'); if (b) b.textContent = "▶▶ Tự chạy"; }
    go(k) {
      const d = this.d;
      if (!d || !d.events.length) return;
      this.idx = Math.max(0, Math.min(d.events.length - 1, k));
      const ev = d.events[this.idx], pv = d.events[this.idx - 1];
      // dòng code
      this.host.querySelectorAll(".ss-code div.hl").forEach((x) => x.classList.remove("hl"));
      const row = this.$(`.ss-code div[data-l="${ev.line}"]`);
      if (row) {
        row.classList.add("hl");
        const box = this.$(".ss-code");
        const t = row.offsetTop - box.offsetTop;
        if (t < box.scrollTop + 10 || t > box.scrollTop + box.clientHeight - 30) box.scrollTop = t - box.clientHeight / 3;
      }
      // bước giải
      const si = this.lineStep[ev.line];
      const step = si >= 0 ? d.steps[si] : null;
      this.$(".ss-step").innerHTML = step
        ? `<span class="badge acc">Bước giải ${step.n}/${d.steps.length}</span> <b>${esc(step.title)}</b>${step.explain ? `<div class="small" style="margin-top:4px">${esc(step.explain)}</div>` : ""}`
        : '<span class="badge">Khung chương trình</span>';
      // biến
      const pmap = {};
      if (pv) pv.vars.forEach((v) => (pmap[v.n] = v));
      this.$(".ss-vars").innerHTML = ev.vars.length ? ev.vars.map((v) => varHTML(v, pv ? pmap[v.n] : null)).join("") : '<span class="muted small">(chưa có biến nào)</span>';
      this.$(".ss-out").textContent = d.output.slice(0, ev.out) || "(chưa in gì)";
      this.$(".ss-scrub").value = this.idx;
      this.$(".ss-pos").textContent = `Lệnh ${this.idx + 1}/${d.events.length} · dòng ${ev.line}`;
    }
  }

  function varHTML(v, prev) {
    const changed = prev && JSON.stringify(prev.v) !== JSON.stringify(v.v);
    const fresh = !prev;
    const cls = `dbg-var ${changed ? "changed" : ""} ${fresh ? "fresh" : ""}`;
    if (v.k === "s") return `<div class="${cls}"><span class="nm">${esc(v.n)}</span> = <span class="val">${esc(v.v)}</span></div>`;
    if (v.k === "a") {
      const marks = {};
      v.v.forEach((x, i) => { if (prev && prev.k === "a" && prev.v[i] !== x) marks[i] = "bad"; });
      const more = v.len > v.v.length ? ` <span class="muted">(hiện ${v.v.length}/${v.len})</span>` : "";
      return `<div class="${cls}"><span class="nm">${esc(v.n)}</span> <span class="muted">[${v.len}]</span>${more}<div class="arr">${window.SimUtil.renderArray({ name: "", values: v.v, marks })}</div></div>`;
    }
    const marks = {};
    v.v.forEach((row, i) => row.forEach((x, j) => { if (prev && prev.k === "g" && prev.v[i] && prev.v[i][j] !== x) marks[i + "," + j] = "bad"; }));
    const cols = Math.max(1, ...v.v.map((r) => r.length));
    const cells = v.v.map((r) => Array.from({ length: cols }, (_, j) => (r[j] === undefined ? "" : r[j])));
    return `<div class="${cls}"><span class="nm">${esc(v.n)}</span> <span class="muted">[${v.len}][…]</span><div class="arr">${cells.length ? window.SimUtil.renderGrid({ name: "", cells, marks }) : "(rỗng)"}</div></div>`;
  }

  window.Analysis = { render, SolutionSim };
})();
