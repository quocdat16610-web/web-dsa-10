/* Chủ đề "Nhận diện dạng bài": bảng dấu hiệu (lấy từ kho dữ liệu của server) + công cụ dán đề để phân tích */
(function () {
  "use strict";
  const H = window.HSG;
  const { esc } = H;

  let kb = null;
  const loadKB = async () => (kb = kb || await H.api("/api/knowledge"));

  window.SIMS.patterns = async (host) => {
    host.innerHTML = '<div class="empty"><span class="spinner"></span></div>';
    let d;
    try { d = await loadKB(); } catch (e) { host.innerHTML = `<div class="banner">Cần chạy server để xem bảng: ${esc(e.message)}</div>`; return; }
    const topics = d.topics;
    const groups = {};
    d.patterns.forEach((p) => (groups[p.topic] = groups[p.topic] || []).push(p));
    host.innerHTML = `<div class="row" style="margin-bottom:8px"><input type="text" class="pat-q" placeholder="Lọc: ví dụ 'ngắn nhất', 'tổng', 'cặp'…" style="flex:1"></div>` +
      Object.entries(groups).map(([t, ps]) => `<div class="pat-group"><h3 style="margin:14px 0 8px"><a href="topic.html?id=${t}">${esc(topics[t] || t)}</a></h3><div class="pat-grid">` +
        ps.map((p) => `<div class="pat-card" data-s="${esc((p.sign + " " + p.algo + " " + p.reason).toLowerCase())}">
          <h4>${esc(p.sign)}</h4><div class="algo">→ ${esc(p.algo)} <span class="badge ok">${esc(p.cx)}</span></div>
          <details class="small"><summary style="cursor:pointer">Vì sao?</summary><p style="margin:4px 0">${esc(p.reason)}</p>
          <b>Lỗi hay gặp:</b><ul class="pit">${p.pitfalls.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details></div>`).join("") + "</div></div>").join("");
    host.querySelector(".pat-q").addEventListener("input", (e) => {
      const q = e.target.value.trim().toLowerCase();
      host.querySelectorAll(".pat-card").forEach((c) => (c.hidden = q && !c.dataset.s.includes(q)));
      host.querySelectorAll(".pat-group").forEach((g) => (g.hidden = !g.querySelector(".pat-card:not([hidden])")));
    });
  };

  const EXAMPLES = [
    ["Tổng đoạn", "Cho dãy n số nguyên (1 ≤ n, q ≤ 2·10^5) và q truy vấn, mỗi truy vấn hỏi tổng các phần tử từ vị trí l đến vị trí r."],
    ["Mê cung", "Cho lưới n × m (n, m ≤ 1000) gồm ô trống và ô tường. Mỗi bước đi sang ô kề cạnh. Tìm số bước ít nhất để đi từ S tới T."],
    ["Kết bạn", "Có n học sinh (n ≤ 10^5). Lần lượt q thao tác: loại 1 cho biết u và v kết bạn, loại 2 hỏi u và v có thuộc cùng một nhóm bạn hay không."],
    ["Chia gỗ", "Có n khúc gỗ (n ≤ 10^5), cần cắt thành ít nhất k đoạn cùng độ dài. Tìm độ dài lớn nhất sao cho cắt được ít nhất k đoạn."],
    ["Đường đi", "Có n thành phố và m con đường hai chiều, con đường thứ i nối u và v có độ dài w (n ≤ 10^5). Tìm quãng đường ngắn nhất từ thành phố 1 tới thành phố n."],
  ];

  window.SIMS.recognize = (host) => {
    host.innerHTML = `<div class="sim"><div class="sim-head">Thử nhận diện: dán đề vào đây</div>
      <div style="padding:10px 12px">
        <div class="row small" style="margin-bottom:6px">Ví dụ: ${EXAMPLES.map((e, i) => `<button class="btn sm" data-ex="${i}">${esc(e[0])}</button>`).join("")}</div>
        <textarea class="rec-in" rows="6" style="width:100%" placeholder="Dán nội dung đề (tiếng Việt có dấu hoặc không dấu đều được)…"></textarea>
        <div class="row" style="margin-top:6px"><button class="btn primary rec-go">Phân tích</button><span class="small muted">Phân tích theo từ khóa và giới hạn — giống chế độ "không AI" khi tải đề lên.</span></div>
        <div class="rec-result" style="margin-top:10px"></div></div></div>`;
    const inp = host.querySelector(".rec-in");
    const out = host.querySelector(".rec-result");
    host.addEventListener("click", (e) => {
      const b = e.target.closest("[data-ex]");
      if (b) { inp.value = EXAMPLES[+b.dataset.ex][1]; go(); }
    });
    host.querySelector(".rec-go").onclick = go;
    async function go() {
      if (!inp.value.trim()) return;
      out.innerHTML = '<span class="spinner"></span>';
      let a;
      try { a = await H.api("/api/detect", { text: inp.value }); } catch (e) { out.innerHTML = `<div class="banner">${esc(e.message)}</div>`; return; }
      const al = a.algorithm || {};
      out.innerHTML = `<div class="algo-card"><div class="row"><span class="badge acc">Gợi ý</span><b style="font-size:16px">${esc(al.name || "?")}</b><span class="grow"></span><span class="badge ok">${esc(al.complexity || "")}</span></div>
        <div class="lbl">Lý do</div><p>${esc(al.reason || "")}</p></div>
        <h4 style="margin:12px 0 6px">Dấu hiệu tìm thấy</h4>
        ${(a.signs || []).map((s, i) => `<div class="sign-card"><div class="sign-n">${i + 1}</div><div><b>${esc(s.sign)}</b>${s.quote ? `<div class="sign-quote">“${esc(s.quote)}”</div>` : ""}<div class="small">→ ${esc(s.algo)}</div></div></div>`).join("") || '<div class="small muted">Không thấy dấu hiệu rõ ràng.</div>'}
        ${(a.alternatives || []).length ? `<h4 style="margin:12px 0 6px">Hướng khác</h4><ul class="pit">${a.alternatives.map((x) => `<li><b>${esc(x.name)}</b>: ${esc(x.why)}</li>`).join("")}</ul>` : ""}
        <h4 style="margin:12px 0 6px">Gợi ý & lỗi hay gặp</h4><ul class="pit">${(a.hints || []).map((x) => `<li>💡 ${esc(x)}</li>`).join("")}${(a.pitfalls || []).map((x) => `<li>⚠️ ${esc(x)}</li>`).join("")}</ul>`;
    }
  };
})();
