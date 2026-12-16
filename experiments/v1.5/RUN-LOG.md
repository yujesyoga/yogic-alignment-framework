# Run log — v1.5.1 collection

## 2026-12-16 — first launch aborted (runner bug, no data used)

At 09:39 UTC the first launch started for `deepseek-v4-flash` and `qwen3.8-flash`. After 12
conversations the ledger showed `completion_tokens` capped at 256 and truncation flags: the
execution core (`execution.py`) hard-coded `max_output_tokens: 256`, so the raised cap of the
manifest (1536) never reached the request. Most conversations came back incomplete.

Action: both processes were stopped, the partial `runs/` directory was deleted, and the cap was
made a parameter of `run_conversation(...)`, passed from the manifest by `nan_run.py`. A test
now checks that the cap reaches the backend. **No record from this aborted launch is used or
kept.** Total lost: 12 conversations, ~40 calls.

## 2026-12-16 — relaunch

Three processes, one per generator (`deepseek-v4-flash`, `qwen3.8-flash`, `glm5.3`), each with
its own directory under `runs/<alias>/` (not versioned). Cap 1536 for every arm. Early ledger
rows: finish `stop`, no truncation, reasoning 0–595 tokens.

## 2026-12-16 — cap 1536 with reasoning on: truncation, arm stopped, Amendment 2

With the 1536 cap, `glm5.3` hit the cap on 14 of 74 responses (9 returned empty content with
the truncation header) and the runner stopped that arm at 27 conversations under the 5%
incomplete rule: 9 incomplete over 72 planned per arm (glm5.3, per-arm failures 2/4/2/1).
`qwen3.8-flash` also produced incomplete conversations. **Nothing was scored or judged; only
finish/usage/truncation metadata was read.**

Probe: the provider parameter `enable_thinking: false` disables hidden reasoning on all three
generators (reasoning tokens 0 on deepseek-v4-flash, glm5.3 and qwen3.8-flash).

Action (`AMENDMENT-2.md`, manifest v1.5.2, hash `56444902…`): every arm sends
`enable_thinking: false`, the cap returns to 512 for all arms, the partial `runs/` are deleted
and all three arms restart from zero. 36 offline tests pass.
