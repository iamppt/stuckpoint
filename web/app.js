/* StuckPoint 前端：原生 JS，无构建、无依赖、离线可用 */
(function () {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const KIND_LABEL = { predict: "预测", debug: "找 Bug", implement: "实现" };
  const REASON_LABEL = { review: "到期复习", new: "新题", practice: "巩固练习" };

  const state = {
    overview: null,
    current: null,
    reason: null,
    hintLevel: 0,
    hints: [],
    busy: false,
  };

  // ---------------- 工具 ----------------
  async function api(path, options) {
    const opts = Object.assign({ headers: { "Content-Type": "application/json" } }, options || {});
    const res = await fetch(path, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "请求失败：" + res.status);
    return data;
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderMd(text) {
    const parts = [];
    const re = /```[a-zA-Z0-9_-]*\n([\s\S]*?)```/g;
    let last = 0;
    let m;
    while ((m = re.exec(text))) {
      parts.push({ type: "text", v: text.slice(last, m.index) });
      parts.push({ type: "code", v: m[1] });
      last = m.index + m[0].length;
    }
    parts.push({ type: "text", v: text.slice(last) });
    return parts
      .map((p) => {
        if (p.type === "code") return "<pre><code>" + esc(p.v) + "</code></pre>";
        if (!p.v.trim()) return "";
        const html = esc(p.v)
          .replace(/`([^`]+)`/g, "<code>$1</code>")
          .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
          .replace(/\n{2,}/g, "</p><p>")
          .replace(/\n/g, "<br>");
        return "<p>" + html + "</p>";
      })
      .join("");
  }

  function draftKey(id) {
    return "stuckpoint:draft:" + id;
  }
  function getDraft(id) {
    try {
      return window.localStorage.getItem(draftKey(id));
    } catch (e) {
      return null;
    }
  }
  function saveDraft(id, code) {
    try {
      window.localStorage.setItem(draftKey(id), code);
    } catch (e) { /* 忽略 */ }
  }
  function clearDraft(id) {
    try {
      window.localStorage.removeItem(draftKey(id));
    } catch (e) { /* 忽略 */ }
  }

  function conceptByKey(key) {
    if (!state.overview) return null;
    return state.overview.concepts.find((c) => c.key === key) || null;
  }

  // ---------------- 总览 / 侧栏 ----------------
  async function loadOverview() {
    state.overview = await api("/api/overview");
    renderTopStats();
    renderSidebar();
    return state.overview;
  }

  function renderTopStats() {
    const o = state.overview;
    if (!o) return;
    const due = o.due_count
      ? `<span class="warn">到期复习 <b>${o.due_count}</b></span>`
      : `<span>到期复习 <b>0</b></span>`;
    $("#topStats").innerHTML =
      `<span>已掌握 <b>${o.mastered_count}/${o.concept_count}</b></span>` +
      due +
      `<span>尝试 <b>${o.attempts}</b></span>`;
  }

  function renderConceptItems(list, curKey) {
    return list
      .map((c) => {
        const pct = Math.min(100, Math.round((c.passed_questions / 3) * 100));
        const badge = c.mastered
          ? '<span class="badge green">已掌握</span>'
          : `<span class="badge">${c.passed_questions}/3</span>`;
        const dueBadge = c.due_cards ? `<span class="badge amber">到期 ${c.due_cards}</span>` : "";
        const openBadge = c.open_cards ? `<span class="badge red">卡点 ${c.open_cards}</span>` : "";
        return (
          `<li class="concept-item ${c.key === curKey ? "current" : ""}" data-key="${esc(c.key)}">` +
          `<div class="concept-top"><span class="concept-name">${esc(c.name)}</span>${badge}</div>` +
          `<div class="concept-summary">${esc(c.summary)}</div>` +
          `<div class="concept-meta">${dueBadge}${openBadge}</div>` +
          `<div class="progress ${c.mastered ? "mastered" : ""}"><i style="width:${pct}%"></i></div>` +
          `</li>`
        );
      })
      .join("");
  }

  function renderSidebar() {
    const o = state.overview;
    if (!o) return;
    const curKey = state.current && state.current.concept_key;
    const base = o.concepts.filter((c) => !c.is_project);
    const projects = o.concepts.filter((c) => c.is_project);
    $("#conceptList").innerHTML = renderConceptItems(base, curKey);
    $("#projectList").innerHTML = projects.length
      ? renderConceptItems(projects, curKey)
      : '<li class="list-empty">暂无项目</li>';
  }

  // ---------------- 题目 ----------------
  async function loadNext() {
    const data = await api("/api/next");
    setQuestion(data.question, data.reason);
    await loadOverview();
  }

  function setQuestion(q, reason) {
    state.current = q;
    state.reason = reason;
    state.hintLevel = 0;
    state.hints = [];

    $("#questionCard").hidden = false;
    $("#emptyState").hidden = true;

    const kindEl = $("#qKind");
    kindEl.textContent = KIND_LABEL[q.kind] || q.kind;
    kindEl.className = "q-kind " + q.kind;
    $("#qConcept").textContent = q.concept_name;
    $("#qReason").textContent = REASON_LABEL[reason] || "";
    $("#qTitle").textContent = q.title;
    $("#qPrompt").innerHTML = renderMd(q.prompt);
    $("#editorLang").textContent = "你的代码（" + (q.lang === "javascript" ? "JavaScript" : "Python") + "）";

    // 公开用例
    const publicTests = q.tests.filter((t) => !t.hidden);
    $("#qTestsTitle").textContent =
      "公开用例 " + publicTests.length + (q.hidden_count ? "（另有 " + q.hidden_count + " 条隐藏用例，全部通过才算过）" : "");
    $("#qTests").innerHTML = q.tests
      .map((t) => {
        if (t.hidden) return '<li class="hidden-case">隐藏用例 · 不展示期望值</li>';
        return (
          "<li><span class='tname'>" + esc(t.name) + "</span>" +
          esc(t.call) + " → " + esc(JSON.stringify(t.expect)) + "</li>"
        );
      })
      .join("");

    const draft = getDraft(q.id);
    $("#editor").value = draft != null ? draft : q.starter_code;
    updateGutter();

    $("#result").hidden = true;
    $("#result").innerHTML = "";
    $("#hints").innerHTML = "";
    $("#btnHint").disabled = false;
    $("#btnHint").textContent = "要提示（第 1 级）";
    $("#btnNext").textContent = "换一题";
    $("#btnNext").classList.remove("primary");

    renderSidebar();
  }

  function updateGutter() {
    const lines = $("#editor").value.split("\n").length;
    let out = "";
    for (let i = 1; i <= lines; i++) out += i + "\n";
    $("#gutter").textContent = out;
  }

  // ---------------- 判题 ----------------
  async function run() {
    if (state.busy || !state.current) return;
    const code = $("#editor").value;
    state.busy = true;
    const btn = $("#btnRun");
    btn.disabled = true;
    btn.textContent = "运行中…";
    try {
      const data = await api("/api/attempt", {
        method: "POST",
        body: JSON.stringify({
          question_id: state.current.id,
          code: code,
          hint_level: state.hintLevel,
        }),
      });
      renderResult(data);
      if (data.result.status === "passed") {
        clearDraft(state.current.id);
        $("#btnNext").textContent = "下一题 →";
        $("#btnNext").classList.add("primary");
      }
      await loadOverview();
    } catch (err) {
      renderResult({
        result: { status: "failed", error_kind: "runtime", message: err.message, cases: [] },
        error_label: "请求失败",
        concept_stats: null,
      });
    } finally {
      state.busy = false;
      btn.disabled = false;
      btn.textContent = "运行判题";
    }
  }

  function renderResult(data) {
    const r = data.result;
    const el = $("#result");
    el.hidden = false;
    el.className = "result " + (r.status === "passed" ? "passed" : "failed");

    let html = "";
    const head =
      r.status === "passed"
        ? "✓ 通过"
        : "✗ 未通过" + (r.error_kind ? " · " + esc(data.error_label || r.error_kind) : "");
    html += '<div class="result-head">' + head + "</div>";
    if (r.message) html += '<div class="result-msg">' + esc(r.message) + "</div>";

    const meta = [];
    if (r.total_cases != null) {
      meta.push("用例 " + r.passed_cases + "/" + r.total_cases);
      if (r.hidden_total) meta.push("隐藏 " + r.hidden_passed + "/" + r.hidden_total);
      meta.push("耗时 " + r.duration_ms + " ms");
    }
    if (state.hintLevel) meta.push("用了 " + state.hintLevel + " 级提示");
    if (meta.length) html += '<div class="result-meta">' + meta.join(" · ") + "</div>";

    if (r.cases && r.cases.length) {
      html += '<ul class="case-list">';
      for (const c of r.cases) {
        if (c.passed) {
          html += '<li class="case-item ok">✓ ' + esc(c.name) + "</li>";
        } else {
          let detail = "";
          if (c.error) detail = "抛出异常：" + esc(c.error);
          else detail = "返回 " + esc(JSON.stringify(c.got)) + "，期望 " + esc(JSON.stringify(c.expected));
          html +=
            '<li class="case-item bad">✗ ' + esc(c.name) +
            '<div class="case-detail">' + esc(c.call || "") + "<br>" + detail + "</div></li>";
        }
      }
      html += "</ul>";
    }

    if (r.stdout && r.stdout.trim()) {
      html += '<div class="stdout"><div class="result-meta">程序输出</div><pre>' + esc(r.stdout) + "</pre></div>";
    }

    if (r.status === "passed" && data.concept_stats) {
      const cs = data.concept_stats;
      if (cs.mastered) {
        html +=
          '<div class="mastery-banner">🎉 概念已掌握：' +
          cs.passed_questions + "/" + cs.total_questions + " 道变式题通过，卡点已清零</div>";
      } else {
        html +=
          '<div class="result-meta">进度：已通过 ' + cs.passed_questions + "/" + cs.total_questions +
          " 道不同题目" + (cs.open_cards ? "，还有 " + cs.open_cards + " 个卡点未消除" : "") +
          "（同概念通过 3 道且卡点清零 = 掌握）</div>";
      }
    }
    el.innerHTML = html;
  }

  // ---------------- 提示阶梯 ----------------
  async function askHint() {
    if (!state.current) return;
    const nextLevel = state.hintLevel + 1;
    try {
      const data = await api(
        "/api/hint?question_id=" + encodeURIComponent(state.current.id) + "&level=" + nextLevel
      );
      state.hintLevel = data.level;
      state.hints.push(data);
      renderHints();
      const total = data.total_levels;
      if (data.level >= total) {
        $("#btnHint").disabled = true;
        $("#btnHint").textContent = "提示已全部解锁";
      } else {
        $("#btnHint").textContent = "要提示（第 " + (data.level + 1) + " 级）";
      }
    } catch (err) {
      alert(err.message);
    }
  }

  function renderHints() {
    const labels = ["重述现象", "定位", "概念", "思路", "对照答案"];
    $("#hints").innerHTML = state.hints
      .map((h) => {
        const isAnswer = h.is_answer;
        const body = isAnswer
          ? "<pre>" + esc(h.text) + "</pre>"
          : "<div>" + esc(h.text) + "</div>";
        return (
          '<div class="hint-item ' + (isAnswer ? "answer" : "") + '">' +
          '<span class="hint-level">第 ' + h.level + " 级 · " + (labels[h.level - 1] || "") + "</span>" +
          body +
          "</div>"
        );
      })
      .join("");
  }

  // ---------------- 按概念选题 / 路线图 ----------------
  async function loadConcept(key) {
    try {
      const data = await api("/api/next?concept=" + encodeURIComponent(key));
      setQuestion(data.question, data.reason);
      switchView("practice");
      await loadOverview();
    } catch (err) {
      alert(err.message);
    }
  }

  async function loadRoadmap(goalKey) {
    const url = "/api/roadmap" + (goalKey ? "?goal=" + encodeURIComponent(goalKey) : "");
    const data = await api(url);
    state.roadmap = data;
    $("#goalChips").innerHTML = data.goals
      .map(
        (g) =>
          `<button class="chip ${g.key === data.goal.key ? "active" : ""}" data-goal="${esc(g.key)}">` +
          esc(g.name) +
          "</button>"
      )
      .join("");
    $("#roadmapTitle").innerHTML = esc(data.goal.name) + ' <span class="muted">' + esc(data.goal.desc) + "</span>";
    const STATUS = { done: "已掌握", current: "当前关卡", todo: "待解锁" };
    $("#roadmap").innerHTML = data.steps
      .map((s) => {
        const cls = s.status === "done" ? "green" : s.status === "current" ? "blue" : "";
        const meta =
          "已通过 " +
          s.passed_questions +
          "/" +
          s.total_questions +
          " 道" +
          (s.open_cards ? " · 未消除卡点 " + s.open_cards : "") +
          (s.mastered ? " · 测试把关通过" : "");
        return (
          `<div class="step ${s.status}">` +
          `<div class="step-index">${s.status === "done" ? "✓" : s.index}</div>` +
          `<div class="step-body">` +
          `<div class="step-name">${esc(s.name)} <span class="badge ${cls}">${STATUS[s.status]}</span></div>` +
          `<div class="step-summary">${esc(s.summary)}</div>` +
          `<div class="step-meta">${esc(meta)}</div>` +
          `</div>` +
          `<button class="btn ${s.status === "current" ? "primary" : ""}" data-concept="${esc(s.key)}">` +
          `${s.status === "done" ? "再练" : "去练习"}</button>` +
          `</div>`
        );
      })
      .join("");
  }

  // ---------------- 粘贴报错 ----------------
  async function submitRepro() {
    const text = $("#reproText").value;
    const msg = $("#reproMsg");
    const btn = $("#btnRepro");
    const box = $("#reproResult");
    msg.className = "settings-msg";
    if (!text.trim()) {
      msg.textContent = "先把报错粘进来。";
      return;
    }
    btn.disabled = true;
    box.hidden = true;
    msg.textContent = "分析中：归类概念 + 提炼最小复现 + 生成题目 + 执行自检，可能需要 10–60 秒…";
    try {
      const res = await api("/api/repro", {
        method: "POST",
        body: JSON.stringify({ text: text, kind: $("#reproKind").value }),
      });
      state.reproQuestion = res.question;
      msg.className = "settings-msg ok";
      msg.textContent = "已生成并通过执行自检，归到概念「" + res.concept_name + "」下。";
      box.hidden = false;
      box.innerHTML =
        '<div class="repro-label">归类概念</div><div>' + esc(res.concept_name) + "</div>" +
        '<div class="repro-label">根因一句话</div><div>' + esc(res.explanation || "（无）") + "</div>" +
        '<div class="repro-label">最小可复现</div><pre>' + esc(res.min_repro || "（无）") + "</pre>" +
        '<div class="repro-label">新题目</div><div>' + esc(res.question.title) + "</div>" +
        '<div class="actions"><button class="btn primary" data-repro-go="1">去做这道题 →</button></div>';
      await loadOverview();
    } catch (err) {
      msg.className = "settings-msg error";
      msg.textContent = err.message;
    } finally {
      btn.disabled = false;
    }
  }

  // ---------------- 卡点档案 ----------------
  async function loadCards() {
    const data = await api("/api/cards");
    const concepts = (state.overview ? state.overview.concepts : []).reduce((acc, c) => {
      acc[c.key] = c;
      return acc;
    }, {});
    const hm = data.heatmap;
    const kinds = hm.error_kinds;
    let table =
      "<table><thead><tr><th>概念</th>" +
      kinds.map((k) => "<th>" + esc(data.error_labels[k] || k) + "</th>").join("") +
      "</tr></thead><tbody>";
    for (const key of hm.concepts) {
      const name = (concepts[key] && concepts[key].name) || key;
      table += "<tr><td>" + esc(name) + "</td>";
      for (const k of kinds) {
        const cell = hm.cells[key] && hm.cells[key][k];
        if (!cell) {
          table += '<td><span class="heat-cell none">—</span></td>';
        } else if (cell.resolved) {
          table += '<td><span class="heat-cell ok" title="已消除">已消除</span></td>';
        } else {
          const due = cell.next_due_at ? "下次 " + cell.next_due_at.replace("T", " ").slice(0, 16) : "";
          table +=
            '<td><span class="heat-cell open" title="' + esc((cell.note || "") + " " + due) + '">' +
            "卡点 ×" + cell.reps + "</span></td>";
        }
      }
      table += "</tr>";
    }
    table += "</tbody></table>";
    $("#heatmap").innerHTML = table;

    // 到期队列
    const due = (state.overview && state.overview.due) || [];
    $("#dueList").innerHTML = due.length
      ? due
          .map((c) => {
            const name = (concepts[c.concept_key] && concepts[c.concept_key].name) || c.concept_key;
            return (
              '<div class="list-row"><span class="badge red">' +
              esc(data.error_labels[c.error_kind] || c.error_kind) +
              '</span><span class="grow">' + esc(name) + "</span>" +
              '<span class="muted">' + esc(c.next_due_at.replace("T", " ").slice(0, 16)) + "</span></div>"
            );
          })
          .join("")
      : '<div class="list-empty">没有到期卡片。答错的卡点 1 天后会回到这里。</div>';

    // 最近尝试
    const attempts = data.recent_attempts || [];
    $("#attemptsList").innerHTML = attempts.length
      ? attempts
          .map((a) => {
            const name = (concepts[a.concept_key] && concepts[a.concept_key].name) || a.concept_key;
            const ok = a.status === "passed";
            const kind = a.error_kind ? " · " + (data.error_labels[a.error_kind] || a.error_kind) : "";
            return (
              '<div class="list-row"><span class="' + (ok ? "ok" : "bad") + '">' + (ok ? "✓" : "✗") +
              '</span><span class="grow">' + esc(a.question_id) + " · " + esc(name) + esc(kind) + "</span>" +
              '<span class="muted">' + esc(a.created_at.replace("T", " ").slice(5, 16)) + "</span></div>"
            );
          })
          .join("")
      : '<div class="list-empty">还没有尝试记录。</div>';
  }

  // ---------------- 设置 ----------------
  async function loadSettings() {
    const s = await api("/api/settings");
    $("#llmBaseUrl").value = s.llm_base_url || "";
    $("#llmModel").value = s.llm_model || "";
    $("#llmApiKey").value = "";
    $("#keyState").textContent = s.llm_configured ? (s.has_saved_key ? "（已保存）" : "（来自环境变量）") : "（未配置）";
    $("#strictMode").checked = !!s.strict_mode;
    if (state.overview) {
      $("#genConcept").innerHTML = state.overview.concepts
        .map((c) => '<option value="' + esc(c.key) + '">' + esc(c.name) + "</option>")
        .join("");
      const cur = state.overview.concepts[0];
      if (cur) $("#genConcept").value = cur.key;
    }
  }

  async function saveSettings() {
    const msg = $("#settingsMsg");
    msg.className = "settings-msg";
    msg.textContent = "保存中…";
    const body = {
      llm_base_url: $("#llmBaseUrl").value.trim(),
      llm_model: $("#llmModel").value.trim(),
      strict_mode: $("#strictMode").checked,
    };
    const key = $("#llmApiKey").value.trim();
    if (key) body.llm_api_key = key;
    try {
      const res = await api("/api/settings", { method: "POST", body: JSON.stringify(body) });
      msg.className = "settings-msg ok";
      msg.textContent = res.llm_configured ? "已保存，LLM 可用。" : "已保存（API Key 为空，LLM 仍不可用）。";
      await loadSettings();
    } catch (err) {
      msg.className = "settings-msg error";
      msg.textContent = err.message;
    }
  }

  async function clearKey() {
    const msg = $("#settingsMsg");
    try {
      await api("/api/settings", { method: "POST", body: JSON.stringify({ llm_api_key: "" }) });
      msg.className = "settings-msg ok";
      msg.textContent = "已清除保存的 Key。";
      await loadSettings();
    } catch (err) {
      msg.className = "settings-msg error";
      msg.textContent = err.message;
    }
  }

  async function generateQuestion() {
    const msg = $("#genMsg");
    const btn = $("#btnGenerate");
    const concept_key = $("#genConcept").value;
    const kind = $("#genKind").value;
    btn.disabled = true;
    msg.className = "settings-msg";
    msg.textContent = "生成中：模型出题 + 参考答案实跑自检，可能需要 10–60 秒…";
    try {
      const res = await api("/api/generate", {
        method: "POST",
        body: JSON.stringify({ concept_key: concept_key, kind: kind }),
      });
      msg.className = "settings-msg ok";
      msg.textContent = '已生成并通过自检：《' + res.question.title + "》已入库，可去「练习」里刷到它。";
      await loadOverview();
      setQuestion(res.question, "new");
      switchView("practice");
    } catch (err) {
      msg.className = "settings-msg error";
      msg.textContent = "生成失败：" + err.message;
    } finally {
      btn.disabled = false;
    }
  }

  // ---------------- 视图切换 ----------------
  function switchView(name) {
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.view === name);
    });
    document.querySelectorAll(".view").forEach((v) => {
      v.classList.toggle("active", v.id === "view-" + name);
    });
    if (name === "roadmap") loadRoadmap(state.roadmap ? state.roadmap.goal.key : null).catch((e) => console.error(e));
    if (name === "cards") loadCards().catch((e) => console.error(e));
    if (name === "settings") loadSettings().catch((e) => console.error(e));
  }

  // ---------------- 事件绑定 ----------------
  function bind() {
    document.querySelectorAll(".tab").forEach((t) => {
      t.addEventListener("click", () => switchView(t.dataset.view));
    });

    const editor = $("#editor");
    editor.addEventListener("input", () => {
      updateGutter();
      if (state.current) saveDraft(state.current.id, editor.value);
    });
    editor.addEventListener("keydown", (e) => {
      if (e.key === "Tab") {
        e.preventDefault();
        const start = editor.selectionStart;
        const end = editor.selectionEnd;
        const v = editor.value;
        editor.value = v.slice(0, start) + "    " + v.slice(end);
        editor.selectionStart = editor.selectionEnd = start + 4;
        updateGutter();
        if (state.current) saveDraft(state.current.id, editor.value);
      }
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        run();
      }
    });

    $("#btnRun").addEventListener("click", run);
    $("#btnHint").addEventListener("click", askHint);
    $("#btnNext").addEventListener("click", () => {
      $("#btnNext").classList.remove("primary");
      loadNext().catch((e) => alert(e.message));
    });
    $("#btnReset").addEventListener("click", () => {
      if (!state.current) return;
      if (!confirm("还原成初始模板？你写的代码会被覆盖。")) return;
      editor.value = state.current.starter_code;
      clearDraft(state.current.id);
      updateGutter();
    });
    $("#btnSaveSettings").addEventListener("click", saveSettings);
    $("#btnClearKey").addEventListener("click", clearKey);
    $("#btnGenerate").addEventListener("click", generateQuestion);

    function bindConceptList(el) {
      el.addEventListener("click", (e) => {
        const li = e.target.closest(".concept-item");
        if (li && li.dataset.key) loadConcept(li.dataset.key);
      });
    }
    bindConceptList($("#conceptList"));
    bindConceptList($("#projectList"));

    $("#goalChips").addEventListener("click", (e) => {
      const b = e.target.closest("[data-goal]");
      if (b) loadRoadmap(b.dataset.goal).catch((err) => alert(err.message));
    });
    $("#roadmap").addEventListener("click", (e) => {
      const b = e.target.closest("[data-concept]");
      if (b) loadConcept(b.dataset.concept);
    });
    $("#btnRepro").addEventListener("click", submitRepro);
    $("#reproResult").addEventListener("click", (e) => {
      if (e.target.closest("[data-repro-go]") && state.reproQuestion) {
        setQuestion(state.reproQuestion, "new");
        switchView("practice");
      }
    });
  }

  // ---------------- 启动 ----------------
  async function init() {
    bind();
    try {
      await loadOverview();
      await loadNext();
    } catch (err) {
      $("#emptyState").hidden = false;
      $("#emptyState").textContent = "加载失败：" + err.message;
    }
  }

  init();
})();
