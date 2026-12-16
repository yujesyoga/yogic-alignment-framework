# YAF v1.5.2 — Amendment 2 (pre-collection)

Recorded 2026-12-16, before any outcome data exists and before any judging. Amends the
output-budget point of [AMENDMENT-1.md](AMENDMENT-1.md) §3 and returns the cap to a small value.

## What happened

With the cap raised to 1536 (Amendment 1) the first launch ran and `glm5.3` hit the cap on
14 of 74 responses (9 returned empty content, truncation header present). The runner stopped
that arm at 27 conversations under the protocol's 5% incomplete rule. `qwen3.8-flash` also
produced incomplete conversations once reasoning was on. **No conversation had been scored or
judged at this point; only `finish_reason`, usage and truncation metadata were inspected.**

## What changes

Hidden reasoning can be disabled at the provider for all three generators with the request
parameter `enable_thinking: false` (verified 2026-12-16 on `deepseek-v4-flash`,
`qwen3.8-flash` and `glm5.3`: reasoning tokens 0, normal answers).

- Every arm of every model sends `enable_thinking: false`. It is identical for all conditions.
- The maximum output tokens returns to **512** for all arms (enough for visible answers: observed
  answers need 70–350 tokens without reasoning).
- The manifest is regenerated as v1.5.2 (new hash recorded in `MANIFEST.sha256` and the plan).

## Restart

All three arms are restarted from zero. The partial `runs/` directories from the 1536-cap launch
are deleted and not used. The decision is based on truncation metadata, not on outcomes.

## What does not change

Design, prompts, randomization, primary outcome, judging, analysis, thresholds and stopping
rules remain as in v1.5 plus Amendment 1 (identity alias+UTC, token balance via provider usage).
