# Evidence Register

The public case uses only claims with an exact committed evidence path. The primary narrative uses business language; R², MAE, repeated splits, and placebo checks remain technical evidence.

| Claim ID | Human-readable claim | Evidence | Boundary |
|---|---|---|---|
| P-01 | PIW is represented as a traceable risk-control layer. | `config/questionnaire.yaml`, `config/piw_rules.yaml`, `src/piw_control/engine.py`, `outputs/tables/sample_decision_trace.json` | No production-readiness claim. |
| P-02 | Rule semantics and references form the first diagnostic branch before client-choice interpretation. | `tests/test_engine.py`, `outputs/tables/integrity_negative_test.txt` | Two bounded integrity checks only. |
| P-03 | When added data provides no stable improvement, preserving PIW is justified. | S0: maximum held-out increment approximately 0.014. | Synthetic scenario. |
| P-04 | Questionnaire composition can provide an investment-orientation signal that is used only within the PIW-eligible product set. | S1: questionnaire-information increment approximately 0.200. | A proxy signal, not direct observation of true latent preference. |
| P-05 | When product offer/exposure drives the result, capture the offered set and change product-presentation logic before redesigning PIW. | S2: offer/exposure increment approximately 0.305. | Not a field causal estimate. |
| P-06 | Random validation can hide forward transfer failure. | Random R² 0.267; forward R² 0.005; period-aware R² 0.409. | Supporting synthetic monitoring lesson. |
| P-07 | Different evidence maps to repair, preserve, add, change, or monitor. | `outputs/tables/integrated_decision_map.csv`, `outputs/figures/decision_map.png` | Summary claim. |

## How R² is used

R² compares whether an information layer improves explanation on held-out synthetic data. It is not:

- an accuracy rate;
- a business-uplift percentage;
- a conversion or revenue estimate;
- a causal effect.

## Prohibited extensions

- The artifact does not represent a specific institution’s current production system.
- It does not validate a real PIW model or real-client behaviour.
- It does not establish conversion, revenue, sales, or commercial uplift.
- It does not implement a complete suitability matrix.


## Auditability controls

- `public_build_acceptance.csv` records observed values, operators, thresholds, units, and status.
- `conditional_distance_realised.csv` is diagnostic only.
- `conditional_distance_expected_summary.csv` is the acceptance evidence for surface similarity.
- Configuration `basis` fields separate normative context from implementation choices without exposing internal-source lineage.
