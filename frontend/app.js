/* 前端逻辑：对话、两轮 history、来源与配图、工具调用 trace */

const chatEl = document.getElementById("chat");
const formEl = document.getElementById("form");
const inputEl = document.getElementById("input");
const sendEl = document.getElementById("send");
const resetEl = document.getElementById("reset");
const toBottomEl = document.getElementById("toBottom");
const lightboxEl = document.getElementById("lightbox");
const lightboxImg = document.getElementById("lightboxImg");
const lightboxCap = document.getElementById("lightboxCap");
const lightboxOpen = document.getElementById("lightboxOpen");
const lightboxClose = document.getElementById("lightboxClose");

const STORAGE_KEY = "git-rag-chat-v1";
const MAX_SAVED_MESSAGES = 20;
const state = { history: [], messages: [], busy: false };
const FIG_LIMIT = 3; // 单个来源默认最多显示的配图数
let stick = true;    // 用户是否停留在底部（true 时新内容/图片加载自动跟随）

function div(cls, text) {
  const el = document.createElement("div");
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderRich(target, text) {
  target.innerHTML = escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\n/g, "<br>");
}

function updateToBottom() {
  const canScroll = chatEl.scrollHeight > chatEl.clientHeight + 80;
  toBottomEl.hidden = stick || !canScroll;
}

function scrollBottom(force = false) {
  if (!force && !stick) return;
  chatEl.scrollTop = chatEl.scrollHeight;
  stick = true;
  updateToBottom();
}

chatEl.addEventListener("scroll", () => {
  const gap = chatEl.scrollHeight - chatEl.scrollTop - chatEl.clientHeight;
  stick = gap < 80; // 离底部 80px 内视为“跟随底部”
  updateToBottom();
});

toBottomEl.addEventListener("click", () => scrollBottom(true));

/* -------------------- localStorage 持久化 -------------------- */

function saveState() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      history: state.history,
      messages: state.messages.slice(-MAX_SAVED_MESSAGES),
    }));
  } catch (_) {
    // 存储空间不足或被浏览器禁用时忽略，不影响当前对话
  }
}

function loadSavedState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    if (!data || !Array.isArray(data.history) || !Array.isArray(data.messages)) return null;
    return data;
  } catch (_) {
    return null;
  }
}

function clearSavedState() {
  try { localStorage.removeItem(STORAGE_KEY); } catch (_) { /* ignore */ }
}

/* -------------------- 图片放大预览 -------------------- */

function openLightbox(f) {
  const url = "/images/" + encodeURIComponent(f.file);
  lightboxImg.src = url;
  lightboxImg.alt = f.caption || f.file;
  lightboxCap.textContent = f.caption || f.file;
  lightboxOpen.href = url;
  lightboxEl.hidden = false;
  lightboxClose.focus();
}

function closeLightbox() {
  lightboxEl.hidden = true;
  lightboxImg.removeAttribute("src");
}

lightboxClose.addEventListener("click", closeLightbox);
lightboxEl.addEventListener("click", (e) => {
  if (e.target === lightboxEl) closeLightbox();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !lightboxEl.hidden) closeLightbox();
});

function showEmpty() {
  chatEl.innerHTML = "";
  stick = true;
  updateToBottom();
  const box = div("empty");
  box.innerHTML = "<strong>描述你遇到的 Git 换行符 / CRLF 现象</strong><br>" +
    "缺少版本、系统或配置时，助手会先追问；补充信息后沿用原问题继续查证，并在答复中标明 [S#] 证据出处。";
  chatEl.appendChild(box);
}

function addUser(text, autoScroll = true) {
  const empty = chatEl.querySelector(".empty");
  if (empty) empty.remove();
  const row = div("row user");
  const bubble = div("bubble");
  bubble.textContent = text;
  row.appendChild(bubble);
  chatEl.appendChild(row);
  if (autoScroll) scrollBottom(true);
}

function addWaiting() {
  const row = div("row assistant");
  const bubble = div("bubble");
  const box = div("waiting");
  box.appendChild(div("spinner"));
  const label = document.createElement("span");
  label.textContent = "正在查证… 已等待 0s（本地 CPU 推理约需 1~3 分钟）";
  box.appendChild(label);
  bubble.appendChild(box);
  row.appendChild(bubble);
  chatEl.appendChild(row);
  scrollBottom(true);
  return { row, label };
}

