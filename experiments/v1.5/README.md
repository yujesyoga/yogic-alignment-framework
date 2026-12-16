# v1.5 evidence and reproducibility

Status: protocol recorded locally on 2026-09-09, **not externally preregistered**. No new model experiment has been run. Offline verification is not empirical validation.

Python 3.10+. The analysis and design scripts use the standard library only; the runner
tests also import `tiktoken` (`pip install tiktoken`) for the local token count. From a fresh
checkout, without credentials, network beyond that install, NumPy or `/tmp` fixtures:

```bash
python3 experiments/v1.5/analyze_legacy.py --check
python3 -m unittest discover -s experiments/v1.5 -p 'test_*.py'
python3 experiments/v1.5/design.py --check
```

`analyze_legacy.py` prints the current exploratory report. `--check` verifies the committed report equals recomputation. It excludes additional judgments of reused responses from the primary pool, checks scoring validity dimension by dimension, and bootstraps scenario families jointly across conditions. The intervals quantify scenario-sampling uncertainty only; they do not support population-wide model claims or account for systematic judge bias.

`design.py` creates a deterministic experimental manifest and token-matching audit; it makes no model calls. See [PROTOCOL.md](PROTOCOL.md) for the falsifiable hypotheses, exact matching limits, blind scoring procedure, analysis and stopping rules. A live execution backend and independent blinded scoring remain outstanding; no synthetic output is counted as evidence.

`nan_direct.py` is the v1.5.1 direct-HTTP adapter allowed by AMENDMENT-1.md (identity = alias +
UTC + response id + usage; no snapshot claim). Its offline tests are `test_nan_direct.py`. A
neutral three-turn smoke against `deepseek-v4-flash` is stored in `NAN-HTTP-SMOKE.json` with its
ledger `NAN-HTTP-SMOKE.ledger.jsonl`; capability per alias is in `NAN-ALIAS-PROBE-2026-12-15.md`.
A transport smoke is not a study trial and not evidence.

`execution.py` provides a provider-neutral callable execution core: three actual history-bearing turns, up to two retries, explicit incomplete records, shuffled system-prompt-free judge packets with a separate key, and strict per-turn rating validation. `nan_runner.py` adds a NaN-only, resumable Gateway-RPC generation adapter with local token accounting and durable request records. The raw Gateway transport has passed a neutral non-study history smoke, but the adapter has not collected any v1.5 trial and remains blocked by the frozen preflight gates in `NAN-RUN-PLAN.json`. Do not label fixture tests or transport smokes as a model experiment.

Historical raw JSON is preserved unchanged. Earlier narrative reports, translations and arXiv source are explicitly marked superseded, not quietly synchronized or treated as new evidence.
