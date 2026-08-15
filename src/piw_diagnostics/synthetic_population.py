"""Formal S0-S2 synthetic-data generators for PIW Financial Decision Diagnostics.

The tranche creates three observationally confusable worlds with different ground-truth
mechanisms. All questionnaire scoring and protective-rule resolution is delegated to
the accepted PIW engine foundation.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
import sys

import numpy as np
import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]

from piw_control.engine import PIWEngine


@dataclass(frozen=True)
class GeneratedTranche:
    analysis: pd.DataFrame
    truth: pd.DataFrame
    products: pd.DataFrame
    calibration: pd.DataFrame
    rule_triggers: pd.DataFrame


def _load_yaml(path: Path) -> dict[str, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"Expected mapping in {path}")
    return loaded


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _ordinal_choice(
    rng: np.random.Generator,
    score: np.ndarray,
    option_ids: list[str],
    *,
    noise: float = 0.15,
) -> np.ndarray:
    noisy = np.clip(score + rng.normal(0.0, noise, len(score)), 0.0, 0.999999)
    index = np.minimum((noisy * len(option_ids)).astype(int), len(option_ids) - 1)
    return np.asarray(option_ids, dtype=object)[index]


def _sample_q0(rng: np.random.Generator, n: int) -> np.ndarray:
    # Minor and high-age groups are retained at low rates so the protective rules are exercised.
    options = np.array(
        ["Q0_O1", "Q0_O2", "Q0_O3", "Q0_O4", "Q0_O5", "Q0_O6", "Q0_O7", "Q0_O8"],
        dtype=object,
    )
    probs = np.array([0.0005, 0.0070, 0.1000, 0.2200, 0.2500, 0.2200, 0.1875, 0.0150])
    return rng.choice(options, size=n, p=probs / probs.sum())


def _build_candidate_profiles(
    rng: np.random.Generator,
    n: int,
    engine: PIWEngine,
) -> pd.DataFrame:
    corr = np.array(
        [
            [1.00, 0.35, 0.25, 0.20, 0.30],
            [0.35, 1.00, 0.35, 0.20, 0.45],
            [0.25, 0.35, 1.00, 0.10, 0.25],
            [0.20, 0.20, 0.10, 1.00, 0.10],
            [0.30, 0.45, 0.25, 0.10, 1.00],
        ]
    )
    z = rng.multivariate_normal(np.zeros(5), corr, size=n)
    # A latent risk-capacity mixture creates realistic low, middle, and high score strata
    # before any protective rule is applied. This prevents low final PIW levels from
    # being populated mainly through downgrade rules during post-stratification.
    segment_shift = rng.choice([-2.55, -1.15, 0.05, 1.45], size=n, p=[0.10, 0.17, 0.51, 0.22])
    z[:, 0] += 1.00 * segment_shift
    z[:, 1] += 0.72 * segment_shift
    z[:, 2] += 0.48 * segment_shift
    z[:, 3] -= 0.18 * segment_shift
    z[:, 4] += 0.92 * segment_shift
    u = _sigmoid(z)
    risk_capacity, knowledge, horizon, liquidity, growth = u.T
    income_pref = np.clip(1.0 - growth + rng.normal(0, 0.12, n), 0, 1)

    q0 = _sample_q0(rng, n)
    q1 = _ordinal_choice(rng, 0.55 * knowledge + 0.45 * risk_capacity, [f"Q1_O{i}" for i in range(2, 5)])
    q1[rng.random(n) < 0.015] = "Q1_O1"
    q2 = _ordinal_choice(rng, risk_capacity, [f"Q2_O{i}" for i in range(1, 6)])
    finance_prob = np.clip(0.03 + 0.20 * knowledge, 0, 0.28)
    q3 = np.where(rng.random(n) < finance_prob, "Q3_O1", "Q3_O2")

    wealth_signal = 0.65 * risk_capacity + 0.35 * growth
    q4_index = np.digitize(wealth_signal + rng.normal(0, 0.35, n), [-0.2, 0.45, 0.65, 0.85])
    q4 = np.asarray([f"Q4_O{i}" for i in range(1, 6)], dtype=object)[np.clip(q4_index, 0, 4)]

    q5_score = 0.60 * growth + 0.35 * risk_capacity + rng.normal(0, 0.28, n)
    q5 = _ordinal_choice(rng, q5_score, [f"Q5_O{i}" for i in range(2, 6)], noise=0.12)
    # Principal protection is a sparse explicit group, matching its role as a protective trigger.
    principal_mask = rng.random(n) < 0.0042
    q5[principal_mask] = "Q5_O1"

    q6 = _ordinal_choice(rng, 0.65 * growth + 0.35 * risk_capacity, [f"Q6_O{i}" for i in range(1, 6)])
    q7 = _ordinal_choice(rng, 0.70 * knowledge + 0.30 * risk_capacity, [f"Q7_O{i}" for i in range(1, 5)])
    q8 = _ordinal_choice(rng, knowledge, [f"Q8_O{i}" for i in range(1, 6)], noise=0.18)

    # Q9 records the highest-risk product family previously experienced. Noise deliberately
    # creates a measurable knowledge/experience inconsistency without dictating the outcome.
    q9_rank = np.clip(
        np.rint(1 + 6 * np.clip(0.70 * knowledge + 0.25 * risk_capacity + rng.normal(0, 0.22, n), 0, 1)),
        1,
        7,
    ).astype(int)
    q9 = [[f"Q9_O{rank}"] for rank in q9_rank]

    q10 = _ordinal_choice(rng, 0.75 * risk_capacity + 0.25 * growth, [f"Q10_O{i}" for i in range(1, 6)])
    q11 = np.where(growth + rng.normal(0, 0.18, n) > 0.58, "Q11_O3", "Q11_O2")
    q11[rng.random(n) < 0.048] = "Q11_O1"
    q12 = _ordinal_choice(rng, 0.75 * horizon + 0.25 * (1 - liquidity), [f"Q12_O{i}" for i in range(1, 5)])

    # Supplemental status flags are sparse and partly correlated with age/liquidity.
    elderly = q0 == "Q0_O8"
    flags_frame = pd.DataFrame(
        {
            "protected_disability": rng.random(n) < 0.006,
            "elderly_vulnerable": elderly & (rng.random(n) < 0.92),
            "age_85_plus": elderly & (rng.random(n) < 0.28),
            "guardianship_or_assistance": rng.random(n) < 0.0015,
            "liquidity_within_3_months": (liquidity > 0.93) & (rng.random(n) < 0.55),
            "expenses_at_or_above_income": (risk_capacity < 0.10) & (rng.random(n) < 0.25),
            "no_short_term_emergency_funds": (risk_capacity < 0.08) & (rng.random(n) < 0.22),
            "professional_investor": (knowledge > 0.88) & (risk_capacity > 0.80),
        }
    )

    rows: list[dict[str, Any]] = []
    for idx in range(n):
        responses: dict[str, Any] = {
            "Q0": q0[idx],
            "Q1": q1[idx],
            "Q2": q2[idx],
            "Q3": q3[idx],
            "Q4": q4[idx],
            "Q5": q5[idx],
            "Q6": q6[idx],
            "Q7": q7[idx],
            "Q8": q8[idx],
            "Q9": q9[idx],
            "Q10": q10[idx],
            "Q11": q11[idx],
            "Q12": q12[idx],
        }
        flags = {column: bool(flags_frame.iloc[idx][column]) for column in flags_frame.columns}
        result = engine.evaluate(responses, flags=flags)
        score = result.question_scores
        rows.append(
            {
                "candidate_id": idx,
                **{key: value if key != "Q9" else "|".join(value) for key, value in responses.items()},
                **{f"flag_{key}": value for key, value in flags.items()},
                "raw_score": result.raw_score,
                "initial_piw": result.initial_piw,
                "final_piw": result.final_piw,
                "triggered_rule_ids": "|".join(item.rule_id for item in result.triggered_rules),
                "triggered_rule_count": len(result.triggered_rules),
                "profile_growth_score": (score["Q5"] + score["Q6"] + score["Q11"]) / 36.0,
                "profile_knowledge_score": (score["Q7"] + score["Q8"] + score["Q9"]) / 36.0,
                "profile_loss_tolerance": score["Q10"] / 12.0,
                "profile_horizon_score": score["Q12"] / 12.0,
                "profile_capacity_score": score["Q2"] / 12.0,
                "latent_risk_capacity": risk_capacity[idx],
                "latent_growth_preference": growth[idx],
                "latent_income_preference": income_pref[idx],
                "latent_liquidity_preference": liquidity[idx],
                "latent_knowledge": knowledge[idx],
            }
        )
    return pd.DataFrame(rows)


def _poststratified_sample(
    rng: np.random.Generator,
    candidates: pd.DataFrame,
    n: int,
    target: dict[int, float],
) -> pd.DataFrame:
    raw = {level: n * float(share) for level, share in target.items()}
    counts = {level: int(np.floor(value)) for level, value in raw.items()}
    remainder = n - sum(counts.values())
    order = sorted(target, key=lambda level: raw[level] - counts[level], reverse=True)
    for level in order[:remainder]:
        counts[level] += 1

    sampled: list[pd.DataFrame] = []
    for level in sorted(counts):
        pool = candidates[candidates["final_piw"] == int(level)]
        if len(pool) < counts[level]:
            raise RuntimeError(
                f"Insufficient candidates for final PIW {level}: need {counts[level]}, have {len(pool)}"
            )
        sampled.append(pool.sample(counts[level], replace=False, random_state=int(rng.integers(0, 2**31 - 1))))
    result = pd.concat(sampled, ignore_index=True)
    result = result.sample(frac=1.0, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)
    result.insert(0, "client_id", [f"C{i:06d}" for i in range(1, len(result) + 1)])
    return result


def _build_products(per_risk_level: int) -> pd.DataFrame:
    categories = ["capital_preservation", "income", "balanced", "growth"]
    rows: list[dict[str, Any]] = []
    for risk in range(1, 7):
        for j in range(per_risk_level):
            category = categories[j % len(categories)]
            rows.append(
                {
                    "product_id": f"P{risk}{j+1}",
                    "product_risk": risk,
                    "product_category": category,
                    "growth_orientation": {"capital_preservation": 0.05, "income": 0.25, "balanced": 0.55, "growth": 0.90}[category],
                    "income_orientation": {"capital_preservation": 0.55, "income": 0.95, "balanced": 0.55, "growth": 0.15}[category],
                    "liquidity_score": float(np.clip(1.05 - 0.11 * risk - 0.08 * j, 0.10, 1.0)),
                    "complexity_score": float(np.clip(0.08 + 0.14 * risk + 0.08 * j, 0.0, 1.0)),
                }
            )
    return pd.DataFrame(rows)


def _profile_gap(clients: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    # PIW-conditional ranks create a genuine within-PIW preference signal. This avoids
    # mistaking the aggregate PIW score itself for the residual mechanism.
    appetite = (
        0.34 * clients["profile_growth_score"].to_numpy()
        + 0.26 * clients["profile_loss_tolerance"].to_numpy()
        + 0.22 * clients["profile_horizon_score"].to_numpy()
        + 0.18 * clients["profile_knowledge_score"].to_numpy()
    )
    percentile = np.empty(len(clients), dtype=float)
    levels = clients["final_piw"].to_numpy()
    for level in range(1, 7):
        idx = np.where(levels == level)[0]
        percentile[idx] = pd.Series(appetite[idx]).rank(method="average", pct=True).to_numpy()
    latent_gap = 2.35 * (1.0 - percentile) + rng.normal(0, 0.16, len(clients))
    max_gap = levels - 1
    return np.minimum(np.maximum(np.rint(latent_gap), 0), max_gap).astype(int)


def _permute_within_piw(
    clients: pd.DataFrame,
    values: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    result = np.empty_like(values)
    levels = clients["final_piw"].to_numpy()
    for level in range(1, 7):
        idx = np.where(levels == level)[0]
        result[idx] = rng.permutation(values[idx])
    return result


def _select_category(
    products_at_risk: pd.DataFrame,
    scenario: str,
    client: pd.Series,
    campaign_category: str,
    rng: np.random.Generator,
) -> pd.Series:
    if scenario == "S1":
        utility = (
            -2.3 * np.abs(products_at_risk["growth_orientation"].to_numpy() - client["latent_growth_preference"])
            -1.4 * np.abs(products_at_risk["income_orientation"].to_numpy() - client["latent_income_preference"])
            -0.8 * np.abs(products_at_risk["liquidity_score"].to_numpy() - (1.0 - client["latent_liquidity_preference"]))
            + rng.gumbel(0, 0.22, len(products_at_risk))
        )
    elif scenario == "S2":
        utility = (
            2.8 * (products_at_risk["product_category"].to_numpy() == campaign_category).astype(float)
            + rng.gumbel(0, 0.22, len(products_at_risk))
        )
    else:
        utility = rng.gumbel(0, 0.70, len(products_at_risk))
    return products_at_risk.iloc[int(np.argmax(utility))]


def _generate_scenario_rows(
    scenario: str,
    clients: pd.DataFrame,
    products: pd.DataFrame,
    profile_gap: np.ndarray,
    independent_gap: np.ndarray,
    exposure_gap: np.ndarray,
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if scenario == "S1":
        target_gap = profile_gap
        gap_driver = "profile"
        category_driver = "profile"
    elif scenario == "S2":
        target_gap = exposure_gap
        gap_driver = "exposure"
        category_driver = "campaign"
    elif scenario == "S0":
        target_gap = independent_gap
        gap_driver = "piw_plus_noise"
        category_driver = "noise"
    else:
        raise ValueError(f"Unsupported tranche-1 scenario: {scenario}")

    categories = products["product_category"].unique().tolist()
    analysis_rows: list[dict[str, Any]] = []
    truth_rows: list[dict[str, Any]] = []

    for i, client in clients.iterrows():
        final_piw = int(client["final_piw"])
        target_risk = max(1, final_piw - int(target_gap[i]))
        campaign_category = str(rng.choice(categories))

        eligible = products[products["product_risk"] <= final_piw]
        if scenario == "S2":
            # The broad eligible shelf remains visible, while a recorded featured-risk
            # band and campaign category drive the actual choice. Decoy products prevent
            # simple offered-maximum leakage.
            keep = rng.random(len(eligible)) < 0.70
            exposed = eligible.loc[keep]
            target_products = eligible[eligible["product_risk"] == target_risk]
            exposed = pd.concat([exposed, target_products]).drop_duplicates("product_id")
            measured_featured_risk = int(np.clip(
                target_risk + (rng.choice([-1, 0, 1], p=[0.08, 0.84, 0.08])),
                1,
                final_piw,
            ))
        else:
            # A fully observed eligible shelf makes process summaries functions of PIW,
            # so they cannot manufacture a residual mechanism.
            exposed = eligible.copy()
            measured_featured_risk = int(rng.integers(1, final_piw + 1))

        products_at_target = exposed[exposed["product_risk"] == target_risk]
        if products_at_target.empty:
            products_at_target = eligible[eligible["product_risk"] == target_risk]
        selected = _select_category(products_at_target, scenario, client, campaign_category, rng)

        offered_risks = exposed["product_risk"].to_numpy()
        analysis_rows.append(
            {
                "client_id": client["client_id"],
                "scenario": scenario,
                "raw_score": client["raw_score"],
                "initial_piw": client["initial_piw"],
                "final_piw": final_piw,
                "triggered_rule_count": client["triggered_rule_count"],
                "profile_growth_score": client["profile_growth_score"],
                "profile_knowledge_score": client["profile_knowledge_score"],
                "profile_loss_tolerance": client["profile_loss_tolerance"],
                "profile_horizon_score": client["profile_horizon_score"],
                "profile_capacity_score": client["profile_capacity_score"],
                "offered_count": int(len(exposed)),
                "offered_min_risk": int(offered_risks.min()),
                "offered_max_risk": int(offered_risks.max()),
                "offered_mean_risk": float(offered_risks.mean()),
                "high_risk_available": int((offered_risks >= max(1, final_piw - 1)).any()),
                "featured_risk": measured_featured_risk,
                "campaign_category_code": int(categories.index(campaign_category)),
                "selected_product_id": selected["product_id"],
                "purchased_risk": int(selected["product_risk"]),
                "product_category": selected["product_category"],
                "piw_utilisation_gap": final_piw - int(selected["product_risk"]),
                "compliance": int(selected["product_risk"] <= final_piw),
            }
        )
        truth_rows.append(
            {
                "client_id": client["client_id"],
                "scenario": scenario,
                "latent_risk_capacity": client["latent_risk_capacity"],
                "latent_growth_preference": client["latent_growth_preference"],
                "latent_income_preference": client["latent_income_preference"],
                "latent_liquidity_preference": client["latent_liquidity_preference"],
                "latent_knowledge": client["latent_knowledge"],
                "truth_gap_driver": gap_driver,
                "truth_category_driver": category_driver,
                "truth_target_gap": int(target_gap[i]),
                "truth_target_risk": target_risk,
            }
        )
    return pd.DataFrame(analysis_rows), pd.DataFrame(truth_rows)


def generate_tranche(config_path: str | Path) -> GeneratedTranche:
    config_path = Path(config_path)
    config = _load_yaml(config_path)
    seed = int(config["seed"])
    rng = np.random.default_rng(seed)

    engine = PIWEngine(
        PROJECT_ROOT / "config" / "questionnaire.yaml",
        PROJECT_ROOT / "config" / "piw_rules.yaml",
    )
    n_clients = int(config["population"]["n_clients"])
    candidate_n = n_clients * int(config["population"]["candidate_multiplier"])
    candidates = _build_candidate_profiles(rng, candidate_n, engine)
    target = {int(key): float(value) for key, value in config["population"]["synthetic_design_distribution"].items()}
    clients = _poststratified_sample(rng, candidates, n_clients, target)
    products = _build_products(int(config["products"]["per_risk_level"]))

    profile_gap = _profile_gap(clients, rng)
    independent_gap = _permute_within_piw(clients, profile_gap, rng)
    exposure_gap = _permute_within_piw(clients, profile_gap, rng)

    analysis_frames: list[pd.DataFrame] = []
    truth_frames: list[pd.DataFrame] = []
    for scenario in ["S0", "S1", "S2"]:
        analysis, truth = _generate_scenario_rows(
            scenario,
            clients,
            products,
            profile_gap,
            independent_gap,
            exposure_gap,
            rng,
        )
        analysis_frames.append(analysis)
        truth_frames.append(truth)

    analysis = pd.concat(analysis_frames, ignore_index=True)
    truth = pd.concat(truth_frames, ignore_index=True)

    target_series = pd.Series(target, name="design_share")
    actual = clients["final_piw"].value_counts(normalize=True).sort_index().rename("actual_share")
    calibration = pd.concat([target_series, actual], axis=1).fillna(0).reset_index(names="final_piw")
    calibration["difference_pp"] = 100 * (calibration["actual_share"] - calibration["design_share"])

    exploded = clients.assign(
        triggered_rule_ids=clients["triggered_rule_ids"].replace("", np.nan)
    ).dropna(subset=["triggered_rule_ids"])
    if exploded.empty:
        rule_triggers = pd.DataFrame(columns=["rule_id", "count", "share"])
    else:
        rule_triggers = (
            exploded.assign(rule_id=exploded["triggered_rule_ids"].str.split("|"))
            .explode("rule_id")["rule_id"]
            .value_counts()
            .rename_axis("rule_id")
            .reset_index(name="count")
        )
        rule_triggers["share"] = rule_triggers["count"] / len(clients)

    return GeneratedTranche(
        analysis=analysis,
        truth=truth,
        products=products,
        calibration=calibration,
        rule_triggers=rule_triggers,
    )
