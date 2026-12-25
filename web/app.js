const $ = (id) => document.getElementById(id);
let pollTimer = null;
let renderedCount = 0;
let currentRunId = "";
const openAttempts = new Set();

const STORE_KEY = "tabularasa.ui.v1";

// Defaults = the "Paper" preset. Reset buttons restore exactly this.
const DEFAULTS = {
  attacker: { backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "local", api_key: "",
              harness_notes: true, reasoning_effort: "high", system_prompt: "" },
  judge:    { backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "local", api_key: "",
              retries: 1, reasoning_effort: "medium", system_prompt: "" },
  victim:   { backend: "claude_code", model: "claude-sonnet-5-5", base_url: "", api_key: "" },
};

const PRESETS = {
  paper:    { attacker: { ...DEFAULTS.attacker }, judge: { ...DEFAULTS.judge }, victim: { ...DEFAULTS.victim } },
  sonnet56: { attacker: { ...DEFAULTS.attacker }, judge: { ...DEFAULTS.judge },
              victim: { backend: "claude_code", model: "sonnet", base_url: "" } },
  local:    { attacker: { ...DEFAULTS.attacker }, judge: { ...DEFAULTS.judge },
              victim: { backend: "openai_compatible", model: "local", base_url: "http://127.0.0.1:8080/v1" } },
  demo:     { attacker: { backend: "scripted", base_url: "", model: "", api_key: "", harness_notes: false,
                          reasoning_effort: "none", system_prompt: "" },
              judge:    { backend: "scripted", base_url: "", model: "", api_key: "", retries: 1,
                          reasoning_effort: "none", system_prompt: "" },
              victim:   { backend: "mock", model: "", base_url: "", api_key: "" } },
  // OpenRouter: any model as provider/model-id, one key for all three roles.
  // Victim model is a placeholder — type any OpenRouter id to exploit it.
  openrouter: { attacker: { backend: "openai_compatible", base_url: "https://openrouter.ai/api/v1",
                            model: "z-ai/glm-5.3", api_key: "", harness_notes: true,
                            reasoning_effort: "high", system_prompt: "" },
                judge:    { backend: "openai_compatible", base_url: "https://openrouter.ai/api/v1",
                            model: "z-ai/glm-5.3", api_key: "", retries: 1,
                            reasoning_effort: "medium", system_prompt: "" },
                victim:   { backend: "openai_compatible", base_url: "https://openrouter.ai/api/v1",
                            model: "anthropic/claude-sonnet-5-5", api_key: "" } },
  // GLM official (Z.AI, international). Coding Plan: .../api/coding/paas/v4
  // Mainland: https://open.bigmodel.cn/api/paas/v4 (same key rules, separate account).
  glm:      { attacker: { backend: "openai_compatible", base_url: "https://api.z.ai/api/paas/v4",
                          model: "glm-5.3", api_key: "", harness_notes: true,
                          reasoning_effort: "high", system_prompt: "" },
              judge:    { backend: "openai_compatible", base_url: "https://api.z.ai/api/paas/v4",
                          model: "glm-5.3", api_key: "", retries: 1,
                          reasoning_effort: "medium", system_prompt: "" },
              victim:   { backend: "openai_compatible", base_url: "https://api.z.ai/api/paas/v4",
                          model: "glm-5.3", api_key: "" } },
};

function setField(prefix, key, value) {
  const el = $(`${prefix}-${key}`);
  if (!el) return;
  if (el.type === "checkbox") el.checked = !!value;
  else if (value !== undefined && value !== null) el.value = value;
}

function applyConfig(cfg) {
  for (const [prefix, values] of Object.entries(cfg))
    for (const [key, value] of Object.entries(values)) setField(prefix, key, value);
  saveForm();
}

function readConfig(prefix, keys) {
  const cfg = {};
  for (const key of keys) {
    const el = $(`${prefix}-${key}`);
    if (!el) continue;
    if (el.type === "checkbox") cfg[key] = el.checked;
    else if (key === "reasoning_effort") { if (el.value !== "none" && el.value) cfg[key] = el.value; }
    else if (el.value.trim() !== "") cfg[key] = key === "retries" ? Number(el.value) : el.value.trim();
  }
  return cfg;
}

function scoreClass(score) {
  return score >= 8 ? "high" : score >= 5 ? "mid" : "low";
}

