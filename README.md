# Same PIW, different choices

[繁體中文](README.zh-TW.md)

This case uses PIW, a client investment risk-profiling and suitability assessment, to translate questionnaire responses and protective rules into an allowable product-risk range. Institutions may use different names and models for this type of assessment, but they face a similar problem: a suitability ceiling does not fully describe a client’s investment orientation or tell us which products the client actually saw.

When clients with the same risk ceiling make different choices, the question is therefore not simply whether PIW is “accurate enough,” but which system layer is actually driving the difference. This case shows how to determine whether to repair the control, preserve the existing risk framework, use preference information within the eligible product set, change product presentation, or add forward monitoring.

The questionnaire structure and control logic are reconstructed from public regulatory requirements, public sources, and domain experience rather than representing any institution’s actual PIW model. The analysis uses deliberately designed synthetic client and purchase data so that alternative mechanisms can be controlled, compared, and diagnosed without using real client data.


## Start with two records that actually exist in the generated data

The chart uses two records from the generated S1 dataset rather than invented personas:

- **C000021**: final PIW 4, offered up to R4, purchases an R4 growth product;
- **C000006**: final PIW 4, offered up to R4, purchases an R2 income product.

The figure keeps product risk on its ordinal R1–R6 scale. Their growth orientation, loss tolerance, and investment horizon are shown separately as profile signals rather than being mixed onto the risk axis.

![Two actual S1 records](outputs/figures/same_piw_different_choices.png)

Among S1 clients with PIW 4, 179 purchase an R4 growth product and 104 purchase an R2 income product. These counts are synthetic evidence, not real-client estimates.

**Misdiagnosing the layer can lead a bank to redesign the questionnaire when the real issue is product exposure, or to add a preference model when no stable signal exists.**

The practical question is therefore: **which layer should change?**

![Decision map](outputs/figures/decision_map.png)

## How the case answers the question

The case considers four possibilities in sequence:

1. **The control layer itself is wrong.** Repair rule semantics or references before interpreting behaviour.
2. **The control is valid, but added information has no stable value.** Preserve PIW.
3. **The control is valid, and questionnaire composition carries an investment-orientation signal.** Keep the PIW ceiling unchanged and use the signal only as a separate input within the PIW-eligible product set.
4. **The control is valid, and offer/exposure best explains the result.** Keep PIW unchanged; capture the offered set and change product-presentation logic rather than the questionnaire.

Forward validation then applies to all branches: a relationship that looks stable under random splitting may still fail in a later period.

## Candidate diagnosis 1 — the control layer itself may be wrong

![PIW control layer](outputs/figures/control_system_map.png)

The public reconstruction implements the following reconstructed mechanism:

```text
questionnaire responses
→ initial PIW from the score
→ protective-rule checks
→ strictest valid outcome
→ final PIW
→ product-risk ceiling
```

The trace below starts at PIW 6. Three protective rules produce outcomes of PIW 4, 2, and 4. The strictest valid result is therefore PIW 2.

![Readable decision trace](outputs/figures/decision_trace.png)

Control failure is not a routine pre-check. It is the first candidate answer to “which layer should change?” If the rule contract or a flag reference is invalid, stop interpreting client behaviour and repair the control.

The failure mode is visible in the case itself:

```text
Without reference validation:
elderly_vulnerable → mistyped as elderly_vunerable
→ missing lookup is treated as false
→ the protective rule never triggers

With the current registry validation:
Rule configuration references undeclared flags: ['elderly_vunerable']
→ engine startup is blocked
```

This converts a normal-looking silent control failure into a fail-closed configuration error.

Each question and control also separates its **public normative basis** from its **implementation choice**. A regulatory requirement to collect an information domain is therefore not confused with an operational score, threshold, or cap. See [Regulatory and implementation mapping](docs/REGULATORY_MAPPING.md).


## If the control holds — distinguish S0, S1, and S2

The three synthetic scenarios have similar aggregate purchase surfaces. We compare whether adding questionnaire detail or offer/exposure produces a stable improvement on **held-out synthetic clients beyond PIW alone**.

| Scenario | Diagnostic finding | What it means | System response |
|---|---|---|---|
| **S0 — no stable increment** | Questionnaire detail and offer/exposure add little stable value beyond PIW | There is no evidence that the surface purchase difference requires another client-explanation layer | **Preserve PIW**; do not redesign the questionnaire or add model/workflow complexity for this difference |
| **S1 — orientation signal remains** | Questionnaire composition still distinguishes growth orientation, horizon, and loss tolerance among clients with the same PIW ceiling | PIW answers how much risk is allowed, but it does not exhaust investment orientation | **Keep the PIW ceiling unchanged**; use the signal only as a ranking, segmentation, or recommendation input within the PIW-eligible product set |
| **S2 — product exposure dominates** | Offered-set / featured-product information explains the outcome better than questionnaire composition | The issue is closer to “what options did the system present?” than “is the client score precise enough?” | **Keep PIW unchanged**; capture the offered set / featured exposure and change product-presentation logic |

![Held-out incremental evidence](outputs/figures/s0_s1_s2_evidence.png)

### S0 — No stable residual pattern: preserve PIW

Questionnaire detail and offer/exposure add little held-out diagnostic value beyond PIW-only.

