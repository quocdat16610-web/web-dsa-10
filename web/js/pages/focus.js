/* ============================================================
   Trang Tập trung: Pomodoro, việc cần làm, thống kê, chế độ Zen
   và quay video học (bình thường hoặc timelapse tua nhanh x10–x300).
   ============================================================ */
(function () {
  "use strict";
  const H = window.HSG;
  const { Store, $, $$, esc, toast } = H;
  H.initPage("focus", { timer: false });   // trang này có đồng hồ riêng

  // ================================================================ dữ liệu
  const CFG_DEF = { focus: 25, short: 5, long: 15, every: 4, goal: 120, auto: true, notify: false };
  const cfg = Object.assign({}, CFG_DEF, Store.get("focus.cfg", {}));
  const saveCfg = () => Store.set("focus.cfg", cfg);
  let st = Store.get("focus.st", null) || { phase: "focus", running: false, start: 0, acc: 0, cycle: 0, distract: 0, task: null };
  const saveSt = () => Store.set("focus.st", st);
  const PHASE_VI = { focus: "Phiên tập trung", short: "Nghỉ ngắn", long: "Nghỉ dài" };
  const QUOTES = [
    "Không cần nhanh, chỉ cần không dừng.",
    "Một bài làm xong tốt hơn mười bài đọc lướt.",
    "Tập trung 25 phút thôi — rồi được nghỉ.",
    "Code sai thì sửa, không làm thì không có gì để sửa.",
    "Điện thoại để xa, ý tưởng sẽ đến gần.",
    "Hôm nay khó, kỳ thi sẽ dễ hơn.",
  ];

  const dur = (ph = st.phase) => cfg[ph] * 60000;
  const elapsed = () => st.acc + (st.running ? Date.now() - st.start : 0);
  const remaining = () => Math.max(0, dur() - elapsed());
  const dayKey = (ts) => { const d = new Date(ts); return d.getFullYear() + "-" + (d.getMonth() + 1) + "-" + d.getDate(); };
  const tasks = () => Store.get("focus.tasks", []);
  const saveTasks = (t) => Store.set("focus.tasks", t);
  const log = () => Store.get("focus.log", []);
  const curTask = () => tasks().find((t) => t.id === st.task);

  // ================================================================ đồng hồ Pomodoro
  function start() {
    if (st.running) return;
    st.running = true; st.start = Date.now(); saveSt();
    if (st.phase === "focus" && $("#rec-auto").checked && !Rec.active()) Rec.start();
    render();
  }
  function pause() {
    if (!st.running) return;
    st.acc += Date.now() - st.start; st.running = false; saveSt(); render();
  }
  function reset() { st.running = false; st.acc = 0; st.distract = 0; saveSt(); render(); }
  function setPhase(ph, run) {
    st.phase = ph; st.acc = 0; st.distract = 0; st.running = !!run; st.start = Date.now(); saveSt();
  }
  /** Ghi lại phiên tập trung (đủ giờ hoặc một phần nếu bỏ qua giữa chừng) */
  function logFocus(ms) {
    const min = Math.round(ms / 60000);
    if (min < 1) return;
    const t = curTask();
    const l = log();
    l.push({ ts: Date.now(), min, task: t ? t.text : "", distract: st.distract });
    Store.set("focus.log", l.slice(-2000));
    if (t && ms >= dur("focus") - 1000) {
      const all = tasks(); const x = all.find((y) => y.id === t.id); if (x) { x.pomos = (x.pomos || 0) + 1; saveTasks(all); }
    }
  }
  function next(completed) {
    if (st.phase === "focus") {
      logFocus(completed ? dur() : elapsed());
      if (completed) st.cycle = (st.cycle || 0) + 1;
      const ph = completed && st.cycle % cfg.every === 0 ? "long" : "short";
      if ($("#rec-auto").checked && Rec.active()) Rec.stop();
      setPhase(ph, completed && cfg.auto);
    } else {
      setPhase("focus", false);
    }
    render(); renderTasks(); renderStats();
  }
  function complete() {
    const was = st.phase;
    H.beep();
    const msg = was === "focus" ? "Xong 1 phiên tập trung! Nghỉ chút nhé 🍅" : "Hết giờ nghỉ — quay lại học thôi!";
    toast(msg);
    if (cfg.notify && "Notification" in window && Notification.permission === "granted") {
      try { new Notification("HSG Tin 10 — Tập trung", { body: msg }); } catch (e) {}
    }
    next(true);
  }
  function tick() {
    if (st.running && elapsed() >= dur()) complete();
    renderClock();
  }

  // ================================================================ hiển thị đồng hồ
  const ARC = 2 * Math.PI * 54;
  function renderClock() {
    const ms = remaining();
    const txt = H.fmtTime(ms, false);
    $("#fc-time").textContent = txt;
    $("#zen-time").textContent = txt;
    $("#fc-arc").style.strokeDasharray = ARC;
    $("#fc-arc").style.strokeDashoffset = ARC * (1 - ms / dur());
    document.title = (st.running ? txt + " · " : "") + (st.phase === "focus" ? "Tập trung học" : "Giờ nghỉ");
  }
  function render() {
    renderClock();
    document.body.dataset.phase = st.phase;
    $("#fc-phase-label").textContent = PHASE_VI[st.phase] + (st.running ? "" : " · đang dừng");
    $("#fc-go").textContent = st.running ? "⏸ Tạm dừng" : (elapsed() > 0 ? "▶ Tiếp tục" : "▶ Bắt đầu");
    $("#zen-go").textContent = st.running ? "⏸ Tạm dừng" : "▶ Tiếp tục";
    $$("#fc-phases button").forEach((b) => b.classList.toggle("on", b.dataset.ph === st.phase));
    const done = (st.cycle || 0) % cfg.every;
    $("#fc-dots").innerHTML = Array.from({ length: cfg.every }, (_, i) => `<span class="${i < done ? "on" : ""}"></span>`).join("");
    const t = curTask();
    const html = t ? `Đang học: <b>${esc(t.text)}</b>` : '<span class="muted">Chưa chọn việc — chọn ở danh sách bên cạnh</span>';
    $("#fc-task-now").innerHTML = html;
    $("#zen-task").innerHTML = t ? esc(t.text) : "";
    $("#fc-distract-n").textContent = st.distract ? `${st.distract} lần trong phiên này` : "";
  }

  $$("#fc-phases button").forEach((b) => (b.onclick = () => {
    if (b.dataset.ph === st.phase) return;
    if (st.phase === "focus" && elapsed() > 60000 && !confirm("Đổi giai đoạn sẽ kết thúc phiên tập trung đang chạy. Tiếp tục?")) return;
    if (st.phase === "focus") logFocus(elapsed());
    setPhase(b.dataset.ph, false); render(); renderStats();
  }));
  $("#fc-go").onclick = () => (st.running ? pause() : start());
  $("#zen-go").onclick = () => (st.running ? pause() : start());
  $("#fc-skip").onclick = () => next(false);
  $("#fc-reset").onclick = reset;
  function distract() {
    st.distract = (st.distract || 0) + 1; saveSt(); render();
    toast("Đã ghi lại. Hít sâu một hơi rồi quay lại nhé!");
  }
  $("#fc-distract").onclick = distract;

  // ---------------------------------------------------------------- cài đặt
  for (const k of ["focus", "short", "long", "every", "goal"]) {
    const inp = $("#cfg-" + k);
    inp.value = cfg[k];
    inp.onchange = () => {
      const v = Math.round(+inp.value);
      if (v >= +inp.min && v <= +inp.max) { cfg[k] = v; saveCfg(); render(); renderStats(); } else inp.value = cfg[k];
    };
  }
  $("#cfg-auto").checked = cfg.auto;
  $("#cfg-auto").onchange = (e) => { cfg.auto = e.target.checked; saveCfg(); };
  $("#cfg-notify").checked = cfg.notify;
  $("#cfg-notify").onchange = async (e) => {
    cfg.notify = e.target.checked;
    if (cfg.notify && "Notification" in window && Notification.permission !== "granted") {
      const p = await Notification.requestPermission();
      if (p !== "granted") { cfg.notify = false; e.target.checked = false; toast("Trình duyệt không cho phép thông báo"); }
    }
    saveCfg();
  };

  // ================================================================ chế độ Zen
  const zen = $("#zen");
  function zenOn() {
    zen.hidden = false;
    $("#zen-quote").textContent = QUOTES[Math.floor(Math.random() * QUOTES.length)];
    if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
  }
  function zenOff() {
    zen.hidden = true;
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  }
  $("#fc-zen").onclick = zenOn;
  $("#zen-exit").onclick = zenOff;
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && !zen.hidden) zen.hidden = true; });

  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea, select")) return;
    if (e.code === "Space") { e.preventDefault(); st.running ? pause() : start(); }
    else if (e.key === "z" || e.key === "Z") zen.hidden ? zenOn() : zenOff();
    else if (e.key === "d" || e.key === "D") distract();
    else if (e.key === "Escape" && !zen.hidden) zenOff();
  });

  // ================================================================ việc cần làm
  function renderTasks() {
    const all = tasks();
    const list = $("#fc-task-list");
    list.innerHTML = all.length ? all.map((t) => `
      <li class="${t.done ? "done" : ""} ${t.id === st.task ? "cur" : ""}" data-id="${t.id}">
        <input type="checkbox" data-act="done" ${t.done ? "checked" : ""} title="Đánh dấu xong">
        <span class="txt" data-act="pick">${esc(t.text)}</span>
        <span class="pomo" title="Đã làm / dự kiến">${"🍅".repeat(Math.min(t.pomos || 0, 8))}${(t.pomos || 0) > 8 ? "+" : ""} <span class="muted small">${t.pomos || 0}/${t.est}</span></span>
        <button class="btn sm ghost" data-act="del" title="Xóa">✕</button>
      </li>`).join("") : '<li class="empty small">Chưa có việc nào. Hãy viết ra 1–3 việc cụ thể bạn muốn xong hôm nay.</li>';
    const left = all.filter((t) => !t.done).length;
    $("#fc-task-count").textContent = all.length ? `${all.length - left}/${all.length} xong` : "";
  }
  $("#fc-task-form").onsubmit = (e) => {
    e.preventDefault();
    const text = $("#fc-task-input").value.trim();
    if (!text) return;
    const all = tasks();
    const t = { id: Date.now().toString(36), text, est: Math.max(1, +$("#fc-task-est").value || 1), pomos: 0, done: false };
    all.push(t); saveTasks(all);
    if (!curTask()) { st.task = t.id; saveSt(); }
    $("#fc-task-input").value = "";
    renderTasks(); render();
  };
  $("#fc-task-list").addEventListener("click", (e) => {
    const li = e.target.closest("li[data-id]"); if (!li) return;
    const act = e.target.dataset.act || "pick";
    const all = tasks(); const t = all.find((x) => x.id === li.dataset.id); if (!t) return;
    if (act === "done") { t.done = e.target.checked; if (t.done && st.task === t.id) st.task = null; }
    else if (act === "del") { all.splice(all.indexOf(t), 1); if (st.task === t.id) st.task = null; }
    else if (!t.done) st.task = t.id;
    saveTasks(all); saveSt(); renderTasks(); render();
  });

  // ================================================================ thống kê
  function renderStats() {
    const l = log();
    const byDay = {};
    for (const r of l) byDay[dayKey(r.ts)] = (byDay[dayKey(r.ts)] || 0) + r.min;
    const now = Date.now(), DAY = 86400000;
    const today = byDay[dayKey(now)] || 0;
    $("#st-today").textContent = `${today} / ${cfg.goal} phút`;
    $("#st-today-bar").style.width = Math.min(100, 100 * today / cfg.goal) + "%";
    $("#st-sessions").textContent = l.filter((r) => dayKey(r.ts) === dayKey(now)).length;
    let streak = 0, d = byDay[dayKey(now)] ? 0 : 1;
    while (byDay[dayKey(now - d * DAY)]) { streak++; d++; }
    $("#st-streak").textContent = streak;
    const days = Array.from({ length: 7 }, (_, i) => { const ts = now - (6 - i) * DAY; return { ts, min: byDay[dayKey(ts)] || 0 }; });
    $("#st-week").textContent = (days.reduce((s, x) => s + x.min, 0) / 60).toFixed(1);
    const max = Math.max(cfg.goal, ...days.map((x) => x.min));
    const WD = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
    $("#st-chart").innerHTML = days.map((x) => `<div class="col" title="${x.min} phút">
      <span class="v">${x.min || ""}</span>
      <div class="track"><div class="goal" style="bottom:${100 * cfg.goal / max}%"></div>
        <div class="bar ${x.min >= cfg.goal ? "ok" : ""}" style="height:${Math.round(100 * x.min / max)}%"></div></div>
      <span class="d">${WD[new Date(x.ts).getDay()]}</span></div>`).join("");
  }

  // ---------------------------------------------------------------- bãi đỗ suy nghĩ
  function renderPark() {
    const p = Store.get("focus.park", []);
    $("#park-list").innerHTML = p.map((x, i) => `<li><span>${esc(x.text)}</span> <span class="muted small">${H.fmtDate(x.ts)}</span> <button class="btn sm ghost" data-i="${i}">✕</button></li>`).join("");
  }
  $("#park-form").onsubmit = (e) => {
    e.preventDefault();
    const text = $("#park-input").value.trim(); if (!text) return;
    const p = Store.get("focus.park", []); p.push({ text, ts: Date.now() }); Store.set("focus.park", p);
    $("#park-input").value = ""; renderPark(); toast("Đã cất suy nghĩ đó. Học tiếp nào!");
  };
  $("#park-list").addEventListener("click", (e) => {
    const b = e.target.closest("[data-i]"); if (!b) return;
    const p = Store.get("focus.park", []); p.splice(+b.dataset.i, 1); Store.set("focus.park", p); renderPark();
  });

  // ================================================================ quay video
  /** Bộ đếm nhịp chạy trong Web Worker để không bị trình duyệt làm chậm khi tab bị ẩn */
  function ticker(ms, fn) {
    try {
      const src = "let t;onmessage=e=>{clearInterval(t);if(e.data>0)t=setInterval(()=>postMessage(0),e.data)}";
      const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
      const w = new Worker(url);
      w.onmessage = fn; w.postMessage(ms);
      return { stop() { w.terminate(); URL.revokeObjectURL(url); } };
    } catch (e) {
      const t = setInterval(fn, ms);
      return { stop() { clearInterval(t); } };
    }
  }

  /** Lưu khung hình timelapse vào IndexedDB (không chiếm RAM khi quay lâu); lỗi thì giữ trong bộ nhớ */
  const FrameStore = (() => {
    let dbp = null;
    const mem = new Map();
    function db() {
      if (!dbp) dbp = new Promise((res, rej) => {
        const r = indexedDB.open("hsg-focus-rec", 1);
        r.onupgradeneeded = () => r.result.createObjectStore("frames");
        r.onsuccess = () => res(r.result);
        r.onerror = () => rej(r.error);
      }).catch(() => null);
      return dbp;
    }
    const req = (r) => new Promise((res, rej) => { r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
    return {
      async put(id, n, blob) {
        const d = await db();
        if (!d) { mem.set(id + ":" + n, blob); return; }
        await req(d.transaction("frames", "readwrite").objectStore("frames").put(blob, [id, n]));
      },
      async get(id, n) {
        const d = await db();
        if (!d) return mem.get(id + ":" + n);
        return req(d.transaction("frames").objectStore("frames").get([id, n]));
      },
      async clear(id) {
        for (const k of mem.keys()) if (k.startsWith(id + ":")) mem.delete(k);
        const d = await db();
        if (d) await req(d.transaction("frames", "readwrite").objectStore("frames").delete(IDBKeyRange.bound([id, 0], [id, Infinity])));
      },
    };
  })();

  function pickMime(audio) {
    const c = ["video/webm;codecs=vp9" + (audio ? ",opus" : ""), "video/webm;codecs=vp8" + (audio ? ",opus" : ""), "video/webm", "video/mp4"];
    if (!window.MediaRecorder) return null;
    return c.find((m) => MediaRecorder.isTypeSupported(m)) || "";
  }
  const fmtSize = (b) => b > 1 << 20 ? (b / (1 << 20)).toFixed(1) + " MB" : Math.round(b / 1024) + " KB";
  const fmtDur = (ms) => {
    const s = Math.round(ms / 1000);
    return s >= 3600 ? `${Math.floor(s / 3600)} giờ ${Math.floor(s % 3600 / 60)} phút` : s >= 60 ? `${Math.floor(s / 60)} phút ${s % 60} giây` : `${s} giây`;
  };
  const OUT_FPS = 30;

  const Rec = (() => {
    let streams = { main: null, cam: null, mic: null }, srcKey = "";
    const vMain = document.createElement("video"), vCam = document.createElement("video");
    for (const v of [vMain, vCam]) { v.muted = true; v.playsInline = true; }
    const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
    let job = null;          // phiên quay đang chạy
    const saved = [];        // video đã quay xong (chỉ trong phiên trình duyệt này)

    const active = () => !!job;
    const stopTracks = (s) => s && s.getTracks().forEach((t) => t.stop());
    function release() { stopTracks(streams.main); stopTracks(streams.cam); stopTracks(streams.mic); streams = { main: null, cam: null, mic: null }; srcKey = ""; $("#rec-preview").srcObject = null; $("#rec-placeholder").hidden = false; $("#rec-cam").textContent = "📷 Bật xem trước"; }

    async function ensure() {
      const source = $("#rec-source").value, q = +$("#rec-quality").value;
      const wantMic = $("#rec-mic").checked && +$("#rec-speed").value === 1;
      const key = source + q + wantMic;
      if (srcKey === key && streams.main && streams.main.getVideoTracks().some((t) => t.readyState === "live")) return;
      release();
      if (!navigator.mediaDevices) throw new Error("Trình duyệt không hỗ trợ quay video (cần mở trang qua http://127.0.0.1 hoặc https).");
      const camOpt = { video: { height: { ideal: q }, frameRate: { ideal: 30 } }, audio: false };
      if (source === "camera") streams.main = await navigator.mediaDevices.getUserMedia(camOpt);
      else {
        if (!navigator.mediaDevices.getDisplayMedia) throw new Error("Trình duyệt không hỗ trợ quay màn hình.");
        streams.main = await navigator.mediaDevices.getDisplayMedia({ video: { height: { ideal: q }, frameRate: { ideal: 30 } }, audio: false });
        if (source === "both") {
          try { streams.cam = await navigator.mediaDevices.getUserMedia({ video: { height: { ideal: 360 } }, audio: false }); }
          catch (e) { toast("Không mở được camera — chỉ quay màn hình"); }
        }
      }
      if (wantMic) {
        try { streams.mic = await navigator.mediaDevices.getUserMedia({ audio: true }); }
        catch (e) { toast("Không mở được micro — quay không tiếng"); }
      }
      // người dùng bấm "Dừng chia sẻ" của trình duyệt → dừng quay
      streams.main.getVideoTracks()[0].addEventListener("ended", () => { if (job) stop(); release(); });
      vMain.srcObject = streams.main; await vMain.play().catch(() => {});
      if (streams.cam) { vCam.srcObject = streams.cam; await vCam.play().catch(() => {}); }
      $("#rec-preview").srcObject = streams.main;
      $("#rec-placeholder").hidden = true;
      $("#rec-cam").textContent = "📷 Tắt camera";
      srcKey = key;
    }

    function sizeCanvas() {
      const q = +$("#rec-quality").value;
      const w0 = vMain.videoWidth || 16, h0 = vMain.videoHeight || 9;
      const h = Math.min(q, h0 || q);
      canvas.height = h - (h % 2);
      canvas.width = Math.round(h * w0 / h0 / 2) * 2;
    }

    /** Vẽ 1 khung hình: nguồn chính + camera góc + dòng chữ giờ/đồng hồ */
    function drawFrame(speed, recMs) {
      const W = canvas.width, Hh = canvas.height;
      ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, Hh);
      if (vMain.readyState >= 2) ctx.drawImage(vMain, 0, 0, W, Hh);
      if (streams.cam && vCam.readyState >= 2) {
        const cw = Math.round(W * 0.24), ch = Math.round(cw * (vCam.videoHeight || 3) / (vCam.videoWidth || 4));
        const x = W - cw - 12, y = Hh - ch - 12;
        ctx.fillStyle = "#fff"; ctx.fillRect(x - 3, y - 3, cw + 6, ch + 6);
        ctx.drawImage(vCam, x, y, cw, ch);
      }
      if (!$("#rec-overlay").checked) return;
      const fs = Math.max(14, Math.round(Hh / 26));
      const d = new Date(), p = (x) => String(x).padStart(2, "0");
      const t = curTask();
      const lines = [
        `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}  ${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}`,
        `${st.phase === "focus" ? "🍅 Tập trung" : "☕ Nghỉ"} ${H.fmtTime(remaining(), false)}${st.running ? "" : " (dừng)"} · đã quay ${H.fmtTime(recMs)}`,
      ];
      if (t) lines.push("📘 " + t.text);
      ctx.font = `600 ${fs}px "Segoe UI", system-ui, sans-serif`;
      const bw = Math.max(...lines.map((s) => ctx.measureText(s).width)) + fs;
      const bh = lines.length * fs * 1.35 + fs * 0.6;
      ctx.fillStyle = "rgba(0,0,0,.55)"; ctx.fillRect(10, 10, bw, bh);
      ctx.fillStyle = "#fff"; ctx.textBaseline = "top";
      lines.forEach((s, i) => ctx.fillText(s, 10 + fs / 2, 10 + fs * 0.4 + i * fs * 1.35));
      if (speed > 1) {
        const tag = "x" + speed;
        ctx.font = `800 ${fs * 1.3}px "Segoe UI", system-ui, sans-serif`;
        const tw = ctx.measureText(tag).width;
        ctx.fillStyle = "rgba(207,34,46,.85)"; ctx.fillRect(W - tw - 10 - fs, 10, tw + fs, fs * 1.8);
        ctx.fillStyle = "#fff"; ctx.fillText(tag, W - tw - 10 - fs / 2, 10 + fs * 0.25);
      }
    }

    function recElapsed() { return job ? job.acc + (job.paused ? 0 : Date.now() - job.t0) : 0; }

    async function start() {
      if (job) return;
      const mime = pickMime(false);
      if (mime === null) { alert("Trình duyệt này không hỗ trợ quay video. Hãy dùng Chrome, Edge hoặc Firefox bản mới."); return; }
      try { await ensure(); }
      catch (e) { alert("Không mở được " + ($("#rec-source").value === "camera" ? "camera" : "màn hình") + ": " + (e.message || e.name)); return; }
      await new Promise((r) => (vMain.readyState >= 2 ? r() : vMain.addEventListener("loadeddata", r, { once: true })));
      sizeCanvas();
      const speed = +$("#rec-speed").value;
      job = { speed, t0: Date.now(), acc: 0, paused: false, started: Date.now(), w: canvas.width, h: canvas.height };
      if (speed === 1) {
        const audio = !!streams.mic;
        const cs = canvas.captureStream(OUT_FPS);
        if (audio) streams.mic.getAudioTracks().forEach((t) => cs.addTrack(t));
        job.mime = pickMime(audio);
        job.chunks = [];
        job.rec = new MediaRecorder(cs, { mimeType: job.mime || undefined, videoBitsPerSecond: canvas.height >= 1080 ? 6e6 : canvas.height >= 720 ? 3e6 : 1.5e6 });
        job.rec.ondataavailable = (e) => e.data.size && job.chunks.push(e.data);
        job.rec.start(1000);
        job.tick = ticker(1000 / OUT_FPS, () => { if (!job.paused) drawFrame(1, recElapsed()); });
      } else {
        job.id = Date.now(); job.n = 0;
        job.every = Math.round(1000 * speed / OUT_FPS);
        const grab = () => {
          if (job.paused || job.busy) return;
          job.busy = true;
          drawFrame(speed, recElapsed());
          canvas.toBlob(async (b) => {
            if (b && job) {
              await FrameStore.put(job.id, job.n, b).catch(() => {});
              job.n++;
              Store.set("focus.recPending", { id: job.id, n: job.n, speed, w: job.w, h: job.h, started: job.started });
            }
            if (job) job.busy = false;
          }, "image/jpeg", 0.82);
        };
        grab();
        job.tick = ticker(job.every, grab);
      }
      job.ui = setInterval(renderRec, 500);
      renderRec();
    }

    function pause() {
      if (!job) return;
      if (job.paused) { job.paused = false; job.t0 = Date.now(); if (job.rec && job.rec.state === "paused") job.rec.resume(); }
      else { job.acc += Date.now() - job.t0; job.paused = true; if (job.rec && job.rec.state === "recording") job.rec.pause(); }
      renderRec();
    }

    async function stop() {
      if (!job || job.stopping) return;
      const j = job; j.stopping = true;
      const realMs = recElapsed();
      j.tick.stop(); clearInterval(j.ui);
      if (j.speed === 1) {
        await new Promise((r) => { j.rec.onstop = r; j.rec.stop(); });
        const blob = new Blob(j.chunks, { type: (j.mime || "video/webm").split(";")[0] });
        job = null; renderRec();
        addSaved(blob, 1, realMs, realMs);
      } else {
        while (j.busy) await new Promise((r) => setTimeout(r, 50));
        job = null; renderRec();
        await exportFrames({ id: j.id, n: j.n, speed: j.speed, w: j.w, h: j.h, started: j.started }, realMs);
      }
      if (!$("#rec-auto").checked && $("#rec-source").value !== "camera") release();
    }

    /** Ghép các khung hình đã lưu thành video 30 khung/giây (chạy mất n/30 giây) */
    async function exportFrames(meta, realMs) {
      if (!meta.n) { toast("Chưa có khung hình nào — quay lâu hơn một chút nhé"); await FrameStore.clear(meta.id); Store.del("focus.recPending"); return; }
      const mime = pickMime(false);
      const out = document.createElement("canvas"); out.width = meta.w; out.height = meta.h;
      const octx = out.getContext("2d");
      const cs = out.captureStream(OUT_FPS);
      const chunks = [];
      const rec = new MediaRecorder(cs, { mimeType: mime || undefined, videoBitsPerSecond: meta.h >= 1080 ? 8e6 : meta.h >= 720 ? 4e6 : 2e6 });
      rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      const bar = $("#rec-progress"), info = $("#rec-info");
      bar.hidden = false;
      $("#rec-start").disabled = true;
      const load = async (i) => { const b = await FrameStore.get(meta.id, i); return b ? createImageBitmap(b).catch(() => null) : null; };
      let i = 0;
      const first = await load(0);
      rec.start(1000);
      if (first) octx.drawImage(first, 0, 0, meta.w, meta.h);
      await new Promise((resolve) => {
        let waiting = false;
        const t = ticker(1000 / OUT_FPS, async () => {
          if (waiting) return;
          if (i >= meta.n - 1) { t.stop(); setTimeout(resolve, 300); return; }
          waiting = true;
          i++;
          const bmp = await load(i);
          if (bmp) { octx.drawImage(bmp, 0, 0, meta.w, meta.h); if (bmp.close) bmp.close(); }
          waiting = false;
          bar.firstElementChild.style.width = (100 * i / meta.n).toFixed(1) + "%";
          info.textContent = `Đang ghép video timelapse… ${i}/${meta.n} khung hình (giữ tab này mở)`;
        });
      });
      await new Promise((r) => { rec.onstop = r; rec.stop(); });
      bar.hidden = true; $("#rec-start").disabled = false;
      const blob = new Blob(chunks, { type: (mime || "video/webm").split(";")[0] });
      await FrameStore.clear(meta.id);
      Store.del("focus.recPending");
      addSaved(blob, meta.speed, realMs || meta.n * 1000 * meta.speed / OUT_FPS, meta.n * 1000 / OUT_FPS, meta.started);
    }

    function addSaved(blob, speed, realMs, videoMs, started) {
      const d = new Date(started || Date.now() - realMs), p = (x) => String(x).padStart(2, "0");
      const ext = blob.type.includes("mp4") ? "mp4" : "webm";
      const name = `hoc-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${speed > 1 ? "-x" + speed : ""}.${ext}`;
      saved.unshift({ url: URL.createObjectURL(blob), name, size: blob.size, speed, realMs, videoMs, downloaded: false });
      renderSaved();
      toast(speed > 1 ? `Xong video timelapse x${speed}!` : "Đã lưu video!");
    }

    function renderSaved() {
      $("#rec-list").innerHTML = saved.map((v, k) => `<div class="rec-item">
        <video src="${v.url}" controls preload="metadata"></video>
        <div class="rec-meta">
          <b>${esc(v.name)}</b>
          <div class="small muted">${v.speed > 1 ? `Timelapse x${v.speed}: ${fmtDur(v.realMs)} học → ${fmtDur(v.videoMs)} video` : `Quay thường · ${fmtDur(v.realMs)}`} · ${fmtSize(v.size)}</div>
          <div class="row" style="margin-top:6px">
            <a class="btn sm primary" href="${v.url}" download="${esc(v.name)}" data-dl="${k}">⬇ Tải về</a>
            <button class="btn sm danger" data-rm="${k}">Xóa</button>
          </div>
        </div></div>`).join("") +
        (saved.length ? '<p class="small muted">Video chỉ giữ tạm trong tab này — hãy <b>Tải về</b> trước khi đóng trang. File .webm mở được bằng Chrome, Edge, VLC.</p>' : "");
    }
    $("#rec-list").addEventListener("click", (e) => {
      const dl = e.target.closest("[data-dl]");
      if (dl) { saved[+dl.dataset.dl].downloaded = true; return; }
      const rm = e.target.closest("[data-rm]");
      if (rm) {
        const v = saved[+rm.dataset.rm];
        if (!v.downloaded && !confirm("Video này chưa được tải về. Xóa luôn?")) return;
        URL.revokeObjectURL(v.url); saved.splice(+rm.dataset.rm, 1); renderSaved();
      }
    });

    function renderRec() {
      const on = !!job;
      $("#rec-badge").hidden = !on; $("#zen-rec").hidden = !on;
      $("#rec-badge").classList.toggle("paused", on && job.paused);
      $("#rec-start").disabled = on;
      $("#rec-pause").disabled = !on; $("#rec-stop").disabled = !on;
      $("#rec-pause").textContent = on && job.paused ? "▶ Quay tiếp" : "⏸ Tạm dừng";
      for (const id of ["#rec-source", "#rec-speed", "#rec-quality", "#rec-mic"]) $(id).disabled = on;
      $("#rec-elapsed").textContent = H.fmtTime(recElapsed(), false);
      const speed = on ? job.speed : +$("#rec-speed").value;
      if (on) {
        $("#rec-info").textContent = speed > 1
          ? `Đang quay timelapse x${speed}: chụp 1 khung mỗi ${(1000 * speed / OUT_FPS / 1000).toFixed(1)} giây · ${job.n} khung ≈ ${fmtDur(job.n * 1000 / OUT_FPS)} video`
          : `Đang quay bình thường · ${canvas.width}×${canvas.height}`;
      } else if (!$("#rec-progress").hidden) {
        /* đang ghép video: exportFrames tự cập nhật dòng thông tin */
      } else {
        $("#rec-info").textContent = speed > 1
          ? `x${speed}: 1 giờ học → video ${fmtDur(3600000 / speed)}. Mỗi ${(speed / OUT_FPS).toFixed(1)} giây chụp 1 khung; khi dừng sẽ ghép thành video (mất khoảng thời lượng video đó).`
          : "x1: quay bình thường như camera, có thể thu tiếng. Video dài sẽ khá nặng.";
      }
    }
    for (const id of ["#rec-speed", "#rec-source", "#rec-quality"]) $(id).addEventListener("change", renderRec);
    $("#rec-start").onclick = start;
    $("#rec-pause").onclick = pause;
    $("#rec-stop").onclick = stop;
    $("#rec-cam").onclick = async () => {
      if (streams.main && !job) { release(); return; }
      try { await ensure(); } catch (e) { alert("Không mở được nguồn video: " + (e.message || e.name)); }
    };
    $("#rec-auto").checked = !!Store.get("focus.recAuto", false);
    $("#rec-auto").onchange = (e) => Store.set("focus.recAuto", e.target.checked);

    /** Lần trước đóng trang khi đang quay timelapse → khung hình vẫn còn trong IndexedDB */
    function checkPending() {
      const m = Store.get("focus.recPending", null);
      if (!m || !m.n) return;
      const box = H.el("div", { class: "rec-pending" }, `Còn <b>${m.n}</b> khung hình timelapse x${m.speed} từ lần quay trước (${H.fmtDate(m.started)}) chưa được ghép.
        <button class="btn sm primary" id="pend-go">Ghép thành video</button> <button class="btn sm" id="pend-del">Bỏ</button>`);
      $("#rec-list").before(box);
      $("#pend-go", box).onclick = () => { box.remove(); exportFrames(m, 0); };
      $("#pend-del", box).onclick = async () => { box.remove(); await FrameStore.clear(m.id); Store.del("focus.recPending"); };
    }

    window.addEventListener("beforeunload", (e) => {
      if (job || saved.some((v) => !v.downloaded)) { e.preventDefault(); e.returnValue = ""; }
    });

    renderRec(); checkPending();
    return { start, stop, active };
  })();

  // ================================================================ khởi động
  window.addEventListener("storage", (e) => {
    if (e.key === "hsg.focus.st") { st = Store.get("focus.st", st); render(); }
    if (e.key === "hsg.focus.tasks") renderTasks();
  });
  render(); renderTasks(); renderStats(); renderPark();
  setInterval(tick, 250);
})();
