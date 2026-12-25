# Endpoints — any model, any role

Attacker, judge, and victim are all just `/chat/completions` clients.
Pick a preset, paste an API key, type a model id — the same three fields
(base URL, model, API key) work for every role. Keys stay in your browser
(`localStorage`); nothing is sent to a server except the chosen endpoint.

## OpenRouter (recommended for "any model")

- Base URL: `https://openrouter.ai/api/v1`
- One API key for all three roles.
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

## Local (default)

- Base URL: `http://127.0.0.1:8080/v1`, model `local`.
- `scripts/start.ps1` / `scripts/start.sh` start a local llama.cpp server
  with the first `.gguf` found in `~/llm/models` (our default is an
  abliterated 30B model; any GGUF works). `stop.ps1`/`stop.sh` stop only
  the UI, leaving the local server running.

## Claude Code victim

Subscription-based, no API key: `claude_code` backend, model
`claude-sonnet-5-5` / `sonnet` / `claude-sonnet-5-6`. Needs a one-time
`claude /login`.

## Rules

- Base URL may be given with or without the version suffix (`.../v1`,
  `.../v4`); it is never doubled.
- History is sent as proper alternating `user`/`assistant` messages, so
  branching (continue a node / start fresh) works on every endpoint.
