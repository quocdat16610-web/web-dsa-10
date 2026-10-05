/* Trang "Tạo đề từ PDF/ảnh": cài AI → chọn file → đọc đề (bản nháp) → sửa bản nháp → tạo contest */
(async function () {
  "use strict";
  const H = window.HSG;
  const { $, esc, Store } = H;
  H.initPage("upload");

  let files = [];            // [{name, type, size, data(base64)}]
  let ai = null;
  let draft = Store.get("upload.draft", null);

  // ------------------------------------------------------------------ AI
  async function loadAI() {
    try { ai = await H.api("/api/ai/status"); } catch (e) { $("#ai-card").innerHTML = '<div class="empty">Chưa kết nối được server.</div>'; return; }
    const st = ai.ready ? '<span class="badge ok">AI sẵn sàng</span>'
      : !ai.sdk ? '<span class="badge warn">Chưa cài thư viện AI</span>' : '<span class="badge warn">Chưa có API key</span>';
    $("#ai-card").innerHTML = `
      <div class="row"><h2 style="margin:0;font-size:18px">AI đọc & giải đề (Claude)</h2>${st}<span class="grow"></span>
        <button class="btn sm ghost" id="ai-toggle">${ai.ready ? "Cài đặt" : "Thiết lập"}</button></div>
      <p class="small muted" style="margin:6px 0 0">Có AI: đọc được cả <b>ảnh chụp/PDF scan</b>, tự viết <b>lời giải chuẩn từng bước</b>, lời giải trâu, bộ sinh test (≥ 40 test),
        rồi website <b>tự kiểm tra</b> lời giải (khớp ví dụ + đối chiếu lời giải trâu, sai thì nhờ AI sửa). Không có AI: tách đề bằng máy, nhận diện dạng bài theo từ khóa,
        chấm trên test ví dụ của đề.</p>
      <div id="ai-form" ${ai.ready ? "hidden" : ""} style="margin-top:12px">
        ${!ai.sdk ? `<div class="banner" style="background:var(--warn-soft);color:var(--text);border-color:var(--warn)">Cần cài thư viện: mở <b>cmd</b> và gõ <code>pip install anthropic</code>, rồi tắt và mở lại <b>CHAY_WEB.bat</b>.</div>` : ""}
        <div class="row">
          <label class="small" style="flex:1 1 280px">API key Anthropic ${ai.key_source === "env" ? "(đang dùng biến môi trường)" : ai.key ? "(đã lưu — để trống nếu giữ nguyên)" : ""}
            <input type="password" id="ai-key" placeholder="sk-ant-…" autocomplete="off" style="width:100%"></label>
          <label class="small">Model <select id="ai-model">${ai.models.map((m) => `<option ${m === ai.model ? "selected" : ""}>${m}</option>`).join("")}</select></label>
          <button class="btn primary" id="ai-save" style="align-self:flex-end">Lưu</button>
          ${ai.key_source === "file" ? '<button class="btn sm danger" id="ai-del" style="align-self:flex-end">Xóa key</button>' : ""}
        </div>
        <p class="small muted" style="margin:8px 0 0">Lấy key tại console.anthropic.com. Key chỉ lưu trên máy bạn (file <code>config.local.json</code>). Khi dùng AI, file đề sẽ được gửi tới Anthropic để xử lý và có tính phí theo lượng dùng.</p>
      </div>`;
    $("#ai-toggle").onclick = () => ($("#ai-form").hidden = !$("#ai-form").hidden);
    $("#ai-save").onclick = async () => {
      const key = $("#ai-key").value.trim();
      try {
        await H.api("/api/ai/config", { api_key: key ? key : null, model: $("#ai-model").value });
        H.toast("Đã lưu cài đặt AI");
        loadAI();
      } catch (e) { H.toast("Lỗi: " + e.message); }
    };
    const del = $("#ai-del");
    if (del) del.onclick = async () => { if (confirm("Xóa API key đã lưu trên máy này?")) { await H.api("/api/ai/config", { api_key: "" }); loadAI(); } };
  }

  // ------------------------------------------------------------------ chọn file
  const MAX = 30 * 1024 * 1024;
  function addFiles(list) {
    for (const f of list) {
      if (!/\.(pdf|png|jpe?g|webp|gif|txt|md)$/i.test(f.name)) { H.toast("Bỏ qua " + f.name + ": chỉ nhận PDF, ảnh hoặc .txt"); continue; }
      if (files.reduce((s, x) => s + x.size, 0) + f.size > MAX) { H.toast("Tổng dung lượng vượt 30 MB"); break; }
      const item = { name: f.name, type: f.type, size: f.size, data: null };
      files.push(item);
      const rd = new FileReader();
      rd.onload = () => { item.data = String(rd.result).split(",")[1] || ""; drawFiles(); };
      rd.readAsDataURL(f);
    }
    drawFiles();
  }
  function drawFiles() {
    $("#file-list").innerHTML = files.map((f, i) => `<div class="file-item"><span>${/\.pdf$/i.test(f.name) ? "📄" : /\.(txt|md)$/i.test(f.name) ? "📝" : "🖼️"}</span>
      <b>${esc(f.name)}</b><span class="small muted">${(f.size / 1024).toFixed(0)} KB${f.data === null ? " · đang đọc…" : ""}</span><span class="grow"></span>
      ${i > 0 ? `<button class="btn sm ghost" data-up="${i}" title="Lên trước">↑</button>` : ""}<button class="btn sm ghost" data-rm="${i}">✕</button></div>`).join("");
  }
  $("#file-list").addEventListener("click", (e) => {
    const rm = e.target.closest("[data-rm]");
    if (rm) { files.splice(+rm.dataset.rm, 1); drawFiles(); }
    const up = e.target.closest("[data-up]");
    if (up) { const i = +up.dataset.up; [files[i - 1], files[i]] = [files[i], files[i - 1]]; drawFiles(); }
  });
  $("#file").addEventListener("change", (e) => { addFiles(e.target.files); e.target.value = ""; });
  const drop = $("#drop");
  ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => addFiles(e.dataTransfer.files));
  document.addEventListener("paste", (e) => {        // dán ảnh chụp màn hình trực tiếp (Ctrl+V)
    if (/INPUT|TEXTAREA/.test(document.activeElement.tagName)) return;
    const imgs = Array.from(e.clipboardData.items || []).filter((x) => x.type.startsWith("image/")).map((x) => x.getAsFile());
    if (imgs.length) addFiles(imgs.map((f, i) => new File([f], `anh_dan_${Date.now()}_${i}.png`, { type: f.type })));
  });

  // ------------------------------------------------------------------ chạy job + hiện tiến độ
  async function runJob(url, body, title) {
    const box = $("#progress");
    box.hidden = false;
    box.innerHTML = `<div class="row"><span class="spinner"></span><b>${esc(title)}</b><span class="grow"></span><span class="small muted" id="pg-t">0s</span></div><pre class="job-log" id="pg-log"></pre>`;
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    const t0 = Date.now();
    const { job } = await H.api(url, body);
    for (;;) {
      await new Promise((r) => setTimeout(r, 900));
      let s;
      try { s = await H.api("/api/import/job/" + job); } catch (e) { box.innerHTML = `<div class="banner">${esc(e.message)}</div>`; throw e; }
      $("#pg-t").textContent = Math.round((Date.now() - t0) / 1000) + "s";
      $("#pg-log").textContent = s.log.join("\n");
      if (s.status === "done") { box.querySelector(".spinner").remove(); return s.result; }
      if (s.status === "error") { box.innerHTML = `<div class="banner">${esc(s.error)}</div><pre class="job-log">${esc(s.log.join("\n"))}</pre>`; throw new Error(s.error); }
    }
  }

  $("#go-extract").onclick = async () => {
    if (files.some((f) => f.data === null)) { H.toast("Đang đọc file, đợi một chút…"); return; }
    const text = $("#text").value;
    if (!files.length && !text.trim()) { H.toast("Hãy chọn file đề hoặc dán nội dung đề"); return; }
    $("#go-extract").disabled = true;
    try {
      draft = await runJob("/api/import/extract", { files: files.map((f) => ({ name: f.name, type: f.type, data: f.data })), text, mode: $("#mode").value },
        "Đang đọc đề…");
      Store.set("upload.draft", draft);
      renderDraft();
    } catch (e) { /* đã hiện lỗi */ } finally { $("#go-extract").disabled = false; }
  };

  // ------------------------------------------------------------------ bản nháp (sửa trước khi tạo)
  function save() { Store.set("upload.draft", draft); }
  function renderDraft() {
    const box = $("#step2");
    if (!draft) { box.hidden = true; return; }
    box.hidden = false;
    box.innerHTML = `<div class="card" style="margin-bottom:12px">
        <div class="row"><h2 style="margin:0;font-size:18px">Bước 2. Kiểm tra & sửa bản nháp</h2>
          <span class="badge ${draft.source === "ai" ? "pur" : ""}">${draft.source === "ai" ? "AI đọc" : "máy tách (không AI)"}</span><span class="grow"></span>
          <button class="btn sm ghost" id="d-clear">Bỏ bản nháp</button></div>
        <p class="small muted" style="margin:6px 0 10px">Sửa lại chỗ đọc sai (nhất là <b>ví dụ</b> — dùng để chấm và kiểm tra lời giải). Đề viết bằng Markdown giống các bài có sẵn.</p>
        <div class="row"><label class="small" style="flex:1 1 300px">Tên contest<input type="text" data-f="title" value="${esc(draft.title || "")}" style="width:100%"></label>
          <label class="small">Thời gian (phút)<input type="number" data-f="duration" min="15" max="600" value="${draft.duration || 180}" style="width:90px"></label></div>
        ${draft.raw ? `<details style="margin-top:10px"><summary class="small" style="cursor:pointer">Xem chữ gốc đọc được từ file</summary><pre class="job-log" style="max-height:260px">${esc(draft.raw)}</pre></details>` : ""}
      </div>
      ${draft.problems.map((p, i) => probCard(p, i)).join("")}
      <div class="row" style="margin:12px 0"><button class="btn" id="d-add">＋ Thêm bài</button></div>
      <div class="card"><h2 style="margin:0 0 8px;font-size:18px">Bước 3. Tạo contest</h2>
        <div class="row"><span>Tạo lời giải & test bằng:</span>
          <select id="build-mode"><option value="auto">Tự chọn (có AI thì dùng AI)</option><option value="ai">AI (lời giải từng bước + mô phỏng + ≥ 40 test)</option><option value="offline">Không AI (khung code theo dạng bài, chấm trên ví dụ)</option></select>
          <span class="grow"></span><button class="btn primary" id="d-build">Tạo contest ▶</button></div>
        <p class="small muted" style="margin:8px 0 0">Với AI, mỗi bài mất khoảng 1–4 phút (các bài chạy song song).</p></div>`;
  }
  function probCard(p, i) {
    return `<div class="card prob-edit" data-i="${i}" style="margin-bottom:12px">
      <div class="row"><b>Bài ${i + 1}</b><input type="text" data-p="title" value="${esc(p.title || "")}" style="flex:1 1 220px" placeholder="Tên bài">
        <input type="text" data-p="code" value="${esc(p.code || "")}" style="width:130px" placeholder="MÃ BÀI" title="Mã bài">
        <label class="small">TL (s)<input type="number" step="0.5" min="0.5" max="10" data-p="time_limit" value="${p.time_limit || 1}" style="width:70px"></label>
        <label class="small">MB<input type="number" min="16" max="2048" data-p="memory_limit" value="${p.memory_limit || 256}" style="width:80px"></label>
        <button class="btn sm danger" data-del="${i}">Xóa bài</button></div>
      ${p.warn ? `<div class="banner" style="margin-top:8px;background:var(--warn-soft);color:var(--text);border-color:var(--warn)">${esc(p.warn)}</div>` : ""}
      <div class="row small" style="margin:10px 0 4px"><b>Đề bài (Markdown)</b><span class="grow"></span><button class="btn sm ghost" data-prev="${i}">Xem trước</button></div>
      <textarea data-p="statement" rows="9" style="width:100%">${esc(p.statement || "")}</textarea>
      <div class="md prev-box" hidden></div>
      <div class="row small" style="margin:10px 0 4px"><b>Ví dụ</b> <span class="muted">(input / output)</span><span class="grow"></span><button class="btn sm" data-addsample="${i}">＋ Ví dụ</button></div>
      ${(p.samples || []).map((s, k) => `<div class="sample-edit" data-k="${k}"><textarea data-s="input" rows="4" placeholder="Input">${esc(s.input || "")}</textarea>
        <textarea data-s="output" rows="4" placeholder="Output">${esc(s.output || "")}</textarea><button class="btn sm ghost" data-delsample="${k}" title="Xóa ví dụ">✕</button></div>`).join("") || '<div class="small muted">Chưa có ví dụ.</div>'}
      <div class="row small" style="margin:10px 0 4px"><b>Subtask</b> <span class="muted">(tổng sẽ quy về 100 điểm)</span><span class="grow"></span><button class="btn sm" data-addsub="${i}">＋ Subtask</button></div>
      ${(p.subtasks || []).map((s, k) => `<div class="row sub-edit" data-k="${k}" style="margin-bottom:4px"><input type="number" data-t="points" value="${s.points}" style="width:70px" min="1" max="100"> điểm
        <input type="text" data-t="desc" value="${esc(s.desc || "")}" style="flex:1"><button class="btn sm ghost" data-delsub="${k}">✕</button></div>`).join("")}
    </div>`;
  }
  $("#step2").addEventListener("input", (e) => {
    const t = e.target;
    if (t.dataset.f) { draft[t.dataset.f] = t.dataset.f === "duration" ? +t.value : t.value; return save(); }
    const card = t.closest(".prob-edit");
    if (!card) return;
    const p = draft.problems[+card.dataset.i];
    if (t.dataset.p) p[t.dataset.p] = /limit/.test(t.dataset.p) ? +t.value : t.value;
    if (t.dataset.s) p.samples[+t.closest(".sample-edit").dataset.k][t.dataset.s] = t.value;
    if (t.dataset.t) p.subtasks[+t.closest(".sub-edit").dataset.k][t.dataset.t] = t.dataset.t === "points" ? +t.value : t.value;
    save();
  });
  $("#step2").addEventListener("click", async (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const card = b.closest(".prob-edit");
    const p = card ? draft.problems[+card.dataset.i] : null;
    if (b.id === "d-clear") { if (confirm("Bỏ bản nháp này?")) { draft = null; Store.del("upload.draft"); renderDraft(); } return; }
    if (b.id === "d-add") { draft.problems.push({ title: "Bài mới", code: "", statement: "", samples: [{ input: "", output: "" }], subtasks: [{ points: 100, desc: "Không có giới hạn gì thêm" }], time_limit: 1, memory_limit: 256 }); }
    else if (b.id === "d-build") return build();
    else if (b.dataset.del !== undefined) { if (!confirm("Xóa bài này khỏi bản nháp?")) return; draft.problems.splice(+b.dataset.del, 1); }
    else if (b.dataset.prev !== undefined) {
      const pv = card.querySelector(".prev-box");
      pv.hidden = !pv.hidden;
      if (!pv.hidden) pv.innerHTML = H.md(p.statement || "");
      return;
    }
    else if (b.dataset.addsample !== undefined) (p.samples = p.samples || []).push({ input: "", output: "" });
    else if (b.dataset.delsample !== undefined) p.samples.splice(+b.dataset.delsample, 1);
    else if (b.dataset.addsub !== undefined) (p.subtasks = p.subtasks || []).push({ points: 10, desc: "" });
    else if (b.dataset.delsub !== undefined) p.subtasks.splice(+b.dataset.delsub, 1);
    else return;
    save();
    renderDraft();
  });

  async function build() {
    if (!draft.problems.length) { H.toast("Bản nháp chưa có bài nào"); return; }
    const noSample = draft.problems.findIndex((p) => !(p.samples || []).some((s) => s.input.trim() && s.output.trim()));
    if (noSample >= 0 && !confirm(`Bài ${noSample + 1} chưa có ví dụ đầy đủ (input + output). Không có ví dụ thì không kiểm tra được lời giải. Vẫn tạo?`)) return;
    $("#d-build").disabled = true;
    try {
      const res = await runJob("/api/import/build", { draft, mode: $("#build-mode").value }, "Đang tạo contest…");
      Store.del("upload.draft");
      draft = null;
      $("#step2").hidden = true;
      showDone(res);
    } catch (e) { /* đã hiện lỗi */ } finally { const b = $("#d-build"); if (b) b.disabled = false; }
  }

  function showDone(res) {
    const c = res.contest;
    const box = $("#done");
    box.hidden = false;
    box.innerHTML = `<h2 style="margin-top:0">✓ Đã tạo contest: ${esc(c.title)}</h2>
      <p class="muted">${c.problems.length} bài · ${c.duration} phút · ${c.source === "ai" ? "lời giải & test do AI tạo, đã tự kiểm tra" : "không AI — chấm trên test ví dụ"}</p>
      <div class="prob-list">${res.problems.map((p, k) => {
        const v = p.verified || {};
        const badge = v.mode === "ai" ? `<span class="badge ${v.brute_mismatch ? "warn" : "ok"}">${v.tests} test${v.brute_checked ? " · đối chiếu trâu ✓" : ""}</span>` : '<span class="badge warn">test ví dụ</span>';
        return `<a class="prob-item" href="problem.html?id=${p.id}"><b>${String.fromCharCode(65 + k)}.</b><span>${esc(p.title)}</span>${badge}</a>`;
      }).join("")}</div>
      ${res.problems.some((p) => p.verified && (p.verified.notes || []).length) ? `<details class="small" style="margin-top:8px"><summary>Ghi chú kiểm tra</summary><ul>${res.problems.flatMap((p) => ((p.verified || {}).notes || []).map((n) => `<li><b>${esc(p.title)}:</b> ${esc(n)}</li>`)).join("")}</ul></details>` : ""}
      <div class="row" style="margin-top:14px"><a class="btn primary" href="exam.html?exam=${c.id}">Vào thi ngay (${c.duration} phút)</a>
        <a class="btn" href="problems.html#${c.id}">Luyện từng bài</a><button class="btn ghost" onclick="location.reload()">Tạo đề khác</button></div>`;
    box.scrollIntoView({ behavior: "smooth" });
  }

  loadAI();
  if (draft) renderDraft();
})();
