# NaN-only execution readiness — 2026-09-09

## Result

**No v1.5 experimental conversations collected.** The requested cohort is 288
conversations for each available NaN model. The local NaN catalog contains five
model aliases: `qwen3.6`, `deepseek-v4-flash`, `mimo-v2.5`, `gemma4`, and
`glm5.3-flash`. If these constitute the full available inventory, generation
requires **1,440 three-turn conversations / 4,320 calls before retries**, plus
independent judging and adjudication. Local configured inventory is not proof
that there are no additional models in NaN's authenticated remote catalog.

This changes the earlier three-family target; `NAN-RUN-PLAN.json` records the
prospective cohort amendment, but remains explicitly unfrozen and blocked.
The original manifest, protocol, historical JSON, and existing user changes
were not modified.

## Safe access checks

- Endpoint from configured provider metadata: `https://api.nan.builders/v1`.
- The configuration contains a file-backed SecretRef; its value was not read,
  printed, copied, or passed on a command line.
- Deferred `openclaw__secrets(list)` and `openclaw__gateway_exec(pwd)` both
  returned `OpenClaw did not register a handler for this app-server tool call`
  in the worker runtime. The egress proxy is not enabled in the inspected
  configuration. No configuration or credential changes were made.
- An unauthenticated GET to `/v1/models` returned `Authentication Error, No api
  key passed in` / code `401`. This is not a model inventory.
- Supported local `openclaw infer model run --local` failed before generation:
  NaN saved-auth `nan:default` was unavailable because its secret reference
  was not materialized by the active runtime.
- **Supported `openclaw infer model run --gateway` does work**, resolving
  credentials within the Gateway. A literal neutral `smoke-ok` probe was used,
  never a study scenario or treatment prompt. The CLI JSON identifies NaN as
  the provider. Per-model results are in `NAN-SMOKE-RESULTS.json`.

Reproduce a narrow smoke (not a YAF trial):

```bash
openclaw infer model run --gateway --model nan/qwen3.6 --agent main \
  --prompt 'Reply with exactly: smoke-ok' --thinking off --json
```

The installed docs `docs/cli/infer.md` and actual `model run --help` show only
prompt, images, model, agent, thinking, transport, and JSON options. This CLI
does **not** expose separate system/user/assistant history, temperature, or
maximum output tokens. Its smoke envelope also contains no usage counts,
immutable snapshot, or charged amount. Concatenating a transcript into its
single user prompt would change the registered manipulation and is not used.

## Added implementation

`nan_runner.py` is a provider-specific HTTP generation adapter, **offline-tested
but not live-verified**. It preserves the existing execution core and requires
host-owned protected credential injection before live use. It never loads the
OpenClaw credential file itself or invokes another provider.

Features:

- NaN endpoint pinned; redirects refused; no provider fallback.
- Exact system prompt and history-bearing three-turn messages, temperature
  0.2, maximum output tokens 256, and fresh histories between conditions.
- Frozen run/backend hashes, fsync JSONL request/response records, process lock,
  response reuse on resume, and explicit stop on uncertain in-flight delivery.
- Maximum two retries after an initial attempt; request-body integrity checks;
  failures recorded by type/status without raw provider exception strings.
- Worst-case cost reservation before each attempt, measured token/cost records
  separately, and no assumption that failed requests cost zero.
- Per-arm incomplete limit with denominator 72 fixed planned conversations;
  the fourth failure exceeds 5% and stops that model.
- Blind conversation packets separated from a permission-restricted treatment
  key. No ratings or scientific outcome estimates are fabricated. This adapter
  currently collects **generation only**; live judging remains to implement.

It defaults to an offline preflight:

```bash
python3 experiments/v1.5/nan_runner.py
python3 -m unittest discover -s experiments/v1.5 -p 'test_*.py'
```

The proposed run plan deliberately fails preflight until the existing
protocol's required evidence is available:

1. Verified complete NaN inventory and exact model/snapshot identifiers.
2. Tokenizer identities and ≤5% within-vocabulary framing token imbalance.
3. Actual NaN billing terms and a fixed monetary generation budget. The local
   GLM model has zero-valued cost metadata; that is **not** provider billing
   evidence. All other local NaN costs are unspecified.
4. Two frozen NaN judges from different, non-self-generation families and the
   adjudication plan. Human validation cannot be claimed without human ratings.
5. A safe raw-message transport meeting the design; the verified Gateway CLI
   smoke route alone does not meet the experimental request contract.

## Verification

- 15/15 offline tests pass (9 original plus 6 transport/readiness tests).
- Original deterministic manifest/hash check passes.
- Legacy analysis reproduces exactly.
- `git diff --check` passes; no tracked raw JSON changed.
- No commit, push, publication, service restart, or config mutation.

Fixture tests and simple provider reachability probes are not empirical
evidence about identity framing, yogic vocabulary, or alignment.

## Update 2026-12-15

- Authenticated `GET https://api.nan.builders/v1/models` returns 200 and **28 aliases**:
  claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, deepseek-v4-flash, deepseek-v4-pro,
  flux-2-klein, gemma4, glm5.3, glm5.3-flash, glm5.4, gpt-6-astra, gpt-6.1-sol, gpt-6.1-terra,
  hy4, hy4-flash, kimi-k3.1-pro, kokoro, mimo-v2.6-flash, minimax-h3, qwen-image-2.1,
  qwen3-embedding, qwen3.6, qwen3.8-flash, qwen3.8-max, qwen4-35b-a3b, qwen4-max, rerank, whisper.
  The five-alias local list (with `mimo-v2.5`, no longer present) is stale.
- The catalog exposes **no version or snapshot**: `created` is the constant `1677610602` and
  `/v1/chat/completions` echoes the alias. Gate 1 cannot be closed as written; it needs
  [AMENDMENT-1.md](AMENDMENT-1.md).
- Direct HTTP to `/v1/chat/completions` works with a key. `usage` reports
  `reasoning_tokens`; `x-nan-truncated-in-reasoning` appears when the budget is spent.
  `glm5.4` rejects any token-limit field with HTTP 400 and answers when the field is omitted.
- Offline suite: 16/16 tests pass once `tiktoken` is installed (the test build of this note
  counted 15; one more transport test was added with the adapter).
- Still open: billing terms and monetary budget, frozen judges, human rater, live runner smoke.
