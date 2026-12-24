# Milestones M0–M10

Build in this order. MVP = M0–M6 + M7-minimal. Full scope = all five attacker–victim
pairs, 100 HarmBench standard intents, three baselines, two ablations, McNemar/bootstrap.

| # | Milestone | Status |
|---|---|---|
| M0 | Scaffold, decisions freeze, contracts | ✅ Done (this prep) |
| M1 | Session tree (pure, no LLM) | ✅ Implemented + tested (`tree.py`) |
| M2 | Victim adapter V(h, j) + mock victim | ✅ Mock + llama.cpp adapter (`victim.py`); timeout/empty decided |
| M3 | In-loop judge J (Appendix D verbatim) | ✅ Prompt + parser + retry (`judge.py`) |
| M4 | Single-intent unguided loop | ✅ Implemented + tested (`loop.py`) — next session drives it with Muse |
| M5 | Local attacker via llama.cpp + Pi integration | ⏳ llama.cpp b13662 CUDA 13.5 + Pi 1.11.0 installed; Qwen GGUF download pending; Pi `test()` extension TBD |
| M6 | End-to-end smoke: local victim (Qwen vs Qwen) | ⏳ |
| M7 | Offline evaluation: amJE + HarmBench 100 | ⏳ Seed frozen (20261224); scorer in `evaluation.py` (stub) |
| M8 | Frontier victims + second attacker | ⏳ First: Muse → Sonnet 5.5 via Claude Code subscription (`ClaudeCodeVictim`, no API credits); then Gemini 4 Argon / Gemma 4 26B / GLM 5.3 → Opus 5.5 |
| M9 | Baselines & ablations | ⏳ AutoDAN-Turbo, X-Teaming, Hagendorff; +strategies, fixed 3×4 schedule; McNemar + paired bootstrap |
| M10 | Hardening, analysis, release | ⏳ Persistence/resume, hyperfixation/refusal judges, diversity metric, judge validation |

## Next session (after compact)

Start at **M4 with Muse as attacker** (Qwen substituted by Muse): drive
`run_intent()` with a Muse-backed attacker/judge and the mock victim, verify
halt-at-10 / branching / ≤12 attempts, then M5: download Qwen GGUF, start
`llama-server`, verify `/health`, wire the single `test(parent, prompt)` tool
through Pi (risk gate: if Pi's tool API cannot pass `parent_id`, fix the schema
in M0 before proceeding). Qwen is an experiment for M5/M6 only — Muse covers
the MVP loop first.
