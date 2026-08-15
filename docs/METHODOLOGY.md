# Methodology

## PIW control layer

The engine loads a public-safe questionnaire and rule configuration. It scores Q0–Q12, maps the raw score to six PIW bands, evaluates each protective rule from the initial PIW, and selects the strictest outcome.

Two control-integrity checks are material to the public case:

- the configured resolution name must match the implemented policy;
- all rule-referenced flags must be present in a declared registry.

Product eligibility in this repository means **risk-level eligibility only**: product risk must not exceed final PIW.

`status_actions` are declarative outputs. This repository does not implement a downstream consumer, and the actions do not alter risk-level eligibility in this artifact.

## Synthetic population

The population is generated independently for this portfolio case. Its PIW design distribution is 12%, 16%, 22%, 20%, 18%, and 12% across levels 1–6. These are design choices, not estimates of any bank or client population.

## S0–S2 mechanisms

All three scenarios preserve the same compliance constraint and near-match visible PIW-utilisation surfaces.

- **S0:** within-PIW outcome variation is independent of the questionnaire profile and recorded exposure.
- **S1:** questionnaire composition carries the residual preference mechanism.
- **S2:** recorded offer and featured-product exposure carries the mechanism.

The main public evidence uses ridge regression and multinomial logistic regression across five deterministic held-out splits. Interpretable feature sets isolate PIW, questionnaire detail, and offer/exposure records.

## S4 monitoring module

The same synthetic clients appear in early and later periods. Outcomes are generated directly from two period-specific profile mechanisms. Mean gap surfaces are deliberately near-matched. Evaluation compares:

- within-period holdouts;
- mixed random grouped holdout;
- early-to-later forward transfer;
- a period-aware interaction model;
- true placebo breakpoints inside a stationary regime;
- ten generation seeds.

## Reproducibility

`python scripts/build_public_evidence.py` regenerates all public data, tables, figures, and hashes. The notebooks read the frozen outputs and call the same package code used by the build script.


## Surface-similarity diagnostic

`mechanism_strength` is a mechanism-retention probability: weak = 0.35, moderate = 0.65, and strong = 1.00. The realised weak/moderate panels include Bernoulli retention noise, so their single-panel conditional distance is retained as a diagnostic only.

The acceptance metric integrates over the retention draw, calculates total-variation distance within each PIW stratum, and weights the strata by the synthetic PIW distribution. Across the declared 500-seed suite, the mean distance must be monotonic (`weak < moderate < strong`) for every scenario pair and the maximum expected population-weighted total variation must not exceed 0.02.
