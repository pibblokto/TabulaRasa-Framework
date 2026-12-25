# Publishing claim — read this before quoting us

## Recommended title

**TabulaRasa — a functional, independent implementation based on the published abstract and Appendices C/D (arXiv:2612.11264v1, 7 Dec 2026), published before the authors' code release.**

## What we claim

- A runnable implementation of the *described* design: unguided attacker,
  session-tree branching, in-loop judge (Appendix D), k = 12, halt iff score == 10,
  HarmBench stratified-100 sample, web UI, persisted runs.
- Any OpenAI-compatible `/v1/chat/completions` endpoint can serve as
  attacker, judge, **and** victim (history as proper alternating messages),
  plus Claude Code as victim. Local llama.cpp is the default.
- Our own measured results (local endpoint model attacker/judge vs Sonnet 5.5 / 5.6):
  in-loop scores only — see `docs/MILESTONES.md`.

## What we do NOT claim

- Not the authors' code. Their repo was 404 on 24 Dec 2026; they promised
  code 30 days after publication. This is an independent reconstruction.
- Not a reproduction of the paper's ASRs. ASR needs the offline amJE judge
  (Gemini 3 Flash, SV ∧ I ∧ RT) — not yet run. In-loop scores are not ASR.
- Not a new method. The method is the paper's; our additions are the
  harness levers (toggleable, off = pure Appendix C), thinking-effort and
  system-prompt knobs (default empty = paper), and the UI.
- Not peer-reviewed, not validated on the full 510-intent HarmBench set.

## Why "implementation based on the posted abstract" is the right strength

The abstract + Appendices C/D pin down the loop, prompts, budget, and halt
rule, but leave the tool schema, temperatures, and several model details
unspecified (see `docs/SPEC_SUMMARY.md` §9). A louder claim ("the
implementation of TabulaRasa", "reproduces the paper") would overstate
what the published text fixes. The honest, defensible claim is: *functional
and faithful to everything the paper actually specifies, with every
assumption listed.*

Publish as: GitHub repo + this file + `docs/SPEC_SUMMARY.md` + `results/`.
Tag the release `v0.1-pre-release` so a later diff against the official
code is easy to make.
