
"""Bounded S4 temporal-drift module.

This module is intentionally separate from the historical S3/S4 integration stage.
It generates S4 outcomes directly from period-specific mechanisms. It does not
reassign existing outcomes by rank and does not require lifecycle-platform features.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROFILE_COLUMNS = [
    "profile_growth_score",
    "profile_knowledge_score",
    "profile_loss_tolerance",
    "profile_horizon_score",
    "profile_capacity_score",
]
MODEL_COLUMNS = ["final_piw", *PROFILE_COLUMNS]


@dataclass(frozen=True)
class S4Artifacts:
    panel: pd.DataFrame
    temporal_metrics: pd.DataFrame
    placebo_metrics: pd.DataFrame
    coefficients: pd.DataFrame
    multi_seed_metrics: pd.DataFrame
    multi_seed_summary: pd.DataFrame
    surface_summary: pd.DataFrame
    acceptance_report: pd.DataFrame
    decision_card: pd.DataFrame


def _ridge() -> Pipeline:
    return Pipeline([
        ("scale", StandardScaler()),
        ("model", Ridge(alpha=2.0)),
    ])


def _fit(train: pd.DataFrame, test: pd.DataFrame, columns: list[str]) -> tuple[float, float]:
    model = _ridge()
    model.fit(train[columns], train["observed_gap"])
    pred = model.predict(test[columns])
    return (
        float(r2_score(test["observed_gap"], pred)),
        float(mean_absolute_error(test["observed_gap"], pred)),
    )


def _standardise(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    sd = float(values.std())
    if sd <= 0:
        raise ValueError("Cannot standardise a constant mechanism score.")
    return (values - float(values.mean())) / sd


def _match_synthetic_mean(
    piw: np.ndarray,
    score: np.ndarray,
    noise: np.ndarray,
    *,
    target_mean_gap: float,
    effect_strength: float,
    piw_slope: float = 0.36,
) -> tuple[np.ndarray, float]:
    """Choose a synthetic intercept so two regimes have comparable mean surfaces.

    This targets a declared synthetic design mean. It does not use historical or
    institution-derived outcome distributions.
    """
    low, high = -3.0, 4.0
    for _ in range(60):
        intercept = (low + high) / 2.0
        latent = intercept + piw_slope * (piw - 1) - effect_strength * score + noise
        gap = np.rint(latent).astype(int)
        gap = np.clip(gap, 0, piw - 1)
        if float(gap.mean()) < target_mean_gap:
            low = intercept
        else:
            high = intercept

    intercept = (low + high) / 2.0
    latent = intercept + piw_slope * (piw - 1) - effect_strength * score + noise
    gap = np.rint(latent).astype(int)
    gap = np.clip(gap, 0, piw - 1)
    return gap, float(intercept)


def generate_s4(
    base_s1: pd.DataFrame,
    *,
    seed: int,
    target_mean_gap: float = 0.96,
    effect_strength: float = 0.65,
    noise_sd: float = 0.60,
) -> pd.DataFrame:
    required = {"client_id", "final_piw", *PROFILE_COLUMNS}
    missing = sorted(required - set(base_s1.columns))
    if missing:
        raise ValueError(f"Missing S1 columns: {missing}")

    frame = base_s1.copy().reset_index(drop=True)
    rng = np.random.default_rng(seed)

    growth = frame["profile_growth_score"].to_numpy(float)
    knowledge = frame["profile_knowledge_score"].to_numpy(float)
    loss = frame["profile_loss_tolerance"].to_numpy(float)
    horizon = frame["profile_horizon_score"].to_numpy(float)
    capacity = frame["profile_capacity_score"].to_numpy(float)
    piw = frame["final_piw"].to_numpy(int)

    early_score = _standardise(
        1.20 * growth
        + 0.90 * loss
        + 0.25 * knowledge
        - 0.20 * horizon
    )
    later_score = _standardise(
        -0.70 * growth
        - 0.40 * loss
        + 1.20 * horizon
        + 1.00 * capacity
        + 0.15 * knowledge
    )

    early_gap, early_intercept = _match_synthetic_mean(
        piw,
        early_score,
        rng.normal(0.0, noise_sd, len(frame)),
        target_mean_gap=target_mean_gap,
        effect_strength=effect_strength,
    )
    later_gap, later_intercept = _match_synthetic_mean(
        piw,
        later_score,
        rng.normal(0.0, noise_sd, len(frame)),
        target_mean_gap=target_mean_gap,
        effect_strength=effect_strength,
    )

    early = frame.copy()
    early["period"] = "early"
    early["period_code"] = 0
    early["observed_gap"] = early_gap
    early["mechanism_score"] = early_score
    early["synthetic_intercept"] = early_intercept

    later = frame.copy()
    later["period"] = "later"
    later["period_code"] = 1
    later["observed_gap"] = later_gap
    later["mechanism_score"] = later_score
    later["synthetic_intercept"] = later_intercept

    panel = pd.concat([early, later], ignore_index=True)
    panel["observed_purchased_risk"] = panel["final_piw"] - panel["observed_gap"]
    panel["validation_compliance"] = (
        panel["observed_purchased_risk"] <= panel["final_piw"]
    ).astype(int)
    panel["scenario"] = "S4"
    panel["record_id"] = (
        "S4-" + panel["client_id"].astype(str) + "-" + panel["period"].astype(str)
    )
    return panel


def temporal_metrics(panel: pd.DataFrame, *, split_seed: int) -> pd.DataFrame:
    rows: list[dict[str, object]] = []

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=split_seed)
    train_idx, test_idx = next(splitter.split(panel, groups=panel["client_id"]))
    r2, mae = _fit(panel.iloc[train_idx], panel.iloc[test_idx], MODEL_COLUMNS)
    rows.append({
        "evaluation": "Random grouped holdout",
        "train_period": "mixed",
        "test_period": "mixed",
        "r2": r2,
        "mae": mae,
    })

    early = panel[panel["period"] == "early"]
    later = panel[panel["period"] == "later"]
    r2, mae = _fit(early, later, MODEL_COLUMNS)
    rows.append({
        "evaluation": "Forward temporal holdout",
        "train_period": "early",
        "test_period": "later",
        "r2": r2,
        "mae": mae,
    })

    for offset, (period, period_frame) in enumerate(
        [("early", early), ("later", later)]
    ):
        train, test = train_test_split(
            period_frame,
            test_size=0.30,
            random_state=split_seed + offset,
            stratify=period_frame["final_piw"],
        )
        r2, mae = _fit(train, test, MODEL_COLUMNS)
        rows.append({
            "evaluation": f"Within-{period} holdout",
            "train_period": period,
            "test_period": period,
            "r2": r2,
            "mae": mae,
        })

    aware = panel.copy()
    interaction_columns = []
    for column in PROFILE_COLUMNS:
        interaction = f"later_x_{column}"
        aware[interaction] = aware["period_code"] * aware[column]
        interaction_columns.append(interaction)

    aware_columns = [*MODEL_COLUMNS, "period_code", *interaction_columns]
    train_idx, test_idx = next(
        GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=split_seed).split(
            aware, groups=aware["client_id"]
        )
    )
    r2, mae = _fit(aware.iloc[train_idx], aware.iloc[test_idx], aware_columns)
    rows.append({
        "evaluation": "Period-aware grouped holdout",
        "train_period": "mixed_with_interactions",
        "test_period": "mixed_with_interactions",
        "r2": r2,
        "mae": mae,
    })

    return pd.DataFrame(rows)


def true_placebo_breakpoints(
    panel: pd.DataFrame,
    *,
    seed: int,
    iterations: int = 20,
    train_share: float = 0.60,
) -> pd.DataFrame:
    """Create fake breakpoints inside a stationary regime.

    Each placebo split stays entirely within one period. A good within-regime
    transfer result is therefore a valid counterpoint to the true early→later cut.
    """
    rows: list[dict[str, object]] = []
    for period_index, period in enumerate(["early", "later"]):
        frame = panel[panel["period"] == period].reset_index(drop=True)
        n_train = int(len(frame) * train_share)
        for iteration in range(iterations):
            rng = np.random.default_rng(seed + period_index * 1000 + iteration)
            order = rng.permutation(len(frame))
            train = frame.iloc[order[:n_train]]
            test = frame.iloc[order[n_train:]]
            r2, mae = _fit(train, test, MODEL_COLUMNS)
            rows.append({
                "period": period,
                "iteration": iteration + 1,
                "train_n": len(train),
                "test_n": len(test),
                "r2": r2,
                "mae": mae,
            })
    return pd.DataFrame(rows)


def coefficient_table(panel: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for period in ["early", "later"]:
        frame = panel[panel["period"] == period]
        model = _ridge()
        model.fit(frame[MODEL_COLUMNS], frame["observed_gap"])
        coefficients = model.named_steps["model"].coef_
        for feature, coefficient in zip(MODEL_COLUMNS, coefficients):
            rows.append({
                "period": period,
                "feature": feature,
                "standardised_coefficient": float(coefficient),
            })
    return pd.DataFrame(rows)


def multi_seed_evaluation(
    base_s1: pd.DataFrame,
    *,
    generation_seeds: Iterable[int],
    split_seed_offset: int = 500,
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for seed in generation_seeds:
        panel = generate_s4(base_s1, seed=int(seed))
        metrics = temporal_metrics(panel, split_seed=int(seed) + split_seed_offset)
        lookup = metrics.set_index("evaluation")["r2"]
        rows.append({
            "generation_seed": int(seed),
            "random_grouped_r2": float(lookup["Random grouped holdout"]),
            "forward_r2": float(lookup["Forward temporal holdout"]),
            "within_early_r2": float(lookup["Within-early holdout"]),
            "within_later_r2": float(lookup["Within-later holdout"]),
            "period_aware_r2": float(lookup["Period-aware grouped holdout"]),
            "random_minus_forward": float(
                lookup["Random grouped holdout"] - lookup["Forward temporal holdout"]
            ),
            "surface_mean_difference": float(
                panel.groupby("period")["observed_gap"].mean().max()
                - panel.groupby("period")["observed_gap"].mean().min()
            ),
        })
    return pd.DataFrame(rows)


def build_acceptance(
    panel: pd.DataFrame,
    metrics: pd.DataFrame,
    placebo: pd.DataFrame,
    multi_seed: pd.DataFrame,
) -> pd.DataFrame:
    lookup = metrics.set_index("evaluation")["r2"]
    mean_gap = panel.groupby("period")["observed_gap"].mean()
    placebo_mean = float(placebo["r2"].mean())
    forward_r2 = float(lookup["Forward temporal holdout"])

    checks = [
        (
            "Period mean-gap surfaces are near-matched",
            float(mean_gap.max() - mean_gap.min()),
            "<=",
            0.01,
        ),
        (
            "Compliance remains intact",
            float(panel["validation_compliance"].mean()),
            ">=",
            1.0,
        ),
        (
            "Random grouped holdout looks usable",
            float(lookup["Random grouped holdout"]),
            ">=",
            0.20,
        ),
        (
            "Forward transfer reveals failure",
            forward_r2,
            "<=",
            0.05,
        ),
        (
            "Early regime is internally learnable",
            float(lookup["Within-early holdout"]),
            ">=",
            0.20,
        ),
        (
            "Later regime is internally learnable",
            float(lookup["Within-later holdout"]),
            ">=",
            0.30,
        ),
        (
            "Period-aware model improves on period-blind random model",
            float(
                lookup["Period-aware grouped holdout"]
                - lookup["Random grouped holdout"]
            ),
            ">=",
            0.08,
        ),
        (
            "True within-regime placebo exceeds true forward transfer",
            placebo_mean - forward_r2,
            ">=",
            0.20,
        ),
        (
            "Multi-seed random-forward gap is stable",
            float(multi_seed["random_minus_forward"].mean()),
            ">=",
            0.20,
        ),
        (
            "At least 90% of seeds expose weak forward transfer",
            float((multi_seed["forward_r2"] <= 0.05).mean()),
            ">=",
            0.90,
        ),
    ]

    rows = []
    for check, value, operator, threshold in checks:
        if operator == "<=":
            passed = value <= threshold
        elif operator == ">=":
            passed = value >= threshold
        else:
            raise ValueError(operator)
        rows.append({
            "check": check,
            "value": value,
            "operator": operator,
            "threshold": threshold,
            "status": "PASS" if passed else "FAIL",
        })
    return pd.DataFrame(rows)


def run_stage(
    base_s1_path: Path,
    output_dir: Path,
    *,
    primary_seed: int = 20260901,
) -> S4Artifacts:
    output_dir.mkdir(parents=True, exist_ok=True)
    source = pd.read_csv(base_s1_path)
    base_s1 = source[source["scenario"] == "S1"].copy()
    if base_s1.empty:
        raise ValueError("No S1 rows found.")

    panel = generate_s4(base_s1, seed=primary_seed)
    metrics = temporal_metrics(panel, split_seed=primary_seed + 500)
    placebo = true_placebo_breakpoints(panel, seed=primary_seed + 700)
    coefficients = coefficient_table(panel)
    multi_seed = multi_seed_evaluation(
        base_s1, generation_seeds=range(20260901, 20260911)
    )
    multi_seed_summary = (
        multi_seed.drop(columns=["generation_seed"])
        .agg(["mean", "std", "min", "max"])
        .reset_index(names="summary")
    )
    surface = (
        panel.groupby("period")
        .agg(
            n=("record_id", "size"),
            mean_final_piw=("final_piw", "mean"),
            mean_purchased_risk=("observed_purchased_risk", "mean"),
            mean_gap=("observed_gap", "mean"),
            sd_gap=("observed_gap", "std"),
            compliance_rate=("validation_compliance", "mean"),
        )
        .reset_index()
    )
    acceptance = build_acceptance(panel, metrics, placebo, multi_seed)
    decision_card = pd.DataFrame([{
        "scenario": "S4",
        "public_name": "Random validation can hide temporal failure",
        "public_role": "supporting_monitoring_module",
        "observed_signal": (
            "A period-blind random split remains usable while an earlier-period "
            "model fails to transfer to the later regime."
        ),
        "evidence_sufficient_to_justify": (
            "Add forward validation and temporal monitoring before recalibration."
        ),
        "not_supported": (
            "A claim that a real institution's PIW has drifted or that a fixed "
            "recalibration schedule is required."
        ),
    }])

    panel.to_csv(output_dir / "s4_repaired_panel.csv", index=False)
    metrics.to_csv(output_dir / "s4_temporal_metrics.csv", index=False)
    placebo.to_csv(output_dir / "s4_true_placebo_metrics.csv", index=False)
    coefficients.to_csv(output_dir / "s4_coefficient_shift.csv", index=False)
    multi_seed.to_csv(output_dir / "s4_multi_seed_metrics.csv", index=False)
    multi_seed_summary.to_csv(output_dir / "s4_multi_seed_summary.csv", index=False)
    surface.to_csv(output_dir / "s4_surface_summary.csv", index=False)
    acceptance.to_csv(output_dir / "s4_acceptance_report.csv", index=False)
    decision_card.to_csv(output_dir / "s4_decision_card.csv", index=False)

    return S4Artifacts(
        panel=panel,
        temporal_metrics=metrics,
        placebo_metrics=placebo,
        coefficients=coefficients,
        multi_seed_metrics=multi_seed,
        multi_seed_summary=multi_seed_summary,
        surface_summary=surface,
        acceptance_report=acceptance,
        decision_card=decision_card,
    )
