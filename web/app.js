const state = {
  baseUrl: "",
  agents: [],
  activeAgentId: "",
  sessionId: "",
  userId: "piagent-local",
  abortController: null,
  isComposing: false,
  lastCompositionEndAt: 0,
};

const el = {
  baseUrlInput: document.querySelector("#baseUrlInput"),
  connectButton: document.querySelector("#connectButton"),
  sameOriginButton: document.querySelector("#sameOriginButton"),
  connectionState: document.querySelector("#connectionState"),
  agentCount: document.querySelector("#agentCount"),
  agentList: document.querySelector("#agentList"),
  userIdInput: document.querySelector("#userIdInput"),
  sessionIdInput: document.querySelector("#sessionIdInput"),
  newSessionButton: document.querySelector("#newSessionButton"),
  clearButton: document.querySelector("#clearButton"),
  messages: document.querySelector("#messages"),
  composer: document.querySelector("#composer"),
  messageInput: document.querySelector("#messageInput"),
  sendButton: document.querySelector("#sendButton"),
  stopButton: document.querySelector("#stopButton"),
  activeAgentName: document.querySelector("#activeAgentName"),
  eyebrow: document.querySelector("#eyebrow"),
  docsLink: document.querySelector("#docsLink"),
};

function sameOriginBase() {
  return window.location.origin;
}

function normalizeBaseUrl(value) {
  return (value || "").trim().replace(/\/+$/, "");
}