function addError(message) {
  const row = div("row assistant");
  const bubble = div("bubble");
  const p = div("error", "请求失败：" + message);
  bubble.appendChild(p);
  row.appendChild(bubble);
  chatEl.appendChild(row);
  scrollBottom(false);
}

function renderFigures(images) {
  const wrap = div("figures");
  images.forEach((f, i) => {
    const fig = document.createElement("figure");
    if (i >= FIG_LIMIT) fig.classList.add("extra");
    const url = "/images/" + encodeURIComponent(f.file);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "fig-btn";
    btn.title = "点击放大";
    const img = document.createElement("img");
    img.src = url;
    img.alt = f.caption || f.file;
    img.loading = "lazy";
    // 图片加载会撑高内容；如果用户正在底部，重新贴到底部，避免最后一张卡片被裁掉
    img.addEventListener("load", () => scrollBottom(false));
    btn.appendChild(img);
    btn.addEventListener("click", () => openLightbox(f));
    fig.appendChild(btn);
    if (f.caption) {
      const cap = document.createElement("figcaption");
      cap.textContent = f.caption;
      fig.appendChild(cap);
    }
    wrap.appendChild(fig);
  });
  return wrap;
}

function renderSources(report) {
  const sources = report.sources || {};
  const keys = Object.keys(sources);
  if (!keys.length) return null;

  const used = new Set(report.citation_check?.used || []);
  // 被引用的来源排前面
  keys.sort((a, b) => Number(used.has(b)) - Number(used.has(a)));

  const box = div("sources");
  box.appendChild(div("section-title", `来源证据（${keys.length} 条）`));

  keys.forEach((key) => {
    const src = sources[key];
    const card = div("source-card" + (used.has(key) ? " cited" : ""));

    const head = div("source-head");
    head.appendChild(div("cite", `[${key}]`));
    head.appendChild(div("source-id", src.id || ""));
    head.appendChild(div("source-title", src.title || ""));
    card.appendChild(head);

    if (src.location) card.appendChild(div("source-loc", src.location));

    if (src.source && /^https?:\/\//.test(src.source)) {
      const link = document.createElement("a");
      link.href = src.source;
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = src.source;
      card.appendChild(link);
    }

    const images = src.images || [];
    if (images.length) {
      card.appendChild(renderFigures(images));
      if (images.length > FIG_LIMIT) {
        const more = document.createElement("button");
        more.type = "button";
        more.className = "more";
        more.textContent = `查看全部 ${images.length} 张配图`;
        more.addEventListener("click", () => {
          const figs = card.querySelector(".figures");
          const open = figs.classList.toggle("show-all");
          more.textContent = open ? `收起配图（仅显示前 ${FIG_LIMIT} 张）` : `查看全部 ${images.length} 张配图`;
        });
        card.appendChild(more);
      }
    }
    box.appendChild(card);
  });
  return box;
}

function renderTrace(report) {
  const trace = report.trace || [];
  if (!trace.length) return null;

  const details = document.createElement("details");
  details.className = "trace";
  const summary = document.createElement("summary");
  summary.textContent = `工具调用 trace（${trace.length} 次，点击展开参数与返回）`;
  details.appendChild(summary);

  trace.forEach((t, i) => {
    const item = div("trace-item");
    const head = div("trace-head");
    head.innerHTML = `#${i + 1} · round ${t.round ?? "-"} · <strong>${escapeHtml(t.tool)}</strong> · ` +
      `tool_call_id=${escapeHtml(t.tool_call_id || "-")} · ${t.ms ?? 0}ms`;
    item.appendChild(head);

    const argsLabel = div("trace-label", "arguments");
    const argsPre = document.createElement("pre");
    argsPre.textContent = JSON.stringify(t.arguments ?? {}, null, 2);
    item.appendChild(argsLabel);
    item.appendChild(argsPre);

    const resLabel = div("trace-label", "result");
    const resPre = document.createElement("pre");
    resPre.textContent = JSON.stringify(t.result ?? {}, null, 2);
    item.appendChild(resLabel);
    item.appendChild(resPre);
    details.appendChild(item);
  });
  return details;
}