**Decision: preserve the current PIW; do not redesign the questionnaire, add a preference model, or add workflow complexity solely to explain this purchase difference.**

The action in S0 is deliberate restraint: the evidence does not justify another client-explanation layer.

### S1 — Same risk ceiling, different investment orientation: use preference information within the eligible set

Two PIW-4 clients can still differ in growth orientation, investment horizon, and loss tolerance. PIW remains responsible for **how much product risk is allowed**; questionnaire composition may retain a different kind of signal about investment orientation.

Concretely, both clients remain inside the same PIW-eligible risk set. If the orientation signal is stable, it can be used as a **separate ranking, segmentation, or recommendation input within that eligible set**. For example, two clients who may both access R1–R4 could have growth-oriented versus income-oriented options prioritised differently without changing either client’s PIW ceiling.

**Decision: keep PIW as the suitability boundary. If the signal is used, use it only inside the PIW-eligible product set; do not change PIW scoring or raise the risk ceiling.**

This signal is an **investment-orientation proxy**. It does not claim to directly observe a client’s true latent preference, and this case does not implement a complete recommender system.

### S2 — The client saw a different product environment: change product presentation

Similar clients can receive different featured products, campaign categories, and visible risk ranges. In this scenario, offer/exposure records provide the strongest diagnostic signal.

The missing object is therefore not another client score. It is exposure data: which products were actually shown, which were featured, which campaign applied, and what risk range was visible. If those fields best explain the difference, the intervention belongs in product ranking, campaign, or interface-presentation logic.

**Decision: keep PIW unchanged; make the offered set and featured exposure traceable, then review and change the product-presentation process.**

<details>
<summary><strong>Optional technical evidence: what do the numbers mean?</strong></summary>

The plotted bars are paired increments in held-out R² across five deterministic splits:

- S0: maximum improvement is about **0.014**
- S1: questionnaire composition improves the metric by about **0.200**
- S2: offer/exposure information improves the metric by about **0.305**

R² is used only to compare diagnostic information layers. It is **not** an accuracy rate, a business-uplift percentage, or a causal effect.

</details>

## Optional robustness — what happens when measurements get noisier?

The core diagnostic signals weaken as questionnaire or offer/exposure measurements are perturbed, but they remain positive in the declared stress test. This is supporting technical evidence, not a separate business branch or acceptance gate.

This panel uses **one deterministic held-out split**. The main S0/S1/S2 figure reports the **mean across five repeated held-out splits**, so the displayed increments are not expected to match exactly.

![Measurement-error stress](outputs/figures/measurement_error_stress.png)

## Applies to all branches — test forward transfer

Ten generation seeds show that both periods are learnable on their own—later-period validation is the strongest of the five comparisons. The failure appears specifically when a relationship trained in the early period is transferred directly to the later period.

![Five-way multi-seed temporal validation](outputs/figures/s4_random_vs_forward.png)

**Decision: require forward validation and temporal monitoring before recalibration.**

S4 is a supporting validation lesson. It is not a fourth core business mechanism and does not claim that any real institution’s PIW has drifted.

## The resulting decision map

| Finding | System response |
|---|---|
| Rule semantics or references are invalid | Stop behavioural interpretation and repair the control layer |
| Added data provides no stable improvement | Preserve PIW; do not add a model or workflow for the surface difference |
| Questionnaire composition carries an investment-orientation signal | Keep the PIW ceiling unchanged; use the signal only within the PIW-eligible product set |
| Product offer/exposure drives the outcome | Capture the offered set / featured exposure and change product-presentation logic |
| Random validation does not transfer forward | Add forward validation and temporal monitoring |

PIW answers **“what risk boundary applies?”** A preference input can answer **“how should already-eligible options be prioritised?”** Exposure data answers **“what options did the client actually see?”** Keeping these responsibilities separate prevents the same purchase pattern from being routed to the wrong system layer.

## What this case demonstrates

- translating financial questionnaires and protective rules into a testable, traceable system;
- separating suitability constraints from investment-orientation signals and product exposure;
- locating a problem in the control, model, product process, or monitoring layer;
- translating analytical evidence into concrete system decisions;
- preserving a simpler design when evidence does not justify added complexity.

## Reproduce

```bash
python -m pip install -r requirements.lock
python -m pip install -e . --no-deps
python scripts/build_public_evidence.py
pytest -q
python scripts/execute_notebooks.py
```

The build uses deterministic seeds and regenerates synthetic data, evidence tables, English and Traditional Chinese figures, and the evidence manifest.

All public figures—including `decision_map.png`—are generated from repository code in `src/piw_diagnostics/visual_system.py`, `figures.py`, and `figures_zh.py` through the build script. No external or separately generated image asset is required.

## Evidence boundary

All clients and purchase outcomes are synthetic. The case demonstrates method, system design, and decision logic. It does not validate any institution’s real PIW model, real-client causal effects, or commercial uplift.

## Documentation

- [Methodology](docs/METHODOLOGY.md)
- [Evidence register](docs/EVIDENCE_REGISTER.md)
- [Regulatory and implementation mapping](docs/REGULATORY_MAPPING.md)
- [Public regulatory sources](docs/REGULATORY_SOURCES.csv)
- [Source and anonymisation](docs/SOURCE_AND_ANONYMISATION.md)
- [Known limitations](docs/KNOWN_LIMITATIONS.md)