function randomId() {
  if (window.crypto && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `session-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function persist() {
  localStorage.setItem(
    "piagent-console",
    JSON.stringify({
      baseUrl: state.baseUrl,
      activeAgentId: state.activeAgentId,
      sessionId: state.sessionId,
      userId: state.userId,
    }),
  );
}

function restore() {
  const saved = JSON.parse(localStorage.getItem("piagent-console") || "{}");
  state.baseUrl = normalizeBaseUrl(saved.baseUrl || sameOriginBase());
  state.activeAgentId = saved.activeAgentId || "";
  state.sessionId = saved.sessionId || randomId();
  state.userId = saved.userId || "piagent-local";
  el.baseUrlInput.value = state.baseUrl;
  el.sessionIdInput.value = state.sessionId;
  el.userIdInput.value = state.userId;
  updateDocsLink();
}

function setConnection(kind, label) {
  el.connectionState.className = `status-dot is-${kind}`;
  el.eyebrow.textContent = label;
}

function updateDocsLink() {
  el.docsLink.href = `${state.baseUrl || sameOriginBase()}/docs`;
}

function enableComposer(enabled) {
  el.messageInput.disabled = !enabled;
  el.sendButton.disabled = !enabled;
}

function toast(message) {
  const existing = document.querySelector(".toast");
  if (existing) existing.remove();
  const node = document.createElement("div");
  node.className = "toast";
  node.textContent = message;
  document.body.appendChild(node);
  setTimeout(() => node.remove(), 5200);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function inlineMarkdown(value) {
  return escapeHtml(value)
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noreferrer">$1</a>')
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
}

function isTableSeparator(line) {
  const cells = splitTableRow(line);
  return cells.length > 1 && cells.every((cell) => /^:?-{3,}:?$/.test(cell.trim()));
}

function splitTableRow(line) {
  const trimmed = line.trim();
  if (!trimmed.includes("|")) return [];
  return trimmed.replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

function renderTable(rows) {
  const [head, , ...body] = rows;
  const headers = splitTableRow(head);
  const bodyRows = body.map(splitTableRow).filter((cells) => cells.length > 1);
  if (!headers.length || !bodyRows.length) return "";

  return `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>${headers.map((cell) => `<th>${inlineMarkdown(cell)}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${bodyRows
            .map((row) => `<tr>${headers.map((_, index) => `<td>${inlineMarkdown(row[index] || "")}</td>`).join("")}</tr>`)
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

function extractToolLogs(markdown) {
  const logs = [];
  const cleaned = String(markdown || "")
    .replace(/\b[a-zA-Z_][\w]*\([^)]*\)\s+completed in\s+[0-9.]+s\.?/g, (match) => {
      logs.push(match.trim());
      return "";
    })
    .replace(/[ \t]{2,}/g, " ")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
  return { cleaned, logs };
}

function renderToolLogs(logs) {
  if (!logs.length) return "";
  return `
    <details class="tool-log">
      <summary>执行记录 ${logs.length} 项</summary>
      <ul>${logs.map((log) => `<li>${escapeHtml(log)}</li>`).join("")}</ul>
    </details>
  `;
}

function renderMarkdown(markdown) {
  const lines = String(markdown || "").split("\n");
  const html = [];
  let inCode = false;
  let code = [];
  let list = [];
  let listType = "ul";

  function flushList() {
    if (!list.length) return;
    html.push(`<${listType}>${list.map((item) => `<li>${inlineMarkdown(item)}</li>`).join("")}</${listType}>`);
    list = [];
  }

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (line.trim().startsWith("```")) {
      if (inCode) {
        html.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
        code = [];
      } else {
        flushList();
      }
      inCode = !inCode;
      continue;
    }

    if (inCode) {
      code.push(line);
      continue;
    }

    if (index + 1 < lines.length && line.includes("|") && isTableSeparator(lines[index + 1])) {
      flushList();
      const tableRows = [line, lines[index + 1]];
      index += 2;
      while (index < lines.length && lines[index].trim().includes("|")) {
        tableRows.push(lines[index]);
        index += 1;
      }
      index -= 1;
      const tableHtml = renderTable(tableRows);
      if (tableHtml) {
        html.push(tableHtml);
        continue;
      }
    }

    if (/^\s*[-*]\s+/.test(line)) {
      if (list.length && listType !== "ul") flushList();
      listType = "ul";
      list.push(line.replace(/^\s*[-*]\s+/, ""));
      continue;
    }

    if (/^\s*\d+[.)]\s+/.test(line)) {
      if (list.length && listType !== "ol") flushList();
      listType = "ol";
      list.push(line.replace(/^\s*\d+[.)]\s+/, ""));
      continue;
    }

    flushList();
    if (!line.trim()) {
      continue;
    }
    if (line.startsWith("### ")) {
      html.push(`<h3>${inlineMarkdown(line.slice(4))}</h3>`);
    } else if (line.startsWith("## ")) {
      html.push(`<h2>${inlineMarkdown(line.slice(3))}</h2>`);
    } else if (line.startsWith("# ")) {
      html.push(`<h1>${inlineMarkdown(line.slice(2))}</h1>`);
    } else if (line.startsWith("> ")) {
      html.push(`<blockquote>${inlineMarkdown(line.slice(2))}</blockquote>`);
    } else {
      html.push(`<p>${inlineMarkdown(line)}</p>`);
    }
  }

  flushList();
  if (inCode) {
    html.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
  }
  return html.join("");
}

function clearEmptyState() {
  const empty = el.messages.querySelector(".empty-state");
  if (empty) empty.remove();
}

function addMessage(role, content = "") {
  clearEmptyState();
  const node = document.createElement("article");
  node.className = `message ${role}`;
  node.innerHTML = `
    <div class="avatar">${role === "user" ? "U" : "A"}</div>
    <div class="message-stack">
      <div class="bubble"></div>
      <div class="run-status" hidden></div>
    </div>
  `;
  updateMessage(node, content);
  el.messages.appendChild(node);
  el.messages.scrollTop = el.messages.scrollHeight;
  return node;
}

function updateMessage(node, content) {
  const { cleaned, logs } = extractToolLogs(content || "");
  node.querySelector(".bubble").innerHTML = renderMarkdown(cleaned || "...") + renderToolLogs(logs);
  el.messages.scrollTop = el.messages.scrollHeight;
}

