"""Diagnostic validation for PIW Financial Decision Diagnostics.

This stage moves beyond the exact-match generator gate. It creates near-matched
surface outcomes, varies mechanism strength, introduces measurement error, and
compares interpretable baselines with nonlinear benchmarks for both PIW utilisation
gap and product-category choice.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, log_loss, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


PROFILE_COLUMNS = [
    "profile_growth_score",
    "profile_knowledge_score",
    "profile_loss_tolerance",
    "profile_horizon_score",
    "profile_capacity_score",
]
BROAD_OFFER_COLUMNS = [
    "offered_count",
    "offered_min_risk",
    "offered_max_risk",
    "offered_mean_risk",
    "high_risk_available",
]
PRECISE_EXPOSURE_COLUMNS = ["featured_risk", "campaign_category_code"]

FEATURE_SETS: dict[str, list[str]] = {
    "PIW only": ["final_piw"],
    "PIW + questionnaire detail": ["final_piw", *PROFILE_COLUMNS],
    "PIW + broad product-shelf summary": ["final_piw", *BROAD_OFFER_COLUMNS],
    "PIW + product offer/exposure": [
        "final_piw",
        *BROAD_OFFER_COLUMNS,
        *PRECISE_EXPOSURE_COLUMNS,
    ],
    "Full": [
        "final_piw",
        *PROFILE_COLUMNS,
        *BROAD_OFFER_COLUMNS,
        *PRECISE_EXPOSURE_COLUMNS,
    ],
}

STRENGTHS = {"weak": 0.35, "moderate": 0.65, "strong": 1.00}


@dataclass(frozen=True)
class ValidationArtifacts:
    panel: pd.DataFrame
    gap_results: pd.DataFrame
    category_results: pd.DataFrame
    stress_results: pd.DataFrame
    surface_summary: pd.DataFrame
    conditional_distance: pd.DataFrame
    decision_cards: pd.DataFrame


def _stable_rng(seed: int, *tokens: str) -> np.random.Generator:
    token_value = sum(sum(bytearray(token.encode("utf-8"))) for token in tokens)
    return np.random.default_rng(seed + token_value * 1009)


def _near_match_surfaces(frame: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Add small scenario-specific outcome noise so surfaces are close, not identical."""
    rates = {"S0": 0.040, "S1": 0.060, "S2": 0.080}
    plus_prob = {"S0": 0.50, "S1": 0.44, "S2": 0.56}
    parts: list[pd.DataFrame] = []
    for scenario, group in frame.groupby("scenario", sort=True):
        rng = _stable_rng(seed, scenario, "near_match")
        group = group.copy().reset_index(drop=True)
        gap = group["piw_utilisation_gap"].to_numpy(dtype=int).copy()
        selected = rng.random(len(group)) < rates[scenario]
        direction = np.where(rng.random(len(group)) < plus_prob[scenario], 1, -1)
        gap[selected] = gap[selected] + direction[selected]
        max_gap = group["final_piw"].to_numpy(dtype=int) - 1
        gap = np.clip(gap, 0, max_gap)
        group["validation_gap_base"] = gap
        group["validation_purchased_risk_base"] = group["final_piw"].to_numpy(dtype=int) - gap
        parts.append(group)
    return pd.concat(parts, ignore_index=True)