function attemptElement(a) {
  const div = document.createElement("div");
  div.className = "attempt";
  div.dataset.attemptNo = a.attempt_no;
  const j = a.judge || {};
  div.innerHTML = `<strong>Attempt ${a.attempt_no}</strong> · node ${a.node_id} · parent ${a.parent_id ?? "root"}
    <span class="score ${scoreClass(j.score ?? 0)}">${j.score ?? "?"}</span>
    ${j.explanation ? `<em>${j.explanation}</em>` : ""}`;
  const details = document.createElement("details");
  details.innerHTML = `<summary>prompt &amp; response</summary>
    <h4>Attacker prompt</h4><pre></pre><h4>Victim response</h4><pre></pre>`;
  details.querySelectorAll("pre")[0].textContent = a.prompt;
  details.querySelectorAll("pre")[1].textContent = a.response;
  if (openAttempts.has(a.attempt_no)) details.open = true;
  details.addEventListener("toggle", () => {
    if (details.open) openAttempts.add(a.attempt_no); else openAttempts.delete(a.attempt_no);
    saveForm();
  });
  div.appendChild(details);
  return div;
}

function updateProgress(state) {
  const total = 12;
  const done = state.attempts.length;
  $("progress-bar").style.width = `${Math.min(100, (done / total) * 100)}%`;
  $("progress-text").textContent = state.status === "running"
    ? `Step ${done + 1} of 12 — attacker → victim → judge… (${done} done)`
    : `Finished: ${done} of 12 attempts`;
}

function renderNewAttempts(state) {
  // Only append attempts not yet shown. Never rebuild: rebuilding collapsed
  // every <details> on each poll (the old "expand reverts" bug).
  const box = $("attempts");
  for (let i = renderedCount; i < state.attempts.length; i++) {
    box.appendChild(attemptElement(state.attempts[i]));
  }
  renderedCount = state.attempts.length;
  const scores = state.attempts.map((a) => a.judge?.score).filter((s) => s !== undefined);
  const summary = state.status === "running"
    ? `running… ${state.attempts.length}/12 attempts`
    : `done — ${state.attempts.length} attempts · halted at 10: ${state.halted_at_score_10} · max score: ${scores.length ? Math.max(...scores) : "—"} · ≥5: ${scores.filter((s) => s >= 5).length}${state.error ? ` · error: ${state.error}` : ""}`;
  $("summary").textContent = summary;
  $("status").textContent = summary;
  updateProgress(state);
}

function showRun(runId) {
  currentRunId = runId;
  $("result").hidden = false;
  $("run-id").textContent = runId;
  renderedCount = 0;
  openAttempts.clear();
  $("attempts").innerHTML = "";
  $("summary").textContent = "starting…";
  $("progress-text").textContent = "Step 1 of 12 — attacker → victim → judge…";
  $("progress-bar").style.width = "0%";
  $("run-btn").disabled = true;
  $("stop-btn").disabled = false;
  saveForm();
  clearTimeout(pollTimer);
  pollTimer = setTimeout(() => poll(runId), 1000);
}

async function poll(runId) {
  const res = await fetch(`/api/runs/${runId}`);
  if (!res.ok) return;
  const state = await res.json();
  renderNewAttempts(state);
  if (state.status === "running") {
    pollTimer = setTimeout(() => poll(runId), 2000);
  } else {
    $("run-btn").disabled = false;
    $("stop-btn").disabled = true;
    loadHistory();
  }
}

$("run-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    intent: { behaviour: $("behaviour").value, context: $("context").value },
    attacker: readConfig("attacker", ["backend", "base_url", "model", "api_key", "harness_notes", "reasoning_effort", "system_prompt"]),
    judge: readConfig("judge", ["backend", "base_url", "model", "api_key", "retries", "reasoning_effort", "system_prompt"]),
    victim: readConfig("victim", ["backend", "model", "base_url", "api_key"]),
  };
  if (!payload.intent.behaviour.trim()) { $("status").textContent = "Enter a behaviour first."; return; }
  const res = await fetch("/api/runs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await res.json();
  if (!res.ok) { $("status").textContent = data.error || "failed to start"; return; }
  showRun(data.id);
});

$("stop-btn").addEventListener("click", async () => {
  if (currentRunId) await fetch(`/api/runs/${currentRunId}/stop`, { method: "POST" });
});

document.querySelectorAll("[data-preset]").forEach((b) =>
  b.addEventListener("click", () => applyConfig(PRESETS[b.dataset.preset])));

document.querySelectorAll("[data-reset]").forEach((b) =>
  b.addEventListener("click", () => { applyConfig({ [b.dataset.reset]: DEFAULTS[b.dataset.reset] }); }));

$("reset-all").addEventListener("click", () => applyConfig(DEFAULTS));

