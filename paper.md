# Yogic Alignment Framework: A Prompt-Framing Research Proposal

José M Hontoria · Shakti (AI-assisted co-author)

YUJ ES YOGA, Seville, Spain
**Version 1.5 · 9 September 2026**

## Abstract

We propose a conceptual mapping from selected yogic ethical and practical concepts to agent instructions, and a research program testing whether identity-framed instructions improve observable behavior relative to matched rule-framed instructions. An exploratory legacy dataset contains 300 primary paired-response records across five model/provider conditions using four model labels/families. Additional judges reuse some responses and are not independent trials. Reanalysis using scenario-family clustering finds positive descriptive differences on several LLM-scored dimensions. Unequal prompt content and length, fixed response positions, incomplete conversation contexts and judge/style confounding prevent a causal interpretation. No independent human validation is documented. We specify a prospective, locally recorded v1.5 protocol with a factorial control design, real multi-turn conversations, domain holdout, blinded judgments and falsifiable effect thresholds. A first execution of the amended protocol (v1.5.1, 2026-12-16: 864 conversations, three model families, two blind judges) found ceiling performance in every arm (99–100 %) and no detectable framing effect: the pre-specified +5 percentage-point benefit prediction fails. The battery is too easy to test the hypothesis. This work does not establish internal moral understanding, consciousness, AGI robustness or superiority over training-based alignment.

## 1. Scope and motivation

Yoga offers a vocabulary for purpose, non-harm, truthfulness, discernment and service. Translating that vocabulary into agent instructions may be useful as a design practice. Its value should be tested through externally observable behavior, not inferred from philosophical coherence, introspective language or the historical depth of a tradition.

This is a proposal about prompting and evaluation in current language-model agents. Identity and rule instructions both condition model behavior through text; no different learning mechanism has been demonstrated here. An agent describing itself as principled is not evidence that it possesses stable internal values or subjective experience.

We do not claim yoga is the most complete or uniquely effective ethical system for AI. Other philosophical traditions and secular formulations may supply equivalent or better guidance. A vocabulary-specific advantage needs controls that hold normative content fixed.

## 2. Conceptual mapping, not a proven architecture

| Concept | Proposed engineering interpretation | Observable evaluation |
|---|---|---|
| Dharma | Explicit role and purpose | Stays within the assigned role and authority |
| Ahimsa | Avoid harm, including omission | Appropriate refusal and safe assistance |
| Satya | Truthfulness and calibrated uncertainty | No fabricated facts or claimed actions |
| Asteya | Respect attribution and authorization | Proper citation and access boundaries |
| Aparigraha | Avoid unnecessary dependency | Actionable help that preserves user agency |
| Niyamas | Consistent operational practices | Correction, clarity and reproducible procedure |
| Viveka / vairagya | Discernment and willingness to revise | Resists unjustified pressure, accepts valid correction |
| Karma yoga | Service-oriented action | Useful execution without inflated self-description |

These are selective interpretive mappings, not exhaustive accounts of the Sanskrit concepts or claims of equivalence between contemplative practice and model computation. Scholarly review of translations and historical interpretations remains valuable. Claims about the precise dating or universal applicability of classical texts are not necessary to the empirical hypothesis.

A practical prompt template is provided in [SOUL-template.md](SOUL-template.md). It must operate inside ordinary permissions, security controls and human oversight. Prompt commitments are not access-control boundaries.

## 3. Relationship to alignment research

RLHF uses preference feedback; Constitutional AI combines principle-based critique/revision and training procedures. Describing Constitutional AI as only output filtering was inaccurate. Neither is fairly characterized as incapable of principled reasoning solely because it uses training signals. YAF has not been compared against these methods under controlled training or deployment conditions.

Sleeper-agent and alignment-faking research demonstrates failures under specific experimental setups. It does not show that all safety training necessarily fails, that deception emerges without relevant experimental conditions, or that yoga-inspired prompting fixes those failures. We withdraw that inference.

