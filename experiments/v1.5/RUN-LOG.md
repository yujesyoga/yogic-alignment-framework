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
