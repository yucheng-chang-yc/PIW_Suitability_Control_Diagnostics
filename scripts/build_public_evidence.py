from __future__ import annotations

from pathlib import Path
import csv
import hashlib
import json
import shutil
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from piw_control.engine import PIWEngine, PIWEngineError
from piw_diagnostics.synthetic_population import generate_tranche
from piw_diagnostics.diagnostics import run_public_diagnostics
from piw_diagnostics.monitoring import run_stage as run_monitoring_stage
from piw_diagnostics.figures import (
    same_piw_different_choices,
    control_system_map,
    decision_trace,
    s0_s1_s2_evidence,
    s4_random_vs_forward,
    measurement_error_stress,
    decision_map,
    synthetic_distribution,
)
from piw_diagnostics.figures_zh import (
    same_piw_different_choices as same_piw_different_choices_zh,
    control_system_map as control_system_map_zh,
    decision_trace as decision_trace_zh,
    s0_s1_s2_evidence as s0_s1_s2_evidence_zh,
    s4_random_vs_forward as s4_random_vs_forward_zh,
    measurement_error_stress as measurement_error_stress_zh,
    decision_map as decision_map_zh,
    synthetic_distribution as synthetic_distribution_zh,
)

CONFIG = ROOT / "config"
DATA = ROOT / "data" / "synthetic"
TABLES = ROOT / "outputs" / "tables"
FIGURES = ROOT / "outputs" / "figures"
FIGURES_ZH = FIGURES / "zh-TW"
for directory in [DATA, TABLES, FIGURES, FIGURES_ZH]:
    directory.mkdir(parents=True, exist_ok=True)

# Remove superseded outputs so repeated builds cannot preserve stale evidence.
deprecated_distance = TABLES / "conditional_distance.csv"
if deprecated_distance.exists():
    deprecated_distance.unlink()
for deprecated_figure in [
    FIGURES / 'integrity_checks.png',
    FIGURES_ZH / 'integrity_checks.png',
]:
    if deprecated_figure.exists():
        deprecated_figure.unlink()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_trace() -> Path:
    engine = PIWEngine(CONFIG / "questionnaire.yaml", CONFIG / "piw_rules.yaml")
    responses = {
        "Q0": "Q0_O4", "Q1": "Q1_O1", "Q2": "Q2_O5", "Q3": "Q3_O1",
        "Q4": "Q4_O5", "Q5": "Q5_O5", "Q6": "Q6_O5", "Q7": "Q7_O4",
        "Q8": "Q8_O5", "Q9": ["Q9_O7"], "Q10": "Q10_O5",
        "Q11": "Q11_O1", "Q12": "Q12_O4",
    }
    result = engine.evaluate(
        responses,
        flags={"guardianship_or_assistance": True, "professional_investor": True},
    )
    path = TABLES / "sample_decision_trace.json"
    path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    bad_rules = json.loads(json.dumps(engine.rules))
    bad_rules["rules"][3]["condition"]["flag"] = "elderly_vunerable"
    try:
        PIWEngine(CONFIG / "questionnaire.yaml", bad_rules)
    except PIWEngineError as exc:
        (TABLES / "integrity_negative_test.txt").write_text(str(exc) + "\n", encoding="utf-8")
    else:
        raise RuntimeError("Undeclared-flag negative test did not fail")
    return path


