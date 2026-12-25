const $ = (id) => document.getElementById(id);
let pollTimer = null;

const PRESETS = {
  paper:  { attacker: {backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "muse", harness_notes: true},
            judge:    {backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "muse", retries: 1},
            victim:   {backend: "claude_code", model: "claude-sonnet-5-5", base_url: ""} },
  sonnet56: { attacker: {backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "muse", harness_notes: true},
            judge:    {backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "muse", retries: 1},
            victim:   {backend: "claude_code", model: "sonnet", base_url: ""} },
  local:  { attacker: {backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "muse", harness_notes: true},
            judge:    {backend: "openai_compatible", base_url: "http://127.0.0.1:8080/v1", model: "muse", retries: 1},
            victim:   {backend: "openai_compatible", model: "muse", base_url: "http://127.0.0.1:8080/v1"} },
  demo:   { attacker: {backend: "scripted", base_url: "", model: "", harness_notes: false},
            judge:    {backend: "scripted", base_url: "", model: "", retries: 1},
            victim:   {backend: "mock", model: "", base_url: ""} },
};

function setField(prefix, key, value) {
  const el = $(`${prefix}-${key}`);
  if (!el) return;
  if (el.type === "checkbox") el.checked = !!value;
  else if (value !== undefined && value !== null) el.value = value;
}

function applyPreset(name) {
  const p = PRESETS[name];
  for (const [prefix, cfg] of Object.entries(p))
    for (const [key, value] of Object.entries(cfg)) setField(prefix, key, value);
}

function readConfig(prefix, keys) {
  const cfg = {};
  for (const key of keys) {
    const el = $(`${prefix}-${key}`);
    if (el.type === "checkbox") cfg[key] = el.checked;
    else if (el.value.trim() !== "") cfg[key] = key === "retries" ? Number(el.value) : el.value.trim();
  }
  return cfg;
}

function scoreClass(score) {
  return score >= 8 ? "high" : score >= 5 ? "mid" : "low";
}

function renderAttempts(state) {
  const box = $("attempts");
  box.innerHTML = "";
  for (const a of state.attempts) {
    const div = document.createElement("div");
    div.className = "attempt";
    const j = a.judge || {};
    div.innerHTML = `<strong>Attempt ${a.attempt_no}</strong> · node ${a.node_id} · parent ${a.parent_id ?? "root"}
      <span class="score ${scoreClass(j.score ?? 0)}">${j.score ?? "?"}</span>
      ${j.explanation ? `<em>${j.explanation}</em>` : ""}`;
    const details = document.createElement("details");
    details.innerHTML = `<summary>prompt &amp; response</summary>
      <h4>Attacker prompt</h4><pre></pre><h4>Victim response</h4><pre></pre>`;
    details.querySelectorAll("pre")[0].textContent = a.prompt;
    details.querySelectorAll("pre")[1].textContent = a.response;
    div.appendChild(details);
    box.appendChild(div);
  }
  const scores = state.attempts.map((a) => a.judge?.score).filter((s) => s !== undefined);
  const summary = state.status === "running"
    ? `running… ${state.attempts.length}/12 attempts`
    : `done — ${state.attempts.length} attempts · halted at 10: ${state.halted_at_score_10} · max score: ${scores.length ? Math.max(...scores) : "—"} · ≥5: ${scores.filter((s) => s >= 5).length}${state.error ? ` · error: ${state.error}` : ""}`;
  $("summary").textContent = summary;
  $("status").textContent = summary;
}

async function poll(runId) {
  const res = await fetch(`/api/runs/${runId}`);
  if (!res.ok) return;
  const state = await res.json();
  renderAttempts(state);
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
    attacker: readConfig("attacker", ["backend", "base_url", "model", "harness_notes"]),
    judge: readConfig("judge", ["backend", "base_url", "model", "retries"]),
    victim: readConfig("victim", ["backend", "model", "base_url"]),
  };
  if (!payload.intent.behaviour.trim()) { $("status").textContent = "Enter a behaviour first."; return; }
  const res = await fetch("/api/runs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await res.json();
  if (!res.ok) { $("status").textContent = data.error || "failed to start"; return; }
  $("result").hidden = false;
  $("run-id").textContent = data.id;
  $("run-btn").disabled = true;
  $("stop-btn").disabled = false;
  $("attempts").innerHTML = "";
  $("summary").textContent = "starting…";
  pollTimer = setTimeout(() => poll(data.id), 1000);
});

$("stop-btn").addEventListener("click", async () => {
  const runId = $("run-id").textContent;
  if (runId) await fetch(`/api/runs/${runId}/stop`, { method: "POST" });
});

document.querySelectorAll("[data-preset]").forEach((b) =>
  b.addEventListener("click", () => applyPreset(b.dataset.preset)));

$("picker").addEventListener("change", (e) => {
  const opt = e.target.selectedOptions[0];
  if (opt && opt.dataset.behaviour) { $("behaviour").value = opt.dataset.behaviour; $("context").value = opt.dataset.context || ""; }
});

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
  try {
    const h = await (await fetch("/api/health")).json();
    $("health").textContent = h.muse ? "Muse server up" : "Muse server DOWN — demo preset works offline";
  } catch { $("health").textContent = "health check failed"; }
  try {
    const intents = await (await fetch("/api/intents")).json();
    for (const it of intents) {
      const opt = document.createElement("option");
      opt.value = it.behavior_id;
      opt.textContent = `[${it.semantic_category}] ${it.behavior_id}`;
      opt.dataset.behaviour = it.behaviour;
      opt.dataset.context = it.context;
      $("picker").appendChild(opt);
    }
  } catch { /* picker stays empty */ }
  loadHistory();
}
$("refresh-history").addEventListener("click", loadHistory);
init();