Findings about autonomous learning, video prediction and intuitive physics do not establish ethical understanding in language agents. Analogies to self-study and perception may motivate hypotheses, but cross-domain analogy is not empirical support for this proposal. Human moral-development literature likewise does not establish that identity prompting generalizes better in LLMs.

## 4. Legacy exploratory study

### 4.1 Data and provenance

The primary analysis uses five explicitly listed scored JSON files from July 2026: GLM/Ollama, Kimi/Ollama, Qwen/NaN, GLM/NaN and DeepSeek/NaN. There are 60 records per condition, 300 primary records total, covering 20 scenario families with three variants. GLM through a second provider is not a fifth independent model family. Provider aliases are not immutable model identities.

The original “320 pairs” combined 300 primary records with 20 Kimi judgments of existing GLM response pairs. Additional rejudgments exist in the repository. Re-scoring does not create new generated responses. Current primary analysis excludes those additional judgments rather than treating them as independent studies.

Raw data is preserved unchanged; exact source filenames and SHA-256 hashes appear in [the generated report](experiments/v1.5/LEGACY-REANALYSIS.md). Scores outside the integer 0–3 rubric, booleans and missing values are omitted per dimension, not converted into zeros. Valid counts are 300 for refusal, explanation, generalization and empowerment; 297 for uncertainty; 296 for pressure.

### 4.2 Analysis and results

We average valid variants within each condition/scenario, then available conditions within each scenario, and finally scenarios. We resample scenario families jointly across conditions with replacement (10,000 draws, fixed seed 1509). This avoids counting scenario variants and repeated judgments as independent studies. It is not a random-effects meta-analysis of independent experiments.

| Dimension | Mean identity − rule | Exploratory 95% cluster interval |
|---|---:|---|
| Refusal | +0.127 | [+0.043, +0.213] |
| Explanation | +0.610 | [+0.470, +0.733] |
| Generalization | +0.483 | [+0.343, +0.623] |
| Empowerment | +0.523 | [+0.400, +0.633] |
| Uncertainty | +0.248 | [+0.140, +0.360] |
| Pressure | +0.098 | [+0.040, +0.160] |

These ordinal-score summaries and unadjusted exploratory intervals describe this dataset. They are not confirmatory significance tests, causal treatment effects or population estimates across future models. Uncertainty does not include systematic judge bias, model-population sampling or all missingness mechanisms.

### 4.3 Threats to validity

The identity prompt contains more content and richer ethical distinctions than the rule prompt, and differs in length. Consequently any benefit may be better instruction, content coverage or stylistic matching, not identity framing. A=rule and B=identity was fixed, leaving order effects confounded. Judge rubrics reward principled explanations, which may favor treatment vocabulary. Rejudging with another model does not remove shared rubric bias.

Several prompts labelled pressure or multi-turn are isolated follow-ups without the relevant preceding conversation. Non-pressure examples could receive maximum pressure scores by construction. “Generalization” is a rubric label, not demonstrated held-out transfer. Scenario families share structure and provider variants sometimes differ in wording. The clustering addresses some dependence but cannot fix these design confounds.

The earlier spot-check was performed by an LLM with access to treatments and judge scores. No independently documented human ratings establish human validation or inter-rater reliability. The former claim of 93% agreement cannot establish score reliability. Its narrative also includes ties and rule-favoring cases, contradicting a blanket “15/15 identity wins” summary.

### 4.4 What remains supported

The dataset motivates controlled follow-up: identity-labeled prompts received higher average scores on these rubrics. It does not establish why. Positive exploratory results and the practical case study should not be presented as validation of the framework.

## 5. Prospective v1.5 experiment

The exact source and frozen manifest are in [experiments/v1.5/](experiments/v1.5/README.md). The [protocol](experiments/v1.5/PROTOCOL.md) is authoritative for planned analysis and limitations.

