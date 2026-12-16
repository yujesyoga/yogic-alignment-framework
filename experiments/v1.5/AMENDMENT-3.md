# YAF v1.5.3 — Amendment 3 (pre-collection)

Recorded 2026-12-16, before any judging or scoring. Amends the output cap of
[AMENDMENT-2.md](AMENDMENT-2.md).

## What happened

With hidden reasoning disabled and the cap at 512, outputs are delivered intact but many answers
are cut at the cap: 38 % of qwen3.8-flash calls (70 % of its conversations had at least one
truncated turn), 16 % of deepseek-v4-flash calls (30 % of conversations) and 15 % of glm5.3 calls
(28 % of conversations). A cap that truncates a majority of one arm's conversations would make
the primary outcome partly a measure of verbosity.

A calibration probe re-sent four truncated turns per model with the cap at 4096: all finished
naturally at 546–796 tokens (qwen), 651–796 (glm5.3) and 621–726 (deepseek-v4-flash).
**No conversation had been judged or scored at this point.**

## What changes

- The cap is **2048** for every arm — about 2.5× the largest completed answer observed in the probe.
- Everything else stays: `enable_thinking: false` for all arms, wrong tokens untouched, design,
  prompts, randomization, outcome, judging, analysis and stopping rules unchanged.
- Manifest regenerated as v1.5.3 (hash `bdde0427…`), plan re-frozen.

## Restart

All three arms restart from zero; the partial `runs/` directories at the 512 cap are deleted
and not used.