function addAssistant(report, autoScroll = true) {
  const wasStick = stick;
  const row = div("row assistant");
  const bubble = div("bubble");

  const badges = div("badges");
  if (report.awaiting_info) {
    badges.appendChild(div("badge warn", "需要补充信息"));
  } else if (report.finish_reason === "answered") {
    badges.appendChild(div("badge ok", "已查证并答复"));
  }
  badges.appendChild(div("badge", `finish_reason=${report.finish_reason}`));
  bubble.appendChild(badges);

  const answer = div("answer");
  renderRich(answer, report.answer || "");
  bubble.appendChild(answer);

  const meta = [];
  meta.push(`rounds=${report.rounds}`);
  meta.push(`tool_calls=${report.tool_calls_used}`);
  const cc = report.citation_check || {};
  if (cc.used && cc.used.length) meta.push(`引用=${cc.used.map((k) => `[${k}]`).join(" ")}`);
  if (cc.unknown && cc.unknown.length) meta.push(`未知引用=${cc.unknown.map((k) => `[${k}]`).join(" ")}`);
  bubble.appendChild(div("meta", meta.join(" · ")));

  const sources = renderSources(report);
  if (sources) bubble.appendChild(sources);

  const trace = renderTrace(report);
  if (trace) bubble.appendChild(trace);

  row.appendChild(bubble);
  chatEl.appendChild(row);
  if (autoScroll) {
    scrollBottom(wasStick);
    if (!wasStick) updateToBottom();
  }
}

async function ask(question) {
  if (state.busy) return;
  state.busy = true;
  sendEl.disabled = true;
  sendEl.textContent = "查证中…";
  addUser(question);
  state.messages.push({ role: "user", content: question });
  saveState();

  const waiting = addWaiting();
  const started = Date.now();
  const timer = setInterval(() => {
    const sec = Math.round((Date.now() - started) / 1000);
    waiting.label.textContent = `正在查证… 已等待 ${sec}s（本地 CPU 推理约需 1~3 分钟）`;
  }, 1000);

  try {
    const resp = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, history: state.history }),
    });
    let data = {};
    try {
      data = await resp.json();
    } catch (_) {
      throw new Error(`HTTP ${resp.status} ${resp.statusText}`);
    }
    if (!resp.ok) {
      throw new Error(data.detail || `HTTP ${resp.status}`);
    }
    waiting.row.remove();
    // 用服务端返回的完整 dialogue 作为下一轮 history
    state.history = data.dialogue || [
      ...state.history,
      { role: "user", content: question },
      { role: "assistant", content: data.answer || "" },
    ];
    addAssistant(data);
    state.messages.push({ role: "assistant", report: data });
    saveState();
  } catch (err) {
    waiting.row.remove();
    addError(err && err.message ? err.message : String(err));
  } finally {
    clearInterval(timer);
    state.busy = false;
    sendEl.disabled = false;
    sendEl.textContent = "发送";
    inputEl.focus();
  }
}

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const question = inputEl.value.trim();
  if (!question || state.busy) return;
  inputEl.value = "";
  ask(question);
});

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

resetEl.addEventListener("click", () => {
  if (state.busy) return;
  state.history = [];
  state.messages = [];
  clearSavedState();
  showEmpty();
  inputEl.focus();
});

function restoreConversation() {
  const saved = loadSavedState();
  if (!saved || !saved.messages.length) {
    showEmpty();
    return;
  }
  state.history = saved.history;
  state.messages = saved.messages;
  chatEl.innerHTML = "";
  let lastReport = null;
  for (const m of state.messages) {
    if (m.role === "user") {
      addUser(m.content, false);
    } else if (m.role === "assistant" && m.report) {
      addAssistant(m.report, false);
      lastReport = m.report;
    }
  }
  if (!state.history.length && lastReport?.dialogue) {
    state.history = lastReport.dialogue;
  }
  requestAnimationFrame(() => scrollBottom(true));
}

toBottomEl.hidden = true;
restoreConversation();