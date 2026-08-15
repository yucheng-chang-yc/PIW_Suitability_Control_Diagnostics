from __future__ import annotations

from pathlib import Path
import pandas as pd

from .visual_system import (
    render_control_map,
    render_decision_map,
    render_decision_trace,
    render_distribution,
    render_measurement,
    render_s012,
    render_s4,
    render_same_piw,
)


def same_piw_different_choices(data: pd.DataFrame, output: Path) -> None:
    render_same_piw(
        data,
        output,
        {
            "title": "Same PIW 4. Same R4 ceiling. Different choice.",
            "subtitle": "Two actual records from the generated S1 dataset",
            "ceiling": "Shared PIW / offer ceiling · R4",
            "profile": "Growth {growth:.2f}  ·  Loss tolerance {loss:.2f}  ·  Horizon {horizon:.2f}",
            "axis": "Purchased product-risk level (ordinal R1–R6)",
            "category_growth": "growth",
            "category_income": "income",
            "category_balanced": "balanced",
            "category_capital_preservation": "capital preservation",
        },
        language="en",
    )


def control_system_map(output: Path) -> None:
    render_control_map(
        output,
        {
            "title": "PIW establishes a traceable risk-control boundary",
            "subtitle": "The control sequence determines an eligible ceiling; it does not predict a specific product choice.",
            "steps": [
                "Answer\nquestionnaire",
                "Map score to\ninitial PIW",
                "Apply protective\nrules",
                "Resolve the\nfinal PIW",
                "Set the eligible\nrisk ceiling",
            ],
            "footer": "Traceable control boundary  ≠  product-choice prediction",
        },
        language="en",
    )


def decision_trace(trace_path: Path, output: Path) -> None:
    render_decision_trace(
        trace_path,
        output,
        {
            "title": "A decision trace shows exactly why the final PIW changed",
            "subtitle": "The strictest valid protective outcome determines the final risk boundary.",
            "raw": "Raw score\n{value:.1f}",
            "initial": "Initial PIW\n{value}",
            "rules_title": "Triggered protective rules",
            "rule_names": {
                "education_junior_high_or_below": "Education condition",
                "guardianship_or_assistance": "Guardianship / assistance status",
                "risk_weighted_above_return": "Risk-return response inconsistency",
            },
            "cap": "cap {value}",
            "strictest": "STRICTEST",
            "final": "Final PIW\n{value}",
            "footer": "Readers can identify the rule that changed the result and audit the resulting boundary.",
        },
        language="en",
    )


def s0_s1_s2_evidence(raw: pd.DataFrame, output: Path) -> None:
    render_s012(
        raw,
        output,
        {
            "title": "Which information layer adds stable diagnostic value?",
            "subtitle": "Mean incremental held-out R² across five repeated splits; error bars show split-to-split variation.",
            "layer_questionnaire": "Questionnaire detail",
            "layer_offer": "Offer / exposure",
            "threshold_s0": "both ≤ 0.03",
            "threshold_s1": "questionnaire ≥ 0.15",
            "threshold_s2": "offer / exposure ≥ 0.20",
            "scenario_S0": "S0\nPreserve PIW",
            "scenario_S1": "S1\nAdd signal layer",
            "scenario_S2": "S2\nChange process",
            "ylabel": "Incremental held-out R² over PIW-only",
        },
        language="en",
    )


def s4_random_vs_forward(seed_metrics: pd.DataFrame, output: Path) -> None:
    render_s4(
        seed_metrics,
        output,
        {
            "title": "The later period is learnable; direct early-to-later transfer fails",
            "subtitle": "Ten deterministic generation seeds separate within-period learnability from temporal transfer.",
            "within_early": "Within\nearly",
            "within_later": "Within\nlater",
            "random": "Random\nmixed",
            "forward": "Early → later\nforward",
            "period": "Period-\naware",
            "ylabel": "Held-out R² across generation seeds",
            "region_within": "WITHIN-PERIOD",
            "region_transfer": "TRANSFER TEST",
            "region_regime": "REGIME-AWARE",
        },
        language="en",
    )


def measurement_error_stress(stress: pd.DataFrame, output: Path) -> None:
    render_measurement(
        stress,
        output,
        {
            "title": "Diagnostic signals weaken under noise but remain positive",
            "subtitle": "Supporting robustness evidence for questionnaire and offer/exposure measurements.",
            "s1": "S1 questionnaire signal",
            "s2": "S2 offer / exposure signal",
            "xlabel": "Declared measurement noise",
            "ylabel": "Incremental held-out R² over PIW-only",
            "footnote": "Single deterministic held-out split; the main S0/S1/S2 figure reports five-split means.",
        },
        language="en",
    )


def decision_map(output: Path) -> None:
    render_decision_map(
        output,
        {
            "prompt": "Same PIW, different client choice",
            "control": "Is the PIW control layer itself trustworthy?",
            "failure": "Invalid rule semantics or references\n→ REPAIR THE CONTROL",
            "invalid": "INVALID",
            "valid": "VALID",
            "diagnosis": "If the control is valid,\nwhich information changes the diagnosis?",
            "s0": "No stable improvement\n→ PRESERVE PIW",
            "s1": "Orientation signal remains\n→ USE WITHIN ELIGIBLE SET",
            "s2": "Product exposure dominates\n→ CHANGE PRODUCT PRESENTATION",
            "all_branches": "APPLIES TO EVERY DIAGNOSTIC BRANCH",
            "monitor": "Does the relationship transfer forward?  →  MONITOR",
            "takeaway": "Find the cause first, then change the correct system layer.",
        },
        language="en",
    )


def synthetic_distribution(design: pd.DataFrame, output: Path) -> None:
    render_distribution(
        design,
        output,
        {
            "title": "Independent synthetic PIW distribution",
            "subtitle": "A declared portfolio design input—not a reconstruction of an institution's client mix.",
            "xlabel": "Final PIW",
            "ylabel": "Synthetic population share",
            "focus": "CASE FOCUS",
        },
        language="en",
    )
