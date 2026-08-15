# Regulatory and Implementation Mapping

The public sources support the **information domains and suitability purpose** of the PIW/KYC mechanism. They do not prescribe this artifact's exact answer options, scores, six PIW bands, caps, or executable thresholds.

The configuration therefore records two independent dimensions:

- `normative`: the public regulatory or operating context for the information domain or control purpose;
- `implementation`: how the exact scoring, aggregation, threshold, control, or output is operationalised in this reconstruction.

Examples:

| Item | Normative basis | Implementation basis | Meaning |
|---|---|---|---|
| Q3 occupation | `product_specific_regulatory_context` | `operationalised_scoring` | Occupation is a recognised KYC factor; the two-point treatment is not a regulatory score. |
| Q8/Q9 consistency | `general_suitability_regulatory_baseline` | `operationalised_threshold` | Risk understanding and experience must be assessed; the executable inconsistency threshold is an implementation choice. |
| PIW bands | `general_suitability_regulatory_baseline` | `operationalised_threshold` | Risk classification is required; the six bands and cut points are reconstructed. |
| Risk-level eligibility | `general_suitability_regulatory_baseline` | `operationalised_control` | Customer and product risk must be matched; `product risk <= final PIW` is this artifact's bounded implementation. |

The complete item-level matrix is in [`REGULATORY_MAPPING.csv`](REGULATORY_MAPPING.csv). Source titles, dates, roles, and URLs are in [`REGULATORY_SOURCES.csv`](REGULATORY_SOURCES.csv).

No item is described as a direct regulatory score or threshold unless a public rule actually prescribes that exact implementation.