function toolDisplayName(toolName) {
  const names = {
    get_system_health_summary: "读取系统健康概览",
    get_cpu_load: "读取 CPU 负载",
    get_memory_usage: "读取内存使用",
    get_disk_usage: "读取磁盘使用",
    get_system_uptime: "读取运行时间",
    get_cpu_temperature: "读取 CPU 温度",
    get_network_summary: "读取网络状态",
    get_process_summary: "读取进程概览",
    get_mihomo_proxy_status: "读取代理状态",
    list_mihomo_proxies: "读取代理节点",
    test_mihomo_proxy_delay: "测试代理延迟",
    switch_mihomo_proxy: "切换代理节点",
    generate_pi_systemd_deployment_draft: "生成 systemd 部署草稿",
  };
  return names[toolName] || toolName || "执行工具";
}

function toolStatusText(tool) {
  const toolName = tool?.tool_name;
  const args = tool?.tool_args || {};
  if (toolName === "test_mihomo_proxy_delay") {
    const query = args.query || "当前";
    const limit = args.limit ? `，最多 ${args.limit} 个` : "";
    return `正在测速：${query}节点${limit}`;
  }
  if (toolName === "list_mihomo_proxies") {
    const keyword = args.keyword ? `（${args.keyword}）` : "";
    return `正在读取代理节点${keyword}`;
  }
  if (toolName === "switch_mihomo_proxy") {
    return `正在切换代理：${args.query || "目标节点"}`;
  }
  return `正在${toolDisplayName(toolName)}`;
}

function paintRunStatus(controller) {
  const seconds = Math.max(1, Math.round((Date.now() - controller.startedAt) / 1000));
  controller.status.hidden = false;
  controller.status.innerHTML = `
    <span class="pulse"></span>
    <span>${escapeHtml(controller.message)} · ${seconds}s</span>
  `;
}

function setRunStatus(controller, message) {
  if (!controller || !message) return;
  controller.message = message;
  paintRunStatus(controller);
}

function updateRunStatusFromEvent(controller, eventName, payload, text) {
  const event = eventName || payload?.event;
  if (event === "RunStarted") {
    setRunStatus(controller, "已收到请求");
  } else if (event === "ModelRequestStarted") {
    setRunStatus(controller, "模型正在分析问题");
  } else if (event === "ModelRequestCompleted") {
    setRunStatus(controller, "模型分析完成");
  } else if (event === "ToolCallStarted") {
    setRunStatus(controller, toolStatusText(payload?.tool));
  } else if (event === "ToolCallCompleted") {
    setRunStatus(controller, `${toolDisplayName(payload?.tool?.tool_name)}完成，正在整理结果`);
  } else if (event === "RunContent" && text) {
    setRunStatus(controller, "正在生成回答");
  } else if (event === "RunCompleted") {
    setRunStatus(controller, "回答完成");
  }
}

function startRunStatus(node) {
  const status = node.querySelector(".run-status");
  const controller = {
    message: "正在发送请求",
    startedAt: Date.now(),
    status,
    timer: 0,
  };
  paintRunStatus(controller);
  controller.timer = window.setInterval(() => paintRunStatus(controller), 1000);
  return controller;
}

function stopRunStatus(controller) {
  if (!controller) return;
  window.clearInterval(controller.timer);
  const status = controller.status;
  status.hidden = true;
  status.innerHTML = "";
}

function renderAgents() {
  el.agentCount.textContent = String(state.agents.length);
  el.agentList.innerHTML = "";

  if (!state.agents.length) {
    const empty = document.createElement("div");
    empty.className = "agent-meta";
    empty.textContent = "暂无可用 Agent";
    el.agentList.appendChild(empty);
    return;
  }

  state.agents.forEach((agent) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `agent-item ${agent.id === state.activeAgentId ? "is-active" : ""}`;
    button.innerHTML = `
      <span class="agent-name">${escapeHtml(agent.name || agent.id)}</span>
      <span class="agent-meta">${escapeHtml(agent.id)} · ${escapeHtml(modelLabel(agent))}</span>
    `;
    button.addEventListener("click", () => {
      state.activeAgentId = agent.id;
      persist();
      renderAgents();
      updateActiveAgent();
    });
    el.agentList.appendChild(button);
  });
}