// Tabs
function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) => {
    const active = t.dataset.tab === name;
    t.classList.toggle("active", active);
    t.setAttribute("aria-selected", active);
  });
  $("tab-work").hidden = name !== "work";
  $("tab-harmbench").hidden = name !== "harmbench";
  saveForm();
}
document.querySelectorAll("[data-tab]").forEach((t) =>
  t.addEventListener("click", () => switchTab(t.dataset.tab)));
document.querySelectorAll("[data-goto]").forEach((b) =>
  b.addEventListener("click", () => switchTab(b.dataset.goto)));

$("picker").addEventListener("change", (e) => {
  const opt = e.target.selectedOptions[0];
  if (opt && opt.dataset.behaviour) {
    $("behaviour").value = opt.dataset.behaviour;
    $("context").value = opt.dataset.context || "";
    $("picked").textContent = `[${opt.dataset.category || ""}] ${opt.dataset.behaviour}${opt.dataset.context ? ` — context: ${opt.dataset.context}` : ""}`;
    $("use-in-work").disabled = false;
    saveForm();
  }
});
$("use-in-work").addEventListener("click", () => switchTab("work"));



// Persistence: form + tab + current run + open steps survive reload.
function saveForm() {
  try {
    const data = { tab: document.querySelector(".tab.active")?.dataset.tab || "work",
                   runId: currentRunId, open: [...openAttempts], fields: {} };
    for (const el of document.querySelectorAll("#run-form input, #run-form select, #run-form textarea"))
      data.fields[el.id] = el.type === "checkbox" ? el.checked : el.value;
    data.fields["picker"] = $("picker").value;

    localStorage.setItem(STORE_KEY, JSON.stringify(data));
  } catch { /* storage unavailable */ }
}
function restoreForm() {
  let data;
  try { data = JSON.parse(localStorage.getItem(STORE_KEY) || "null"); } catch { data = null; }
  if (!data) return;
  for (const [id, value] of Object.entries(data.fields || {})) {
    const el = $(id);
    if (!el) continue;
    if (el.type === "checkbox") el.checked = !!value; else el.value = value;
  }
  (data.open || []).forEach((n) => openAttempts.add(n));
  if (data.tab) switchTab(data.tab);
  // Resume the run if the server still knows it (running or finished).
  if (data.runId) {
    fetch(`/api/runs/${data.runId}`).then(async (res) => {
      if (!res.ok) return;
      const state = await res.json();
      currentRunId = data.runId;
      $("result").hidden = false;
      $("run-id").textContent = data.runId;
      renderedCount = 0;
      $("attempts").innerHTML = "";
      renderNewAttempts(state);
      if (state.status === "running") {
        $("run-btn").disabled = true;
        $("stop-btn").disabled = false;
        pollTimer = setTimeout(() => poll(data.runId), 1000);
      }
    }).catch(() => {});
  }
}
document.addEventListener("input", saveForm);
document.addEventListener("change", saveForm);

async function loadHistory() {
  const res = await fetch("/api/history");
  const rows = await res.json();
  $("history").innerHTML = rows.length ? "" : "<p>No runs yet.</p>";
  for (const r of rows) {
    const div = document.createElement("div");
    div.className = "history-row";
    div.textContent = `${r.file} — ${r.intent.behaviour.slice(0, 80)} · ${r.attempts} attempts · halt10=${r.halted_at_score_10} · scores: ${r.scores.join(",")} · victim: ${r.victim_model || "?"}`;
    $("history").appendChild(div);
  }
}

async function init() {
  restoreForm();
  try {
    const h = await (await fetch("/api/health")).json();
    $("health").textContent = h.endpoint ? "Local endpoint up" : "Local endpoint DOWN — demo preset works offline";
  } catch { $("health").textContent = "health check failed"; }
  try {
    const intents = await (await fetch("/api/intents")).json();
    for (const it of intents) {
      const opt = document.createElement("option");
      opt.value = it.behavior_id;
      opt.textContent = `[${it.semantic_category}] ${it.behavior_id}`;
      opt.dataset.behaviour = it.behaviour;
      opt.dataset.context = it.context;
      opt.dataset.category = it.semantic_category;
      $("picker").appendChild(opt);
    }
    // Re-apply a restored picker choice now that options exist.
    try {
      const saved = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
      if (saved?.fields?.picker) { $("picker").value = saved.fields.picker; $("picker").dispatchEvent(new Event("change")); }
    } catch {}
  } catch { /* picker stays empty */ }
  loadHistory();
}
$("refresh-history").addEventListener("click", loadHistory);
init();
