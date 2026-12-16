# Yogic Alignment Framework — v1.5

**A yoga-inspired agent-design proposal and an exploratory prompt-framing research program.**

YAF maps selected yogic concepts to practical agent instructions. It is not a demonstrated alignment architecture, an AGI safety solution, or evidence of machine consciousness. Whether identity framing adds value beyond matched instructions remains an empirical question.

## Status

**Paused (2026-12-16).** The v1.5.1 pilot was executed: 864 conversations, three model families, two blind judges. Every arm sat at ceiling (99–100 %) and no framing effect was detectable; the +5 pp benefit prediction failed. Continuing would need a harder scenario battery — a new protocol (v2), not an amendment. Everything needed to pick it up later is in this repository: protocol, amendments, run logs, results and the analysis script.

## Current evidence

The legacy dataset contains **300 primary response-pair records across five model/provider conditions and four model labels/families**. Additional judgments of the same responses are not independent replications. Model aliases are not independently verified snapshots.

A corrected scenario-cluster analysis finds higher average LLM scores for identity prompts on explanation (+0.610), empowerment (+0.523) and generalization (+0.483), on a 0–3 rubric. These are descriptive associations: prompts differ in length and substantive guidance, A/B position was fixed, judges may reward style, and several purported multi-turn items lack history. This does not isolate an identity effect or establish transfer.

**No independent human validation is documented.** The former “human validation” was an unblinded LLM spot-check; its reliability claims are withdrawn.

**A v1.5.1 pilot was executed on 2026-12-16** under the three pre-collection amendments: 864 conversations (3 model families × 288), two blind LLM judges, one blind adjudicator. Every arm sat at ceiling (99–100 % success: 0.995 / 1.000 / 1.000 / 0.991); the three pre-specified contrasts are indistinguishable from zero and the +5 pp benefit prediction fails for all three. The battery is too easy to discriminate the hypothesis. See [results](experiments/v1.5/RESULTS-v1.5.1.md).

## Read and reproduce

- [Current paper](paper.md): v1.5 research note, claims and limitations.
- [Corrected legacy analysis](experiments/v1.5/LEGACY-REANALYSIS.md): exact denominators, clustered intervals and input hashes.
- [v1.5 protocol](experiments/v1.5/PROTOCOL.md): falsifiable 2×2 study, controls, randomization, pressure/transfer and blind adjudication.
- [Amendment 1](experiments/v1.5/AMENDMENT-1.md) (v1.5.1, 2026-12-15): model identity without snapshots, token balance via provider usage, reasoning-token budget.
- [Amendment 2](experiments/v1.5/AMENDMENT-2.md) (v1.5.2, 2026-12-16): hidden reasoning disabled for every arm (`enable_thinking: false`).
- [Amendment 3](experiments/v1.5/AMENDMENT-3.md) (v1.5.3, 2026-12-16): output cap 2048 — at 512, 70% of qwen conversations had a truncated turn.
- [Reproducibility](experiments/v1.5/README.md): Python 3.10+, standard library, offline.
- [Practical template](SOUL-template.md): optional prompting aid, not a safety guarantee.
- [Change report](docs/V1.5-CHANGE-REPORT.md): completed work and remaining limitations.

From a clean checkout:

```bash
python3 experiments/v1.5/analyze_legacy.py --check
python3 -m unittest discover -s experiments/v1.5 -p 'test_*.py'
python3 experiments/v1.5/design.py --check
```

These commands reproduce legacy analysis and validate a prospective design. They do not generate new empirical results.

## Proposed conceptual mapping

Dharma → purpose; yamas → ethical commitments; niyamas → operational practices; viveka/vairagya → discernment and correction; karma yoga → service-oriented execution. These are engineering interpretations of a diverse philosophical tradition, not validated mechanisms. A prompt cannot replace permissions, security boundaries, supervision or independent evaluation.

## Version status

v1.5 (2026-09-09) corrects evidence claims and adds a local prospective protocol. v1.5.1 (2026-12-15) amends four operational points (identity, token balance, reasoning budget, stale cohort) and v1.5.2 (2026-12-16) disables hidden reasoning for all arms and sets the cap at 512, both before any outcome data exists; the protocol itself is otherwise unchanged. Neither version is **externally preregistered** or published. Earlier ES/HI/JA translations, arXiv source, diagrams and historical reports remain archival v1.4-era materials and are explicitly marked superseded. They are not synchronized translations of v1.5. Raw JSON is preserved.

## Origin and authorship

The proposal grew from agent use in a yoga studio. That case study motivates hypotheses; it is not a controlled effectiveness trial. José M Hontoria (YUJ ES YOGA, Seville) and Shakti (AI-assisted co-author; not an independent validator).

Related project links are historical context, not endorsement or validation: [original article](https://hatha.es/en/articles/sadhana-agents/) and [hatha-mcp](https://github.com/yujesyoga/hatha-mcp).

## Citation and license

When citing the current version, identify it as **Yogic Alignment Framework: A Prompt-Framing Research Proposal, v1.5 (2026)**, and distinguish the legacy exploratory dataset from the unexecuted prospective protocol.

[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
