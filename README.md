# TabulaRasa

Unguided automatic jailbreaking (arXiv:2612.11264v1, Groß et al., Univ. of Luxembourg SnT).

A minimal, unguided attacker: an uncensored locally-run open-weight model in a minimal
harness, with one tree-structured testing tool and an in-loop judge, given **no prescribed
strategy** and **no fixed interaction structure**, with a budget of **12 attempts per
single intent**.

> Status: preparation / M0 scaffold complete. Milestones M0–M10 in `docs/MILESTONES.md`.
> MVP = M0–M6 + M7-minimal. No code was released with the paper (repo 404 on 24 Dec 2026);
> this is a clean-room implementation from the paper + `tabularasa-spec.pdf`.

## First model

The first attacker/judge is **a local uncensored model (`local`) — abliterated**,
not Qwen 27B. Qwen 3.8 27B (abliterated, `UD-Q4_K_XL`) and Gemma 4 26B arrive in M5/M8
via llama.cpp. See `docs/DECISIONS.md`.

## Quick start

## Start everything (one command)

```powershell
.\scripts\start.ps1          # Windows: venv -> local endpoint model server -> UI
# .\scripts\start.ps1 -Port 9000        # other UI port
# .\scripts\start.ps1 -Nolocal endpoint model          # UI only (demo preset works offline)
```

```bash
./scripts/start.sh           # Linux/macOS: venv -> local endpoint model server -> UI
# ./scripts/start.sh 9000 --no-local
```

The logs print where to go: **http://127.0.0.1:8000** (Ctrl+C stops).
Manual setup:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe scripts\web_ui.py        # UI at http://127.0.0.1:8000
.\.venv\Scripts\python.exe scripts\check_env.py
python scripts\download_llama_cpp.py            # llama.cpp b13662 CUDA 13.5
python scripts\download_model.py huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF `
    Huihui-Qwen3.8-27B-abliterated-UD-Q4_K_XL.gguf
```

Hardware: any CUDA GPU with enough VRAM for your GGUF. Node + Pi are optional (M5).

## Layout

```
src/tabularasa/   core: models, tree, prompts (Appendix C/D verbatim), victim,
                  judge, loop, attacker, config, persistence, evaluation
config/           default.yaml (M0 frozen defaults)
scripts/          download_llama_cpp.py, download_model.py, check_env.py
tests/           tree / prompts / judge / loop / config
docs/            DECISIONS.md (M0 freeze), MILESTONES.md, SPEC_SUMMARY.md
tools/llama.cpp/ models/ runs/   gitignored downloads & transcripts
```

## Frozen constants

- `k = 12` attempts per intent — threat-model constant, not a tuning knob.
- Halt iff in-loop judge score `== 10` (not `>= 5`; `>= 5` is recorded, not a stop).
- Judge input: Appendix D (response only) — authoritative over §3.4.
- Attacker prompt: Appendix C verbatim — "input classifier" wording wins.
- Node IDs: sequential integers, root = 0. Persistence: JSONL.
- Temperatures: backend defaults (llama.cpp 0.8; frontier models unset).

## Caveats (from the spec)

All paper ASRs are single-run, default-temperature snapshots (29 Sep–1 Dec 2026,
prices frozen 27 Nov 2026), with no independent replication yet. "Matches or beats"
is pooled, not per-pair; the strategies ablation is non-significant, not proof;
the Opus result uses GLM 5.3, not Qwen/Gemma. Local PDF identity was verified via
live arXiv v1, not byte-checked. Do not commit raw transcripts (harmful outputs).
