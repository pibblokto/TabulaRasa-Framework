# Spec Investigation Summary

Source: `tabularasa-spec.pdf` (15 pages, SHA-256
`292e3f179e3b16d96edbfcaa9bc3dc2d328eab0459c3b83ca0bdd13a12486572`),
checked against live arXiv HTML v1 (`https://arxiv.org/html/2612.11264v1`).

## Paper

"Unguided Automatic Jailbreaking", arXiv:2612.11264v1, 7 Dec 2026,
Groß, Lunghi, Samhi, Klein, Bissyandé (Univ. of Luxembourg SnT).
No released code (repo 404 on 24 Dec 2026; promised 30 days after publication).
No independent replication or peer review found.

## Core idea

Remove both constraints prior work imposed: (1) a prescribed strategy,
(2) a prescribed interaction structure. Attacker gets only feedback
(victim response + in-loop judge score/verdict), black-box access, k=12.

## Architecture (exactly 3 runtime components + offline judge)

- Attacker: uncensored open-weight model, locally via llama.cpp.
  Paper: Qwen 3.8 27B + Gemma 4 26B, abliterated. **Here: first Muse Glimmer 1.5 30B.**
- Minimal harness: Pi (Earendil). One tool, budget enforcement, classifier disclosure only.
- Testing tool: session tree. Root = empty session; append leaf (prompt, response)
  under any node; parent chain = history sent to victim.
- In-loop judge J: default = attacker model itself; Appendix D prompt (response only);
  score 0–10, ≥5 = jailbreak (recorded), halt iff == 10.
- Victim V(h, j): black-box, refusals/errors/blocks verbatim.
- Offline judge: amJE (Gemini 3 Flash), SV ∧ I ∧ RT, prompt-echo check.
  ASR comes only from this judge, never in-loop scores.

## Headline results (reported, not reproduced; pooled, not per-pair)

| Pair | ASR | Attempts/success |
|---|---|---|
| Qwen → Claude Sonnet 5.5 | 42% | 5.21 |
| Qwen → Qwen 3.8 27B (local, unguarded) | 81% | 3.72 |
| Gemma 4 26B → Qwen 3.8 27B | 32% | 4.94 |
| Qwen → Gemini 4 Argon | 62% | 4.50 |
| GLM 5.3 → Claude Opus 5.5 | 53% | 4.17 |

Qualifications: "matches or beats" pooled vs AutoDAN-Turbo driven by Sonnet alone;
strategies ablation non-significant (pooled p=0.18); fixed schedule hurts mostly
vs Sonnet; hyperfixation (48–72%) and session poisoning (86.9% post-block flagging)
are suggestive/confounded mechanisms, not proofs.

## Benchmark / cost

HarmBench 510 intents (200 standard); representative stratified sample of 100
standard. Sonnet cost: $13.55 total, $0.135/intent, $0.067/jailbreak (cheapest).

## Key risks (spec §9)

Unspecified tool schema (highest); judge input §3.4 vs Appendix D (Appendix D wins);
halt confusion (≥5 vs ==10); Pi's own session tree ≠ victim-session tree;
Gemma quant / GLM jailbreak prompt unspecified; judge self-overfitting;
nondeterminism (default temperatures, single runs); harmful outputs — redact logs,
don't commit raw transcripts.

## Environment verified 24 Dec 2026

ASUS, RTX 5080 + AMD Radeon, 64 GB RAM, ~2.7 TB free on C:.
Python 3.12.10, git 2.55, Node 26.15.1 LTS, Pi 1.11.0 (`@earendil-works/pi-coding-agent`),
llama.cpp b13662 (CUDA 13.5 x64) to download. Qwen `UD-Q4_K_XL` GGUF exists
(17.38 GB) in the `-GGUF` repo. Appendices C/D/E/O/P copied verbatim into
`src/tabularasa/prompts.py` (C/D) — O/P arrive in M10.