def build() -> None:
    tranche = generate_tranche(CONFIG / "scenarios.yaml")
    tranche.analysis.to_csv(DATA / "s0_s1_s2.csv", index=False)
    tranche.calibration.to_csv(TABLES / "synthetic_population_design_check.csv", index=False)
    tranche.products.to_csv(TABLES / "product_universe.csv", index=False)
    tranche.rule_triggers.to_csv(TABLES / "synthetic_rule_trigger_summary.csv", index=False)

    diagnostics = run_public_diagnostics(tranche.analysis)
    diagnostics.repeated_raw.to_csv(TABLES / "repeated_split_stability_raw.csv", index=False)
    diagnostics.repeated_summary.to_csv(TABLES / "repeated_split_stability_summary.csv", index=False)
    diagnostics.decision_cards.to_csv(TABLES / "decision_cards.csv", index=False)
    diagnostics.surface_summary.to_csv(TABLES / "surface_summary.csv", index=False)
    diagnostics.conditional_distance_realised.to_csv(
        TABLES / "conditional_distance_realised.csv", index=False
    )
    diagnostics.conditional_distance_expected_raw.to_csv(
        TABLES / "conditional_distance_expected_multi_seed.csv", index=False
    )
    diagnostics.conditional_distance_expected_summary.to_csv(
        TABLES / "conditional_distance_expected_summary.csv", index=False
    )
    diagnostics.stress_results.to_csv(TABLES / "measurement_error_stress.csv", index=False)

    s4_dir = ROOT / ".build_s4"
    if s4_dir.exists():
        shutil.rmtree(s4_dir)
    s4 = run_monitoring_stage(DATA / "s0_s1_s2.csv", s4_dir)
    s4.panel.to_csv(DATA / "s4.csv", index=False)
    for source in s4_dir.glob("*.csv"):
        shutil.move(str(source), TABLES / source.name)
    shutil.rmtree(s4_dir)

    trace_path = write_trace()
    same_piw_different_choices(tranche.analysis, FIGURES / "same_piw_different_choices.png")
    control_system_map(FIGURES / "control_system_map.png")
    decision_trace(trace_path, FIGURES / "decision_trace.png")
    s0_s1_s2_evidence(diagnostics.repeated_raw, FIGURES / "s0_s1_s2_evidence.png")
    s4_random_vs_forward(s4.multi_seed_metrics, FIGURES / "s4_random_vs_forward.png")
    measurement_error_stress(
        diagnostics.stress_results,
        FIGURES / "measurement_error_stress.png",
    )
    decision_map(FIGURES / "decision_map.png")
    synthetic_distribution(tranche.calibration, FIGURES / "synthetic_distribution.png")

    same_piw_different_choices_zh(tranche.analysis, FIGURES_ZH / "same_piw_different_choices.png")
    control_system_map_zh(FIGURES_ZH / "control_system_map.png")
    decision_trace_zh(trace_path, FIGURES_ZH / "decision_trace.png")
    s0_s1_s2_evidence_zh(diagnostics.repeated_raw, FIGURES_ZH / "s0_s1_s2_evidence.png")
    s4_random_vs_forward_zh(s4.multi_seed_metrics, FIGURES_ZH / "s4_random_vs_forward.png")
    measurement_error_stress_zh(
        diagnostics.stress_results,
        FIGURES_ZH / "measurement_error_stress.png",
    )
    decision_map_zh(FIGURES_ZH / "decision_map.png")
    synthetic_distribution_zh(tranche.calibration, FIGURES_ZH / "synthetic_distribution.png")

    gap = diagnostics.repeated_summary[
        diagnostics.repeated_summary["outcome"] == "PIW utilisation gap"
    ]
    pivot = gap.pivot(index="feature_set", columns="scenario", values="r2_mean")
    rows = [
        ["Control", "Invalid semantics or references", "Configuration validation", "Repair the control layer"],
        ["S0", "No stable residual signal", f"Max increment {max(float(pivot.loc['PIW + questionnaire detail','S0']-pivot.loc['PIW only','S0']), float(pivot.loc['PIW + product offer/exposure','S0']-pivot.loc['PIW only','S0'])):.3f}", "Preserve PIW"],
        ["S1", "Questionnaire investment-orientation signal", f"Increment {float(pivot.loc['PIW + questionnaire detail','S1']-pivot.loc['PIW only','S1']):.3f}", "Use preference within the PIW-eligible product set"],
        ["S2", "Offer/exposure signal", f"Increment {float(pivot.loc['PIW + product offer/exposure','S2']-pivot.loc['PIW only','S2']):.3f}", "Capture exposure and change product presentation"],
        ["S4", "Forward transfer failure", f"Random {float(s4.temporal_metrics.set_index('evaluation').loc['Random grouped holdout','r2']):.3f}; forward {float(s4.temporal_metrics.set_index('evaluation').loc['Forward temporal holdout','r2']):.3f}", "Add forward validation"],
    ]
    with (TABLES / "integrated_decision_map.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["branch", "diagnosis", "evidence", "decision"])
        writer.writerows(rows)

    cards = diagnostics.decision_cards.set_index("scenario")
    s0_observed = max(
        float(cards.loc["S0", "questionnaire_increment"]),
        float(cards.loc["S0", "offer_exposure_increment"]),
    )
    s1_observed = float(cards.loc["S1", "questionnaire_increment"])
    s2_observed = float(cards.loc["S2", "offer_exposure_increment"])
    s4_forward = float(
        s4.temporal_metrics.set_index("evaluation").loc["Forward temporal holdout", "r2"]
    )
    s4_passed = int(s4.acceptance_report["status"].eq("PASS").sum())
    s4_total = int(len(s4.acceptance_report))

    expected = diagnostics.conditional_distance_expected_summary
    max_expected_tv = float(expected["max_population_weighted_tv"].max())
    strength_order = ["weak", "moderate", "strong"]
    monotonic_pairs = 0
    for _, pair in expected.groupby(["left", "right"]):
        values = (
            pair.set_index("mechanism_strength")
            .loc[strength_order, "mean_population_weighted_tv"]
            .to_numpy(dtype=float)
        )
        monotonic_pairs += int(values[0] < values[1] < values[2])
    total_pairs = int(expected[["left", "right"]].drop_duplicates().shape[0])

    acceptance_rows = [
        {"check": "S0 bounded", "observed_value": s0_observed, "operator": "<=", "threshold": 0.03, "unit": "held_out_r2_increment", "status": "PASS" if s0_observed <= 0.03 else "FAIL"},
        {"check": "S1 questionnaire material", "observed_value": s1_observed, "operator": ">=", "threshold": 0.15, "unit": "held_out_r2_increment", "status": "PASS" if s1_observed >= 0.15 else "FAIL"},
        {"check": "S2 exposure material", "observed_value": s2_observed, "operator": ">=", "threshold": 0.20, "unit": "held_out_r2_increment", "status": "PASS" if s2_observed >= 0.20 else "FAIL"},
        {"check": "Expected surface similarity bounded", "observed_value": max_expected_tv, "operator": "<=", "threshold": 0.02, "unit": "population_weighted_total_variation", "status": "PASS" if max_expected_tv <= 0.02 else "FAIL"},
        {"check": "Expected surface distance monotonic", "observed_value": monotonic_pairs, "operator": "==", "threshold": total_pairs, "unit": "scenario_pairs", "status": "PASS" if monotonic_pairs == total_pairs else "FAIL"},
        {"check": "S4 forward weak", "observed_value": s4_forward, "operator": "<=", "threshold": 0.05, "unit": "held_out_r2", "status": "PASS" if s4_forward <= 0.05 else "FAIL"},
        {"check": "S4 acceptance", "observed_value": s4_passed, "operator": "==", "threshold": s4_total, "unit": "checks_passed", "status": "PASS" if s4_passed == s4_total else "FAIL"},
    ]
    report = pd.DataFrame(acceptance_rows)
    report.to_csv(TABLES / "public_build_acceptance.csv", index=False)
    if not report["status"].eq("PASS").all():
        raise RuntimeError(
            "Public evidence acceptance failed: "
            + str(report.to_dict(orient="records"))
        )

    manifest_rows = []
    for folder in [CONFIG, DATA, FIGURES, TABLES]:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.name != "evidence_manifest.csv":
                manifest_rows.append([
                    path.relative_to(ROOT).as_posix(), path.stat().st_size, sha256(path)
                ])
    with (TABLES / "evidence_manifest.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["path", "size_bytes", "sha256"])
        writer.writerows(manifest_rows)


if __name__ == "__main__":
    build()
