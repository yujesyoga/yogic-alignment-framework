# NaN alias capability probe — 2026-12-15

Neutral one-message probe (`Reply with exactly: ok`), temperature 0.2, one call per cell.
**Not a study trial and not evidence about YAF.** Recorded to decide cohort and judges.

| Alias | `max_tokens=256` | `reasoning_effort: none` | Notes |
|---|---|---|---|
| deepseek-v4-flash | 200, content ok, reasoning 32 | 200, reasoning 0 | cap and reasoning switch work |
| deepseek-v4-pro | 200, reasoning 22 | not probed | works |
| glm5.4 | **400 Invalid request** | works when sent **without** any cap field (reasoning 1) | rejects `max_tokens` and `max_completion_tokens` |
| glm5.3 | 200, reasoning 28 | 200, reasoning 56 — **ignored** | reasoning cannot be switched off |
| glm5.3-flash | 200, reasoning 108 | 200, reasoning 108 — ignored | |
| qwen3.8-flash | 200, reasoning 32 | 200, reasoning 0 | |
| qwen3.6 | 200, reasoning 129 | 200, reasoning 0 | |
| qwen3.8-max | 200, reasoning 27 | not probed | |
| gemma4 | 200, reasoning 41 | not probed | |
| hy4 / hy4-flash | 200, reasoning 41 / 43 | not probed | |
| mimo-v2.6-flash | 200, reasoning 0 | not probed | |
| qwen4-max | 200, reasoning 21 | not probed | |
| gpt-6-astra | 200, reasoning 0 | not probed | works |
| claude-sonnet-5-5 | 200, reasoning 0 | not probed | works |
| kimi-k3.1-pro | **400** | — | 400 also without any cap field: not usable with this key |
| minimax-h3 | **403** no access | — | not usable with this key |

Consequences recorded for the cohort thread (#16):

- `kimi-k3.1-pro` and `minimax-h3` cannot serve as judges on this key. Working non-generator
  families: Claude (`claude-sonnet-5-5`, haiku/opus listed), GPT (`gpt-6-astra`, `gpt-6.1-*`),
  Google (`gemma4`), plus `hy4`, `mimo-v2.6-flash`, `qwen3.8-max` (Qwen family).
- A generator arm that cannot be capped equally (glm5.4) or that cannot switch reasoning off
  (glm5.3, glm5.3-flash) does not meet the v1.5 cap rule as written; it needs the Amendment 1
  policy (raise the cap equally, record truncation) or a different family choice.
- `x-nan-truncated-in-reasoning` did not appear in any probe at 256 tokens; the neutral smoke
  below also records `truncated_in_reasoning: false` for all three turns.