function modelLabel(agent) {
  const model = agent.model || {};
  return [model.provider, model.model || model.id || model.name].filter(Boolean).join(" / ") || "model";
}

function updateActiveAgent() {
  const agent = state.agents.find((item) => item.id === state.activeAgentId);
  el.activeAgentName.textContent = agent ? agent.name || agent.id : "选择一个 Agent";
  enableComposer(Boolean(agent));
}

async function connect() {
  state.baseUrl = normalizeBaseUrl(el.baseUrlInput.value || sameOriginBase());
  updateDocsLink();
  setConnection("idle", "连接中");
  enableComposer(false);

  try {
    const healthResponse = await fetch(`${state.baseUrl}/health`, { cache: "no-store" });
    if (!healthResponse.ok) {
      throw new Error(`健康检查失败：HTTP ${healthResponse.status}`);
    }
    const agentsResponse = await fetch(`${state.baseUrl}/agents`, { cache: "no-store" });
    if (!agentsResponse.ok) {
      throw new Error(`获取 Agent 失败：HTTP ${agentsResponse.status}`);
    }
    state.agents = await agentsResponse.json();
    if (!state.agents.some((agent) => agent.id === state.activeAgentId)) {
      state.activeAgentId = state.agents[0]?.id || "";
    }
    setConnection("online", `已连接 ${state.baseUrl}`);
    persist();
    renderAgents();
    updateActiveAgent();
  } catch (error) {
    state.agents = [];
    renderAgents();
    updateActiveAgent();
    setConnection("error", "连接失败");
    toast(error.message || "连接失败");
  }
}

function setRunning(running) {
  el.stopButton.disabled = !running;
  el.sendButton.disabled = running || !state.activeAgentId;
  el.messageInput.disabled = running || !state.activeAgentId;
}

function extractText(payload) {
  if (!payload) return "";
  if (typeof payload === "string") return payload;
  if (typeof payload.content === "string") return payload.content;
  if (Array.isArray(payload.content)) {
    return payload.content.map(extractText).join("");
  }
  if (typeof payload.delta === "string") return payload.delta;
  if (payload.message) return extractText(payload.message);
  if (payload.response) return extractText(payload.response);
  if (payload.output) return extractText(payload.output);
  if (payload.choices?.[0]?.delta?.content) return payload.choices[0].delta.content;
  return "";
}

function captureSession(payload) {
  if (payload?.session_id && payload.session_id !== state.sessionId) {
    state.sessionId = payload.session_id;
    el.sessionIdInput.value = state.sessionId;
    persist();
  }
}

async function readStream(response, assistantNode, statusController) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let answer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";

    for (const chunk of chunks) {
      const eventName = chunk
        .split("\n")
        .find((line) => line.startsWith("event:"))
        ?.slice(6)
        .trim();
      const dataLines = chunk
        .split("\n")
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim());
      if (!dataLines.length) continue;
      const raw = dataLines.join("\n");
      if (raw === "[DONE]") continue;

      try {
        const payload = JSON.parse(raw);
        captureSession(payload);
        const text = extractText(payload);
        updateRunStatusFromEvent(statusController, eventName, payload, text);
        if (text) {
          if (text.startsWith(answer)) {
            answer = text;
          } else if (!answer.endsWith(text)) {
            answer += text;
          }
          updateMessage(assistantNode, answer);
        }
      } catch {
        answer += raw;
        setRunStatus(statusController, "正在接收响应");
        updateMessage(assistantNode, answer);
      }
    }
  }

  if (!answer.trim()) {
    updateMessage(assistantNode, "运行完成，但没有收到文本内容。");
  }
}

