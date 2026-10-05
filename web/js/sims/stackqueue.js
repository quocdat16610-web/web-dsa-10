/* Mô phỏng chủ đề: Stack, queue & ngăn xếp đơn điệu */
(function () {
  "use strict";
  const { parseNums } = window.SimUtil;

  window.SIMS.monostack = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: ngăn xếp đơn điệu — phần tử lớn hơn gần nhất bên phải",
    inputs: [{ id: "a", label: "Dãy số (tối đa 14 số)", value: "4 2 1 5 3 2 6 1" }],
    presets: [["Giảm dần", { a: "9 7 5 3 1" }], ["Tăng dần", { a: "1 2 3 4 5" }], ["Có số bằng nhau", { a: "3 3 1 3 5" }]],
    code: [
      "for (int i = 0; i < n; i++) {",
      "    while (!st.empty() && a[st.back()] < a[i]) {",
      "        ans[st.back()] = a[i];   // đỉnh tìm được đáp án",
      "        st.pop_back();",
      "    }",
      "    st.push_back(i);",
      "}",
      "// ai còn trong stack: ans = -1",
    ],
    build(v) {
      const a = parseNums(v.a, { max: 14, lo: -999, hi: 999 });
      const n = a.length;
      const ans = new Array(n).fill(null);
      const st = [];
      const F = [];
      let ops = 0;
      const view = (i, extra = {}) => {
        const marks = {}, tags = {};
        for (let k = 0; k < n; k++) marks[k] = ans[k] !== null ? "done" : st.includes(k) ? "pur" : k > i ? "dim" : "";
        if (i >= 0 && i < n) { marks[i] = "cur"; tags[i] = "i"; }
        Object.assign(marks, extra);
        return [
          { name: "a", values: a, marks, tags },
          { name: "ans", values: ans.map((x) => (x === null ? "" : x)), marks: Object.fromEntries(ans.map((x, k) => [k, x === null ? "dim" : "done"])) },
          { name: "stack (chỉ số, đáy → đỉnh)", values: st.length ? st.map((k) => `${k}:${a[k]}`) : ["(rỗng)"], marks: st.length ? { [st.length - 1]: "pur" } : { 0: "dim" } },
        ];
      };
      F.push({ line: 1, vars: { "số lần push+pop": ops }, arrays: view(-1), msg: "Stack chứa các chỉ số <b>đang chờ đáp án</b>; giá trị của chúng giảm dần từ đáy lên đỉnh." });
      for (let i = 0; i < n; i++) {
        F.push({ line: 1, vars: { i, "a[i]": a[i], "số lần push+pop": ops }, arrays: view(i), msg: `Xét a[${i}] = ${a[i]}.` });
        while (st.length && a[st[st.length - 1]] < a[i]) {
          const t = st[st.length - 1];
          F.push({ line: 2, vars: { i, "a[i]": a[i], "đỉnh": t, "a[đỉnh]": a[t], "số lần push+pop": ops }, arrays: view(i, { [t]: "bad" }), msg: `a[${t}] = ${a[t]} &lt; ${a[i]} → ${a[i]} là phần tử lớn hơn gần nhất bên phải của vị trí ${t}.` });
          ans[t] = a[i];
          st.pop(); ops++;
          F.push({ line: 4, vars: { i, "a[i]": a[i], "số lần push+pop": ops }, arrays: view(i), msg: `Ghi ans[${t}] = ${a[i]} và bỏ ${t} khỏi stack: nó không còn chờ nữa.` });
        }
        st.push(i); ops++;
        F.push({ line: 6, vars: { i, "a[i]": a[i], "số lần push+pop": ops }, arrays: view(i), msg: `Đẩy ${i} vào stack: a[${i}] đang chờ phần tử lớn hơn phía sau.` });
      }
      for (const k of st) ans[k] = -1;
      st.length = 0;
      F.push({ line: 8, vars: { "số lần push+pop": ops, "2n": 2 * n }, arrays: view(n), msg: `Xong. Tổng số lần push + pop = ${ops} ≤ 2n = ${2 * n} → độ phức tạp O(n), dù có vòng while bên trong vòng for.` });
      return F;
    },
  });

  window.SIMS.brackets = (host) => new window.SimPlayer(host, {
    title: "Mô phỏng: kiểm tra dãy ngoặc bằng stack",
    inputs: [{ id: "s", label: "Dãy ngoặc (tối đa 20 ký tự, gồm ( ) [ ] { })", value: "{[()()]}(" }],
    presets: [["Đúng", { s: "([]{()})" }], ["Sai loại", { s: "([)]" }], ["Thừa đóng", { s: "())(" }]],
    code: [
      "for (char c : s) {",
      "    if (c là ngoặc mở) st.push(c);",
      "    else {",
      "        if (st.empty() || !khop(st.top(), c)) return SAI;",
      "        st.pop();",
      "    }",
      "}",
      "return st.empty() ? DUNG : SAI;",
    ],
    build(v) {
      const s = v.s.replace(/\s+/g, "");
      if (!s.length || s.length > 20 || /[^()[\]{}]/.test(s)) throw new Error("chỉ gồm ( ) [ ] { }, tối đa 20 ký tự");
      const pair = { ")": "(", "]": "[", "}": "{" };
      const st = [];
      const F = [];
      const view = (i, bad) => {
        const marks = {};
        for (let k = 0; k < s.length; k++) marks[k] = k < i ? "done" : k === i ? (bad ? "bad" : "cur") : "dim";
        return [{ name: "s", values: s.split(""), marks }, { name: "stack (đáy → đỉnh)", values: st.length ? st.slice() : ["(rỗng)"], marks: st.length ? { [st.length - 1]: "pur" } : { 0: "dim" } }];
      };
      F.push({ line: 1, vars: {}, arrays: view(-1), msg: "Duyệt từng ký tự." });
      for (let i = 0; i < s.length; i++) {
        const c = s[i];
        if ("([{".includes(c)) {
          st.push(c);
          F.push({ line: 2, vars: { i, c }, arrays: view(i), msg: `'${c}' là ngoặc mở → push.` });
        } else {
          if (!st.length || st[st.length - 1] !== pair[c]) {
            F.push({ line: 4, vars: { i, c, "đỉnh": st.length ? st[st.length - 1] : "(rỗng)" }, arrays: view(i, true), msg: st.length ? `Đỉnh là '${st[st.length - 1]}' không khớp với '${c}' → dãy <b>SAI</b>.` : `Gặp '${c}' nhưng stack rỗng (không có ngoặc mở nào chờ) → dãy <b>SAI</b>.` });
            return F;
          }
          st.pop();
          F.push({ line: 5, vars: { i, c }, arrays: view(i), msg: `'${c}' khớp với '${pair[c]}' ở đỉnh → pop.` });
        }
      }
      F.push({ line: 8, vars: { "còn trong stack": st.length }, arrays: view(s.length, !!st.length), msg: st.length ? `Hết xâu nhưng còn ${st.length} ngoặc mở chưa đóng → dãy <b>SAI</b>.` : "Hết xâu và stack rỗng → dãy ngoặc <b>ĐÚNG</b>." });
      return F;
    },
  });
})();