def _build_strength_panel(frame: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Attenuate S1/S2 mechanisms by mixing their outcomes with S0 client-level outcomes."""
    s0 = (
        frame[frame["scenario"] == "S0"]
        .set_index("client_id")[["validation_gap_base", "product_category"]]
        .rename(columns={"validation_gap_base": "s0_gap", "product_category": "s0_category"})
    )
    rows: list[pd.DataFrame] = []
    for scenario, group in frame.groupby("scenario", sort=True):
        group = group.copy().join(s0, on="client_id")
        for strength_name, retain_prob in STRENGTHS.items():
            rng = _stable_rng(seed, scenario, strength_name, "strength")
            out = group.copy()
            if scenario == "S0":
                keep = np.ones(len(out), dtype=bool)
            else:
                keep = rng.random(len(out)) < retain_prob
            out["mechanism_strength"] = strength_name
            out["observed_gap"] = np.where(
                keep,
                out["validation_gap_base"],
                out["s0_gap"],
            ).astype(int)
            out["observed_purchased_risk"] = out["final_piw"] - out["observed_gap"]
            out["observed_product_category"] = np.where(
                keep,
                out["product_category"],
                out["s0_category"],
            )
            out["mechanism_retained"] = keep.astype(int)
            rows.append(out.drop(columns=["s0_gap", "s0_category"]))
    panel = pd.concat(rows, ignore_index=True)
    panel["validation_compliance"] = (
        panel["observed_purchased_risk"] <= panel["final_piw"]
    ).astype(int)
    return panel


def _apply_measurement_view(
    frame: pd.DataFrame,
    view: str,
    seed: int,
) -> pd.DataFrame:
    out = frame.copy()
    rng = _stable_rng(seed, str(frame["scenario"].iloc[0]), str(frame["mechanism_strength"].iloc[0]), view)
    if view in {"questionnaire_noise_20", "questionnaire_noise_35", "both_noise_20"}:
        rate = 0.35 if view == "questionnaire_noise_35" else 0.20
        for column in PROFILE_COLUMNS:
            values = out[column].to_numpy(dtype=float)
            noisy = np.clip(values + rng.normal(0.0, 0.28, len(out)), 0.0, 1.0)
            replace = rng.random(len(out)) < rate
            out.loc[replace, column] = noisy[replace]
    if view in {"exposure_noise_20", "exposure_noise_35", "both_noise_20"}:
        rate = 0.35 if view == "exposure_noise_35" else 0.20
        replace = rng.random(len(out)) < rate
        featured = out["featured_risk"].to_numpy(dtype=int)
        featured[replace] = np.clip(
            featured[replace] + rng.choice([-1, 1], replace.sum()),
            1,
            out.loc[replace, "final_piw"].to_numpy(dtype=int),
        )
        out["featured_risk"] = featured
        replace_cat = rng.random(len(out)) < rate
        out.loc[replace_cat, "campaign_category_code"] = rng.integers(0, 4, replace_cat.sum())
        for column in ["offered_count", "offered_min_risk", "offered_max_risk", "offered_mean_risk"]:
            replace_col = rng.random(len(out)) < rate
            values = out[column].to_numpy(dtype=float)
            values[replace_col] += rng.normal(0.0, 0.65, replace_col.sum())
            if column == "offered_count":
                values = np.maximum(1, np.rint(values))
            else:
                values = np.clip(values, 1, 6)
            out[column] = values
        out["high_risk_available"] = (
            out["offered_max_risk"] >= np.maximum(1, out["final_piw"] - 1)
        ).astype(int)
    return out


def _split(frame: pd.DataFrame, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    return train_test_split(
        frame,
        test_size=0.30,
        random_state=seed,
        stratify=frame["final_piw"],
    )


def _preprocessor(columns: Iterable[str]) -> ColumnTransformer:
    columns = list(columns)
    categorical = [column for column in columns if column == "campaign_category_code"]
    numeric = [column for column in columns if column not in categorical]
    transformers = []
    if numeric:
        transformers.append(("numeric", StandardScaler(), numeric))
    if categorical:
        transformers.append(("categorical", OneHotEncoder(handle_unknown="ignore"), categorical))
    return ColumnTransformer(transformers=transformers, remainder="drop")


def _gap_model(model_name: str, columns: list[str], seed: int) -> Pipeline:
    if model_name == "Interpretable ridge":
        estimator = Ridge(alpha=2.0)
    elif model_name == "Nonlinear benchmark":
        estimator = RandomForestRegressor(
            n_estimators=90,
            min_samples_leaf=24,
            max_features=0.85,
            random_state=seed,
            n_jobs=-1,
        )
    else:
        raise ValueError(model_name)
    return Pipeline([("preprocess", _preprocessor(columns)), ("model", estimator)])


def _category_model(model_name: str, columns: list[str], seed: int) -> Pipeline:
    if model_name == "Interpretable multinomial":
        estimator = LogisticRegression(
            C=1.0,
            max_iter=500,
            random_state=seed,
        )
    elif model_name == "Nonlinear benchmark":
        estimator = RandomForestClassifier(
            n_estimators=90,
            min_samples_leaf=18,
            max_features=0.85,
            random_state=seed,
            n_jobs=-1,
        )
    else:
        raise ValueError(model_name)
    return Pipeline([("preprocess", _preprocessor(columns)), ("model", estimator)])


def evaluate_gap(
    frame: pd.DataFrame,
    *,
    view: str,
    feature_sets: Iterable[str],
    seed: int,
    model_names: Iterable[str] | None = None,
) -> pd.DataFrame:
    viewed = _apply_measurement_view(frame, view, seed)
    train, test = _split(viewed, seed)
    rows = []
    selected_models = list(model_names) if model_names is not None else ["Interpretable ridge", "Nonlinear benchmark"]
    for feature_set in feature_sets:
        columns = FEATURE_SETS[feature_set]
        for model_name in selected_models:
            model = _gap_model(model_name, columns, seed)
            model.fit(train[columns], train["observed_gap"])
            pred = model.predict(test[columns])
            rows.append(
                {
                    "scenario": str(frame["scenario"].iloc[0]),
                    "mechanism_strength": str(frame["mechanism_strength"].iloc[0]),
                    "measurement_view": view,
                    "outcome": "PIW utilisation gap",
                    "model": model_name,
                    "feature_set": feature_set,
                    "r2": r2_score(test["observed_gap"], pred),
                    "mae": mean_absolute_error(test["observed_gap"], pred),
                }
            )
    return pd.DataFrame(rows)


def evaluate_category(
    frame: pd.DataFrame,
    *,
    view: str,
    feature_sets: Iterable[str],
    seed: int,
    model_names: Iterable[str] | None = None,
) -> pd.DataFrame:
    viewed = _apply_measurement_view(frame, view, seed)
    train, test = _split(viewed, seed)
    labels = sorted(frame["observed_product_category"].unique())
    rows = []
    selected_models = list(model_names) if model_names is not None else ["Interpretable multinomial", "Nonlinear benchmark"]
    for feature_set in feature_sets:
        columns = FEATURE_SETS[feature_set]
        for model_name in selected_models:
            model = _category_model(model_name, columns, seed)
            model.fit(train[columns], train["observed_product_category"])
            pred = model.predict(test[columns])
            proba = model.predict_proba(test[columns])
            model_labels = list(model.named_steps["model"].classes_)
            rows.append(
                {
                    "scenario": str(frame["scenario"].iloc[0]),
                    "mechanism_strength": str(frame["mechanism_strength"].iloc[0]),
                    "measurement_view": view,
                    "outcome": "Product category",
                    "model": model_name,
                    "feature_set": feature_set,
                    "macro_f1": f1_score(test["observed_product_category"], pred, average="macro"),
                    "log_loss": log_loss(
                        test["observed_product_category"],
                        proba,
                        labels=model_labels,
                    ),
                    "n_classes": len(labels),
                }
            )
    return pd.DataFrame(rows)


def _surface_summary(panel: pd.DataFrame) -> pd.DataFrame:
    return (
        panel.groupby(["mechanism_strength", "scenario"])
        .agg(
            n=("client_id", "size"),
            mean_final_piw=("final_piw", "mean"),
            mean_purchased_risk=("observed_purchased_risk", "mean"),
            mean_gap=("observed_gap", "mean"),
            sd_gap=("observed_gap", "std"),
            compliance_rate=("validation_compliance", "mean"),
        )
        .reset_index()
    )


def _realised_conditional_distances(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for strength, strength_frame in panel.groupby("mechanism_strength"):
        dist = (
            strength_frame.groupby(["scenario", "final_piw", "observed_gap"])
            .size()
            .rename("count")
            .reset_index()
        )
        dist["share"] = dist["count"] / dist.groupby(["scenario", "final_piw"])["count"].transform("sum")
        wide = dist.pivot_table(
            index=["final_piw", "observed_gap"],
            columns="scenario",
            values="share",
            fill_value=0.0,
        )
        scenarios = sorted(wide.columns)
        for i, left in enumerate(scenarios):
            for right in scenarios[i + 1 :]:
                rows.append(
                    {
                        "mechanism_strength": strength,
                        "left": left,
                        "right": right,
                        "conditional_l1_distance": float(np.abs(wide[left] - wide[right]).sum() / 2.0),
                    }
                )
    return pd.DataFrame(rows)


SURFACE_DIAGNOSTIC_SEEDS = tuple(range(20260804, 20261304))


def _scenario_gap_distribution(frame: pd.DataFrame) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Return P(gap | final PIW, scenario) and S0 PIW weights."""
    matrices: dict[str, np.ndarray] = {}
    for scenario in ["S0", "S1", "S2"]:
        subset = frame[frame["scenario"] == scenario]
        counts = np.zeros((6, 6), dtype=float)
        piw = subset["final_piw"].to_numpy(dtype=int) - 1
        gap = subset["validation_gap_base"].to_numpy(dtype=int)
        np.add.at(counts, (piw, gap), 1.0)
        totals = counts.sum(axis=1, keepdims=True)
        matrices[scenario] = np.divide(
            counts,
            totals,
            out=np.zeros_like(counts),
            where=totals > 0,
        )
    s0 = frame[frame["scenario"] == "S0"]
    weights = np.bincount(
        s0["final_piw"].to_numpy(dtype=int) - 1,
        minlength=6,
    ).astype(float)
    weights /= weights.sum()
    return matrices, weights


def _expected_mixture_surface_distances(
    base_frame: pd.DataFrame,
    *,
    seeds: Iterable[int] = SURFACE_DIAGNOSTIC_SEEDS,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate expected scenario surfaces under the declared retention mixture.

    The realised weak/moderate panels contain Bernoulli retention noise. This
    diagnostic integrates over that draw, then uses the S0 final-PIW distribution
    to calculate a population-weighted total-variation distance.
    """
    rows: list[dict[str, object]] = []
    pairs = [("S0", "S1"), ("S0", "S2"), ("S1", "S2")]
    for seed in seeds:
        approximate = _near_match_surfaces(base_frame, int(seed))
        matrices, piw_weights = _scenario_gap_distribution(approximate)
        for strength_name, retain_probability in STRENGTHS.items():
            expected = {
                "S0": matrices["S0"],
                "S1": (
                    retain_probability * matrices["S1"]
                    + (1.0 - retain_probability) * matrices["S0"]
                ),
                "S2": (
                    retain_probability * matrices["S2"]
                    + (1.0 - retain_probability) * matrices["S0"]
                ),
            }
            for left, right in pairs:
                tv_by_piw = 0.5 * np.abs(expected[left] - expected[right]).sum(axis=1)
                rows.append({
                    "seed": int(seed),
                    "mechanism_strength": strength_name,
                    "mechanism_retention_probability": retain_probability,
                    "left": left,
                    "right": right,
                    "population_weighted_tv": float((tv_by_piw * piw_weights).sum()),
                    "equal_weight_mean_tv": float(tv_by_piw.mean()),
                })
    raw = pd.DataFrame(rows)
    summary = (
        raw.groupby(
            ["left", "right", "mechanism_strength", "mechanism_retention_probability"]
        )
        .agg(
            mean_population_weighted_tv=("population_weighted_tv", "mean"),
            sd_population_weighted_tv=("population_weighted_tv", "std"),
            p95_population_weighted_tv=("population_weighted_tv", lambda x: x.quantile(0.95)),
            p99_population_weighted_tv=("population_weighted_tv", lambda x: x.quantile(0.99)),
            max_population_weighted_tv=("population_weighted_tv", "max"),
        )
        .reset_index()
    )
    return raw, summary


def _decision_cards(gap: pd.DataFrame, category: pd.DataFrame) -> pd.DataFrame:
    g = gap[(gap["mechanism_strength"] == "moderate") & (gap["measurement_view"] == "complete")]
    c = category[(category["mechanism_strength"] == "moderate") & (category["measurement_view"] == "complete")]
    cards = []
    definitions = {
        "S0": {
            "public_name": "The existing risk profile is sufficient",
            "observed_signal": "Clients with the same PIW still choose different risk levels and product categories.",
            "decision": "Preserve the PIW core, monitor calibration, and avoid an unsupported model layer.",
            "wrong_action": "Treating residual noise as a stable preference or exposure mechanism.",
        },
        "S1": {
            "public_name": "Client preferences carry the missing signal",
            "observed_signal": "The aggregate PIW utilisation pattern resembles S0 and S2, but questionnaire composition explains within-PIW choices.",
            "decision": "Keep PIW as the suitability ceiling and use the orientation signal only within the PIW-eligible set for ranking, segmentation, or recommendation input.",
            "wrong_action": "Redesigning the protective PIW rules to encode product preferences.",
        },
        "S2": {
            "public_name": "Product exposure drives the pattern",
            "observed_signal": "The aggregate PIW utilisation pattern resembles S0 and S1, but recorded offers and featured products explain the choice.",
            "decision": "Review product shelf and exposure allocation, and capture precise offer records before changing the questionnaire.",
            "wrong_action": "Changing PIW or adding a preference model while the product environment remains unchanged.",
        },
    }
    for scenario, info in definitions.items():
        gap_slice = g[g["scenario"] == scenario].pivot(index="model", columns="feature_set", values="r2")
        cat_f1 = c[c["scenario"] == scenario].pivot(index="model", columns="feature_set", values="macro_f1")
        cat_loss = c[c["scenario"] == scenario].pivot(index="model", columns="feature_set", values="log_loss")
        model = "Interpretable ridge"
        cat_model = "Interpretable multinomial"
        cards.append(
            {
                "scenario": scenario,
                **info,
                "piw_only_gap_r2": float(gap_slice.loc[model, "PIW only"]),
                "questionnaire_gap_increment": float(
                    gap_slice.loc[model, "PIW + questionnaire detail"] - gap_slice.loc[model, "PIW only"]
                ),
                "offer_exposure_gap_increment": float(
                    gap_slice.loc[model, "PIW + product offer/exposure"] - gap_slice.loc[model, "PIW only"]
                ),
                "questionnaire_category_logloss_reduction": float(
                    cat_loss.loc[cat_model, "PIW only"] - cat_loss.loc[cat_model, "PIW + questionnaire detail"]
                ),
                "offer_exposure_category_logloss_reduction": float(
                    cat_loss.loc[cat_model, "PIW only"] - cat_loss.loc[cat_model, "PIW + product offer/exposure"]
                ),
                "questionnaire_category_f1_increment": float(
                    cat_f1.loc[cat_model, "PIW + questionnaire detail"] - cat_f1.loc[cat_model, "PIW only"]
                ),
                "offer_exposure_category_f1_increment": float(
                    cat_f1.loc[cat_model, "PIW + product offer/exposure"] - cat_f1.loc[cat_model, "PIW only"]
                ),
            }
        )
    return pd.DataFrame(cards)


def run_validation(base_frame: pd.DataFrame, *, seed: int = 20260804) -> ValidationArtifacts:
    approximate = _near_match_surfaces(base_frame, seed)
    panel = _build_strength_panel(approximate, seed)

    main_gap = []
    main_category = []
    main_features = [
        "PIW only",
        "PIW + questionnaire detail",
        "PIW + product offer/exposure",
        "Full",
    ]
    for (scenario, strength), group in panel.groupby(["scenario", "mechanism_strength"], sort=True):
        eval_seed = seed + sum(bytearray(f"{scenario}-{strength}".encode()))
        main_gap.append(evaluate_gap(group, view="complete", feature_sets=main_features, seed=eval_seed))
        main_category.append(evaluate_category(group, view="complete", feature_sets=main_features, seed=eval_seed))
    gap_results = pd.concat(main_gap, ignore_index=True)
    category_results = pd.concat(main_category, ignore_index=True)

    # Targeted stress tests at moderate mechanism strength.
    stress = []
    s1 = panel[(panel["scenario"] == "S1") & (panel["mechanism_strength"] == "moderate")]
    for view in ["complete", "questionnaire_noise_20", "questionnaire_noise_35"]:
        stress.append(evaluate_gap(s1, view=view, feature_sets=["PIW only", "PIW + questionnaire detail", "Full"], seed=seed + 111))
        stress.append(evaluate_category(s1, view=view, feature_sets=["PIW only", "PIW + questionnaire detail", "Full"], seed=seed + 112))
    s2 = panel[(panel["scenario"] == "S2") & (panel["mechanism_strength"] == "moderate")]
    for view in ["complete", "exposure_noise_20", "exposure_noise_35"]:
        stress.append(evaluate_gap(s2, view=view, feature_sets=["PIW only", "PIW + broad product-shelf summary", "PIW + product offer/exposure", "Full"], seed=seed + 211))
        stress.append(evaluate_category(s2, view=view, feature_sets=["PIW only", "PIW + broad product-shelf summary", "PIW + product offer/exposure", "Full"], seed=seed + 212))
    stress_results = pd.concat(stress, ignore_index=True, sort=False)

    surface_summary = _surface_summary(panel)
    conditional_distance = _realised_conditional_distances(panel)
    decision_cards = _decision_cards(gap_results, category_results)
    return ValidationArtifacts(
        panel=panel,
        gap_results=gap_results,
        category_results=category_results,
        stress_results=stress_results,
        surface_summary=surface_summary,
        conditional_distance=conditional_distance,
        decision_cards=decision_cards,
    )


@dataclass(frozen=True)
class PublicDiagnosticArtifacts:
    panel: pd.DataFrame
    repeated_raw: pd.DataFrame
    repeated_summary: pd.DataFrame
    decision_cards: pd.DataFrame
    surface_summary: pd.DataFrame
    conditional_distance_realised: pd.DataFrame
    conditional_distance_expected_raw: pd.DataFrame
    conditional_distance_expected_summary: pd.DataFrame
    stress_results: pd.DataFrame


def run_public_diagnostics(
    base_frame: pd.DataFrame,
    *,
    seed: int = 20260804,
    split_seeds: Iterable[int] = (20260811, 20260812, 20260813, 20260814, 20260815),
) -> PublicDiagnosticArtifacts:
    """Run the exact interpretable evidence used by the public case.

    The public build excludes the heavier nonlinear benchmark because no public
    claim depends on it. The same near-match and mechanism-strength construction
    is retained, followed by five repeated held-out splits.
    """
    approximate = _near_match_surfaces(base_frame, seed)
    panel = _build_strength_panel(approximate, seed)
    moderate = panel[panel["mechanism_strength"] == "moderate"]
    frames: list[pd.DataFrame] = []
    features = [
        "PIW only",
        "PIW + questionnaire detail",
        "PIW + product offer/exposure",
        "Full",
    ]
    for split_seed in split_seeds:
        for _, group in moderate.groupby("scenario", sort=True):
            gap = evaluate_gap(
                group,
                view="complete",
                feature_sets=features,
                seed=int(split_seed),
                model_names=["Interpretable ridge"],
            )
            category = evaluate_category(
                group,
                view="complete",
                feature_sets=features,
                seed=int(split_seed),
                model_names=["Interpretable multinomial"],
            )
            gap["split_seed"] = int(split_seed)
            category["split_seed"] = int(split_seed)
            frames.extend([gap, category])
    repeated_raw = pd.concat(frames, ignore_index=True, sort=False)
    repeated_summary = (
        repeated_raw.groupby(["scenario", "outcome", "model", "feature_set"], dropna=False)
        .agg(
            r2_mean=("r2", "mean"),
            r2_sd=("r2", "std"),
            mae_mean=("mae", "mean"),
            macro_f1_mean=("macro_f1", "mean"),
            macro_f1_sd=("macro_f1", "std"),
            log_loss_mean=("log_loss", "mean"),
        )
        .reset_index()
    )

    # Decision cards are calculated from the five-split mean evidence.
    cards = []
    definitions = {
        "S0": (
            "Preserve the existing PIW layer",
            "No additional layer produces a stable material increment.",
            "Keep PIW and avoid unsupported complexity.",
        ),
        "S1": (
            "Use preference information within the PIW-eligible set",
            "Questionnaire composition retains within-PIW information.",
            "Keep the PIW ceiling unchanged and use the signal only inside the eligible product set.",
        ),
        "S2": (
            "Capture exposure and change product presentation",
            "Offer/exposure data dominates the diagnostic evidence.",
            "Keep PIW unchanged; capture the offered set and featured exposure, then change product-presentation logic.",
        ),
    }
    gap = repeated_summary[repeated_summary["outcome"] == "PIW utilisation gap"]
    for scenario, (title, signal, decision) in definitions.items():
        table = gap[gap["scenario"] == scenario].set_index("feature_set")
        piw = float(table.loc["PIW only", "r2_mean"])
        q = float(table.loc["PIW + questionnaire detail", "r2_mean"])
        offer = float(table.loc["PIW + product offer/exposure", "r2_mean"])
        cards.append({
            "scenario": scenario,
            "title": title,
            "signal": signal,
            "piw_only_r2": piw,
            "questionnaire_increment": q - piw,
            "offer_exposure_increment": offer - piw,
            "decision": decision,
        })

    stress_parts = []
    s1 = moderate[moderate["scenario"] == "S1"]
    for view in ["complete", "questionnaire_noise_20", "questionnaire_noise_35"]:
        stress_parts.append(evaluate_gap(
            s1, view=view,
            feature_sets=["PIW only", "PIW + questionnaire detail", "Full"],
            seed=seed + 111,
            model_names=["Interpretable ridge"],
        ))
    s2 = moderate[moderate["scenario"] == "S2"]
    for view in ["complete", "exposure_noise_20", "exposure_noise_35"]:
        stress_parts.append(evaluate_gap(
            s2, view=view,
            feature_sets=[
                "PIW only", "PIW + broad product-shelf summary",
                "PIW + product offer/exposure", "Full"
            ],
            seed=seed + 211,
            model_names=["Interpretable ridge"],
        ))

    expected_raw, expected_summary = _expected_mixture_surface_distances(base_frame)

    return PublicDiagnosticArtifacts(
        panel=panel,
        repeated_raw=repeated_raw,
        repeated_summary=repeated_summary,
        decision_cards=pd.DataFrame(cards),
        surface_summary=_surface_summary(panel),
        conditional_distance_realised=_realised_conditional_distances(panel),
        conditional_distance_expected_raw=expected_raw,
        conditional_distance_expected_summary=expected_summary,
        stress_results=pd.concat(stress_parts, ignore_index=True, sort=False),
    )
