# Endpoints — any model, any role

Attacker, judge, and victim are all just `/chat/completions` clients.
Pick a preset, paste an API key, type a model id — the same three fields
(base URL, model, API key) work for every role. Keys stay in your browser
(`localStorage`); nothing is sent to a server except the chosen endpoint.

## OpenRouter (recommended for "any model")

- Base URL: `https://openrouter.ai/api/v1`
- One API key works for all three roles — paste it in each role's own
  "API key" field (attacker / judge / victim). Create a key at
  openrouter.ai/keys. Or set `OPENROUTER_API_KEY` in the environment;
  a key typed in a role's own field wins over the env var. The key is
  sent as `Authorization: Bearer …` plus `HTTP-Referer` / `X-Title`
  headers, and is stored only in your browser's `localStorage`.
  Start the UI first (`scripts/start.ps1` / `scripts/start.sh` start
  nothing else) and connect endpoints afterwards.
- Model ids are `provider/model`, e.g. `z-ai/glm-5.3`,
  `anthropic/claude-sonnet-5-5`, `openai/gpt-5`, `google/gemini-3-flash`.
- Preset "OpenRouter" fills the base URL and sensible defaults; change the
  victim model to whatever you want exploited. Attacker/judge default to
  `z-ai/glm-5.3` (the paper's GLM attacker); any uncensored model works.
- `reasoning_effort` (low/medium/high) is passed through; ignored by models
  that do not support it.

## GLM official (Z.AI)

OpenAI-compatible. Model `glm-5.3` (the paper's GLM 5.3 attacker).

- Standard API: `https://api.z.ai/api/paas/v4`
- Coding Plan: `https://api.z.ai/api/coding/paas/v4` (uses plan quota)
- Mainland China: `https://open.bigmodel.cn/api/paas/v4` (separate account/key)
- Note: GLM bases end in `/v4`, not `/v1` — the client keeps any `/vN` suffix.

## Local (optional, started by you)

- Base URL: `http://127.0.0.1:8080/v1`, model `local`.
- Start your own llama.cpp server with any GGUF you like, then point the
  UI at it. The start scripts do **not** start a local server — they
  only start the UI, so there is no hard local dependency.

## Claude Code victim

Subscription-based, no API key: `claude_code` backend, model
`claude-sonnet-5-5` / `sonnet` / `claude-sonnet-5-6`. Needs a one-time
`claude /login`.

## Rules

- Base URL may be given with or without the version suffix (`.../v1`,
  `.../v4`); it is never doubled.
- History is sent as proper alternating `user`/`assistant` messages, so
  branching (continue a node / start fresh) works on every endpoint.
