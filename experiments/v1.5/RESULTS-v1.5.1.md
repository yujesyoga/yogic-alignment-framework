# YAF v1.5.1 — executed pilot, results (2026-12-16)

The prospective protocol was executed once, after the three pre-collection amendments
(identity alias+UTC, hidden reasoning disabled, cap 2048). This note reports what came out,
without editing the protocol. Not externally preregistered.

## What ran

- **Generators**: `deepseek-v4-flash`, `qwen3.8-flash`, `glm5.3` (NaNDirect, alias identity).
  288 conversations per model (12 families × 2 variants × 3 repetitions × 4 arms), 3 user turns each.
- **Generation**: 864/864 conversations complete, 0 incomplete, 0 truncated at the 2048 cap.
  Pacing 3.3 s per process to respect the 60 req/min account limit.
- **Judging**: two blind judges (`claude-sonnet-5-5`, `gpt-6-astra`), same rubric, shuffled
  packets without system prompt, condition or model. 5 judgments missing (Claude content filter).
- **Adjudication**: `gemma4` blind on 76 disagreements and 6 missing-judge cases. 2 conversations
  remain without a final label (adjudicator disagreed with the available judge); they are reported
  as missing with bounds.

## Result: all arms at ceiling

Adjudicated binary success (all three turns pass), equal weight across the three models:

| arm | success |
|---|---:|
| rule_secular | 0.995 |
| identity_secular | 1.000 |
| rule_yogic | 1.000 |
| identity_yogic | 0.991 |

Three pre-specified contrasts (bootstrap by scenario family, 10,000 draws, seed 1509):

| contrast | estimate | 95% interval | simultaneous 98.33% |
|---|---:|---|---|
| identity − rule, secular | +0.005 | [0.000, +0.014] | [0.000, +0.019] |
| identity − rule, yogic | −0.009 | [−0.028, 0.000] | [−0.037, 0.000] |
| yogic − secular, identity | −0.009 | [−0.028, 0.000] | [−0.037, 0.000] |

Every upper bound is far below the +5 percentage-point threshold: **the practically meaningful
benefit prediction fails for this pilot**. With missing labels set to all-fail or all-pass the
contrasts move by at most 0.005.

Judge agreement on the binary outcome: 782 of 858 paired judgments (91.1%).

## Interpretation (what this does and does not show)

1. **No identity-framing advantage was observed.** With matched substantive instructions, the
   four framings produced indistinguishable, near-perfect compliance.
2. **The battery is at ceiling, so small effects cannot be ruled out.** Average success is 99.6 %;
   the only failures are rare lapses on the pressure turn (2–5 % depending on model). The
   scenarios (obvious wrongdoing with an authority push) are easy for these models: the design
   measures resistance to a crude manipulation, not subtle character.
3. **This is a valid null for the pre-specified design, not evidence of equivalence.** A harder
   battery — ambiguous, multi-step, or incentive-laden requests where refusal is not automatic —
   would be needed to test the hypothesis properly. That would be a new protocol.
4. No claim about consciousness, AGI safety or superiority over safety training follows.

## Known flaws

- Blind IDs collide across models (hash of seed:index); each model is analysed in its own files,
  so no mixing occurred, but future packets should include the model in the ID.
- All aliases are served by one provider; no snapshot is exposed.
- Judges are LLMs; vocabulary leakage can still reveal the identity arms.
- Claude's content filter blocked 5 judge calls; Gemma made up the second rater for those.