async function sendMessage(event) {
  event.preventDefault();
  const message = el.messageInput.value.trim();
  if (!message || !state.activeAgentId) return;

  state.userId = el.userIdInput.value.trim() || "piagent-local";
  state.sessionId = el.sessionIdInput.value.trim() || randomId();
  el.sessionIdInput.value = state.sessionId;
  persist();

  addMessage("user", message);
  const assistantNode = addMessage("assistant", "");
  const statusController = startRunStatus(assistantNode);
  el.messageInput.value = "";
  resizeTextarea();
  state.abortController = new AbortController();
  setRunning(true);

  try {
    const form = new FormData();
    form.append("message", message);
    form.append("stream", "true");
    form.append("session_id", state.sessionId);
    form.append("user_id", state.userId);

    const response = await fetch(`${state.baseUrl}/agents/${encodeURIComponent(state.activeAgentId)}/runs`, {
      method: "POST",
      body: form,
      signal: state.abortController.signal,
      headers: { Accept: "text/event-stream, application/json" },
    });

    if (!response.ok) {
      const text = await response.text();
      throw new Error(text || `运行失败：HTTP ${response.status}`);
    }

    if ((response.headers.get("content-type") || "").includes("text/event-stream")) {
      await readStream(response, assistantNode, statusController);
    } else {
      const payload = await response.json();
      captureSession(payload);
      updateRunStatusFromEvent(statusController, payload.event, payload, extractText(payload));
      updateMessage(assistantNode, extractText(payload) || JSON.stringify(payload, null, 2));
    }
  } catch (error) {
    if (error.name === "AbortError") {
      updateMessage(assistantNode, "已停止。");
    } else {
      updateMessage(assistantNode, `请求失败：${error.message || error}`);
    }
  } finally {
    stopRunStatus(statusController);
    state.abortController = null;
    setRunning(false);
    el.messageInput.focus();
  }
}

function resizeTextarea() {
  el.messageInput.style.height = "auto";
  el.messageInput.style.height = `${Math.min(el.messageInput.scrollHeight, 180)}px`;
}

function shouldSubmitFromKeydown(event) {
  const compositionRecentlyEnded = Date.now() - state.lastCompositionEndAt < 120;
  if (state.isComposing || event.isComposing || event.keyCode === 229 || compositionRecentlyEnded) {
    return false;
  }
  return event.key === "Enter" && !event.shiftKey;
}

el.connectButton.addEventListener("click", connect);
el.sameOriginButton.addEventListener("click", () => {
  el.baseUrlInput.value = sameOriginBase();
  connect();
});
el.newSessionButton.addEventListener("click", () => {
  state.sessionId = randomId();
  el.sessionIdInput.value = state.sessionId;
  persist();
  toast("已创建新会话");
});
el.clearButton.addEventListener("click", () => {
  el.messages.innerHTML = "";
  addMessage("assistant", "会话屏幕已清空，当前 Session ID 保持不变。");
});
el.stopButton.addEventListener("click", () => {
  if (state.abortController) state.abortController.abort();
});
el.composer.addEventListener("submit", sendMessage);
el.messageInput.addEventListener("input", resizeTextarea);
el.messageInput.addEventListener("compositionstart", () => {
  state.isComposing = true;
});
el.messageInput.addEventListener("compositionend", () => {
  state.isComposing = false;
  state.lastCompositionEndAt = Date.now();
});
el.messageInput.addEventListener("keydown", (event) => {
  if (shouldSubmitFromKeydown(event)) {
    event.preventDefault();
    el.composer.requestSubmit();
  }
});
el.userIdInput.addEventListener("change", () => {
  state.userId = el.userIdInput.value.trim() || "piagent-local";
  persist();
});
el.sessionIdInput.addEventListener("change", () => {
  state.sessionId = el.sessionIdInput.value.trim() || randomId();
  el.sessionIdInput.value = state.sessionId;
  persist();
});

restore();
renderAgents();
connect();
