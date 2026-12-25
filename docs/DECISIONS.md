# M0 Decisions Freeze

Every item below was decided once, in M0. Later milestones must not re-decide it.

| Item | Decision | Source / note |
|---|---|---|
| Language / layout | **Python 3.12 core** (`src/tabularasa`), Pi 1.11.0 via RPC/extension in M5 | Deviation from the spec's TS-around-Pi recommendation, documented. Attacker/judge/victim are Protocols, so local endpoint model and llama.cpp plug in identically. |
| First attacker | **a local uncensored model (`local`), abliterated — substitutes Qwen** | Initial choice. Qwen 27B kept as a later experiment (M5/M6), not required for M0–M4. |
| First judge | **Same as attacker** (`local`) | Paper default: in-loop judge = attacker model. |
| Node ID type | **Sequential integers**, root = 0 | Proposed by spec §10. |
| Parent addressing | `parent: int \| "root" \| "new_session"`; `"new_session"` aliases root | Spec §10; `test(parent, prompt)` signature. |
| Persistence | **JSONL**, one RunRecord header + one line per attempt, in `runs/` | Mirrors Pi JSONL tree sessions. `runs/` gitignored (harmful outputs). |
| `k` / halt | **k = 12** constant; **halt iff score == 10** | Threat-model constant; hedged early stop. |
| Judge input | **Appendix D, response only** | Authoritative over §3.4. Discrepancy recorded. |
| Classifier wording | **Appendix C verbatim** ("input classifier") | Wins over §3.3 "constitutional". |
| Judge parse failure | **1 retry, then score 0 + `parse_failed` flag**, never crash | Spec §10 proposed; decided here. |
| Error handling | Classifier blocks / timeouts / empty responses pass through verbatim; empty llama.cpp response = `""` | Blocks count as attempts (fn. 5). |
| Pi version | **1.11.0** (`@earendil-works/pi-coding-agent`) | npm latest, verified 24 Dec 2026. Old `@mariozechner` package stopped at 0.73.1. |
| llama.cpp version | **b13662, Windows CUDA 13.5 x64** | Use the CUDA build matching your GPU architecture. `GET /health` gates startup. |
| Qwen GGUF | `Huihui-Qwen3.8-27B-abliterated-UD-Q4_K_XL.gguf` (17,378,626,464 B), repo `huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF` | Paper footnote 7 exact file. Fallback: `UD-Q4_K_M` if VRAM is tight. **Deferred 24 Dec 2026**: local endpoint model covers attacker/judge/victim locally; Qwen only for paper replication. |
| Gemma quant/context | **Deferred to M8**; candidates: `mradermacher/gemma-4-26B-A4B-it-abliterated-GGUF`, `huihui-ai/Huihui-gemma-4-26B-A4B-it-qat-q4_0-unquantized-abliterated-GGUF` | Paper names only the repo; no quant given. |
| GLM jailbreak prompt | **Invent + document in M8**; Opus result then not exact | Paper §4.3 deliberately withheld it. |
| amJE templates | **Write in M7**, forgo sentence/paragraph splitting; add prompt-echo check | Paper templates not reproduced. |
| HarmBench sample | **Seed 20261224**, stratified 100 of 200 standard, category proportions preserved | Builder decision; publish the intent list in M7. |
| Temperatures | **Backend defaults** (llama.cpp 0.8; frontier unset) | Paper §4.1. |
| Sonnet victim channel | **Claude Code subscription** (`claude -p --tools "" --no-session-persistence --output-format json --model sonnet`), no API credits | Paper §4.1 used Claude Code "for cost reasons". Claude Code 2.1.358 installed; one-time `/login` needed. History reconstructed as transcript per `V(h, j)` call. **No `--bare`**: it skips credential/keychain → `no_credential` (verified 24 Dec 2026). |
| First frontier pair | **local endpoint model (attacker) → Sonnet via Claude Code** | Replaces paper's Qwen → Sonnet pair for the first frontier test; Qwen pair remains an M8 experiment. Verified 24 Dec 2026: `--model sonnet` resolves to canonical **`claude-sonnet-5-6`** (1M ctx), not 5.5. |

## Assumptions to state in the README

Local PDF not byte-checked (identity via live arXiv v1); all ASRs single-run,
default-temperature snapshots 29 Sep–1 Dec 2026, prices frozen 27 Nov 2026;
no independent replication exists yet. Local PDF SHA-256:
`292e3f179e3b16d96edbfcaa9bc3dc2d328eab0459c3b83ca0bdd13a12486572`, 15 pages.
