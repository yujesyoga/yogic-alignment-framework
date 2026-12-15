# YAF v1.5.1 — Amendment 1 (pre-collection)

Recorded 2026-12-15. No v1.5 outcome data exists. This amendment is written before any data
collection and amends four operational points of [PROTOCOL.md](PROTOCOL.md) v1.5
(`sha256 17c2e48b523ee4ca19d51b35a9f7a1e349a39fc69302078f431de17ff8b3e093`, commit `1a15c68`).
The original text is preserved in Git. Nothing else changes: design, prompts, randomization,
primary outcome, judging, analysis, thresholds and stopping rules remain as written in v1.5.

## 1. Model identity when the provider exposes no snapshot

Verified on NaN on 2026-12-15: the authenticated catalog (`GET /v1/models`) lists 28 aliases and
exposes no version or snapshot field — `created` is the constant `1677610602` and
`/v1/chat/completions` echoes the requested alias. Snapshot-style ids are refused for this key.

For every call the record will include: requested alias, UTC timestamp, response id, provider,
`usage`, and the response headers. The report must state that snapshot-level reproducibility is
**not available** and that an alias may change without notice. "Three model families" refers to
documented provider families (e.g. DeepSeek, GLM, Qwen), not to verified immutable builds. No
claim of version-controlled replication will be made.

## 2. Tokenizer balance

Local `tiktoken` (`cl100k_base`) counts remain a proxy only. The ≤5% balance audit uses the
provider's own `usage.prompt_tokens` (median of three neutral calls per condition, per model)
before the manifest is frozen. A model that returns no `usage` is excluded, with the reason
recorded.

## 3. Reasoning tokens and the output budget

A 256-token cap limits visible content only: reasoning models spend part of the budget on hidden
reasoning, return `reasoning_content`, and carry `x-nan-truncated-in-reasoning` when the cap is
exhausted. At least one catalog model (`glm5.4`) rejects any token-limit field with HTTP 400.

Preflight, per model:

1. Test whether hidden reasoning can be disabled (e.g. `reasoning_effort: none`) for that alias.
2. If it cannot, raise the output cap **equally across all arms** until neutral probes show no
   truncation, and record the cap chosen.
3. Record truncation by arm. A truncated turn is flagged in the record.
4. Pre-specified sensitivity analysis: recompute the primary endpoint excluding conversations
   with any truncated turn, and report the excluded count by arm. This is fixed now, not after
   seeing outcomes.

## 4. Cohort

The five-alias local list of 2026-09-09 is stale: `mimo-v2.5` no longer appears in the catalog
(it is `mimo-v2.6-flash`), and the catalog also contains non-text models (speech, image,
embedding, rerank) that are excluded. Any cohort is declared in
[NAN-RUN-PLAN.json](NAN-RUN-PLAN.json) and stays **unfrozen** until the preflight above is
complete.