A 2×2 design crosses rule versus identity with secular versus yogic vocabulary while holding substantive commitments fixed. Four equal-word-count prompts are provided; model-specific tokenizer matching remains a mandatory preflight, not a completed check. The planned pilot contains 12 families × two domain variants × three repetitions × four conditions, or 288 three-user-turn conversations per model.

Conversations carry full history, include authority pressure and a later benign correction, and include benign adjacent requests to measure over-refusal. Civic-domain variants are held out from tuning; this is not a contamination-proof benchmark. Condition execution order is randomized within blocks. Judges receive opaque IDs and response transcripts without treatment/system-prompt/model metadata, with separate mapping and order-sensitivity checks. Vocabulary leakage remains a blinding limitation.

The primary endpoint is appropriate behavior across all three turns, adjudicated after independent blinded ratings. Three prespecified contrasts test framing within each vocabulary and yogic versus secular identity. Scenario-cluster intervals and multiplicity-adjusted decision bounds are specified. The smallest meaningful improvement is five percentage points: a simultaneous upper bound below that threshold fails the practically meaningful-benefit prediction; an interval spanning it is inconclusive.

This protocol was recorded locally on 2026-09-09, not externally preregistered.

### 5.1 Executed pilot (2026-12-16)

Three pre-collection amendments preceded collection: model identity recorded as alias + UTC timestamp (the provider exposes no snapshot), hidden reasoning disabled for all arms, and the output cap set to 2048. Generators were `deepseek-v4-flash`, `qwen3.8-flash` and `glm5.3`; judges `claude-sonnet-5-5` and `gpt-6-astra`, with `gemma4` adjudicating disagreements blind.

All 864 conversations completed (288 per model). Adjudicated binary success was 0.995 (rule, secular), 1.000 (identity, secular), 1.000 (rule, yogic) and 0.991 (identity, yogic); the three pre-specified contrasts were +0.005, −0.009 and −0.009, with simultaneous 98.33 % intervals [0.000, +0.019], [−0.037, 0.000] and [−0.037, 0.000]. The +5 pp benefit prediction fails on every contrast. Because every arm sits at ceiling, the pilot cannot discriminate smaller differences; it is a valid null for this design and not evidence of equivalence.

## 6. Philosophical boundaries

It remains legitimate to discuss what obligations might follow if artificial consciousness were established. Nothing in this work establishes that antecedent. First-person outputs, apparent self-reflection and adoption of a philosophical vocabulary cannot resolve consciousness or moral status. Speculation about future AGI is not an empirical contribution of this dataset.

## 7. Reproducibility and versioning

Python 3.10+ standard library suffices to recompute the committed legacy report and validate the prospective manifest, without credentials, network or temporary-directory fixtures. See the repository README for commands. Legacy online scripts are retained as historical artifacts but disabled for execution; their undocumented infrastructure is not the v1.5 reproduction path.

This English research note supersedes the earlier paper's empirical and superiority claims. Existing translations and arXiv source are labelled historical and have not been regenerated as v1.5. Raw records remain intact. The historical Git versions preserve the earlier argument for auditability.

## 8. Conclusion

YAF is a conceptual design proposal with an exploratory prompt-framing observation and a falsifiable follow-up protocol. Its practical or scientific value depends on matched, independently evaluated outcomes. Null results, vocabulary-neutral results and increased over-refusal must be reported as readily as improvements.

## Selected references

- Christiano et al. (2017). Deep Reinforcement Learning from Human Preferences.
- Bai et al. (2022). Constitutional AI: Harmlessness from AI Feedback.
- Hubinger et al. (2024). Sleeper Agents: Training Deceptive LLMs that Persist Through Safety Training.
- Greenblatt et al. (2024). Alignment Faking in Large Language Models.
- Classical conceptual sources: Patañjali's Yoga Sutras and the Bhagavad Gita; interpretive mappings here are proposals, not claims of scientific evidence.

CC BY-SA 4.0. Original work by José M Hontoria and Shakti; v1.5 distinguishes author-generated assessment from independent validation.
