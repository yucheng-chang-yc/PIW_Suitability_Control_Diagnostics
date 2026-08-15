from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import json
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import matplotlib.patheffects as pe

# Public visual system. All figures are generated from repository code.
COLORS = {
    "canvas": "#F6F5F1",
    "paper": "#FFFFFF",
    "ink": "#25313B",
    "muted": "#66737D",
    "grid": "#D8DEE2",
    "navy": "#294A61",
    "navy_soft": "#E7EEF2",
    "navy_mid": "#6D899A",
    "slate": "#738490",
    "slate_soft": "#EDF1F3",
    "teal": "#4E807A",
    "teal_soft": "#E7F0EE",
    "amber": "#A47A43",
    "amber_soft": "#F3EDE3",
    "red": "#A95F57",
    "red_soft": "#F4E9E7",
    "shadow": "#CFCBC4",
}

SCENARIO_COLORS = {"S0": COLORS["slate"], "S1": COLORS["teal"], "S2": COLORS["amber"]}
SCENARIO_FILLS = {"S0": COLORS["slate_soft"], "S1": COLORS["teal_soft"], "S2": COLORS["amber_soft"]}


DECISION_MAP_LAYOUT = {
    "branch_centers": (2.30, 7.00, 11.70),
    "branch_width": 3.55,
    "branch_top": 3.88,
    "branch_bottom": 2.78,
    "split_bus_y": 4.24,
    "merge_bus_y": 2.26,
    "monitor_top": 1.74,
}


@contextmanager
def visual_context(language: str = "en"):
    family = ["Noto Sans CJK JP", "Noto Sans", "DejaVu Sans"] if language == "zh" else ["Noto Sans", "DejaVu Sans"]
    params = {
        "font.family": family,
        "font.size": 10.5,
        "axes.facecolor": COLORS["canvas"],
        "figure.facecolor": COLORS["canvas"],
        "savefig.facecolor": COLORS["canvas"],
        "axes.edgecolor": COLORS["grid"],
        "axes.labelcolor": COLORS["muted"],
        "axes.titlecolor": COLORS["ink"],
        "xtick.color": COLORS["muted"],
        "ytick.color": COLORS["muted"],
        "text.color": COLORS["ink"],
        "axes.prop_cycle": mpl.cycler(color=[COLORS["navy"], COLORS["teal"], COLORS["amber"], COLORS["red"], COLORS["slate"]]),
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.titlesize": 15,
        "axes.labelsize": 10,
        "legend.frameon": False,
        "legend.fontsize": 9,
    }
    with mpl.rc_context(params):
        yield


def new_canvas(figsize: tuple[float, float], language: str = "en"):
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_facecolor(COLORS["canvas"])
    ax.set_facecolor(COLORS["canvas"])
    return fig, ax


def save_figure(fig, output: Path, *, pad: float = 0.45) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    # Fixed canvas dimensions keep English and Traditional Chinese outputs geometrically aligned.
    fig.tight_layout(pad=max(0.8, pad * 2.0))
    fig.savefig(output, dpi=180, bbox_inches=None, pad_inches=0, facecolor=COLORS["canvas"])
    plt.close(fig)


def style_data_axes(ax, *, y_grid: bool = True) -> None:
    ax.spines["left"].set_color(COLORS["grid"])
    ax.spines["bottom"].set_color(COLORS["grid"])
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(length=0, pad=6)
    if y_grid:
        ax.grid(axis="y", color=COLORS["grid"], linewidth=0.7, alpha=0.72)
        ax.set_axisbelow(True)


def add_title(ax, title: str, subtitle: str | None = None) -> None:
    ax.set_title(title, loc="left", pad=20, fontweight="bold", color=COLORS["ink"])
    if subtitle:
        ax.text(0.0, 1.015, subtitle, transform=ax.transAxes, ha="left", va="bottom", color=COLORS["muted"], fontsize=9.2)


def draw_card(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    face: str = COLORS["paper"],
    edge: str = COLORS["navy"],
    accent: str | None = None,
    fontsize: float = 10.5,
    weight: str = "normal",
    align: str = "center",
    shadow: bool = True,
    zorder: int = 3,
    rounding: float = 0.10,
):
    if shadow:
        ax.add_patch(
            FancyBboxPatch(
                (x + 0.055, y - 0.055),
                w,
                h,
                boxstyle=f"round,pad=0.025,rounding_size={rounding}",
                linewidth=0,
                facecolor=COLORS["shadow"],
                alpha=0.35,
                zorder=zorder - 2,
            )
        )
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.025,rounding_size={rounding}",
        linewidth=1.25,
        edgecolor=edge,
        facecolor=face,
        zorder=zorder,
    )
    patch.set_path_effects([pe.withStroke(linewidth=0.3, foreground=edge, alpha=0.12)])
    ax.add_patch(patch)
    if accent:
        ax.plot(
            [x + 0.08, x + 0.08],
            [y + 0.14, y + h - 0.14],
            color=accent,
            linewidth=4.2,
            solid_capstyle="round",
            zorder=zorder + 1,
        )
    if align == "left":
        tx, ha = x + 0.24, "left"
    else:
        tx, ha = x + w / 2, "center"
    ax.text(
        tx,
        y + h / 2,
        text,
        ha=ha,
        va="center",
        fontsize=fontsize,
        fontweight=weight,
        linespacing=1.24,
        color=COLORS["ink"],
        zorder=zorder + 2,
    )
    return patch


def draw_badge(ax, x: float, y: float, text: str, *, face: str, radius: float = 0.16, fontsize: float = 9.0):
    ax.add_patch(Circle((x, y), radius, facecolor=face, edgecolor="none", zorder=6))
    ax.text(x, y, text, ha="center", va="center", color=COLORS["paper"], fontsize=fontsize, fontweight="bold", zorder=7)


def draw_path(ax, points: Sequence[tuple[float, float]], *, color: str, width: float = 1.25, dashed: bool = False, zorder: int = 1):
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(points) - 1)
    patch = PathPatch(
        MplPath(points, codes),
        fill=False,
        edgecolor=color,
        linewidth=width,
        linestyle="--" if dashed else "-",
        capstyle="round",
        joinstyle="round",
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def draw_orthogonal_arrow(
    ax,
    points: Sequence[tuple[float, float]],
    *,
    color: str = COLORS["navy"],
    width: float = 1.3,
    dashed: bool = False,
    mutation_scale: float = 11,
    zorder: int = 2,
) -> None:
    if len(points) < 2:
        raise ValueError("An arrow requires at least two points.")
    if len(points) > 2:
        draw_path(ax, points[:-1], color=color, width=width, dashed=dashed, zorder=zorder)
    start = points[-2]
    end = points[-1]
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=mutation_scale,
            linewidth=width,
            color=color,
            linestyle="--" if dashed else "-",
            shrinkA=0,
            shrinkB=0,
            zorder=zorder + 0.2,
        )
    )


def _risk_records(data: pd.DataFrame) -> pd.DataFrame:
    ids = ["C000021", "C000006"]
    records = (
        data[(data["scenario"] == "S1") & data["client_id"].isin(ids)]
        .set_index("client_id")
        .loc[ids]
    )
    if len(records) != 2:
        raise ValueError("Expected the two declared S1 records.")
    return records


def render_same_piw(data: pd.DataFrame, output: Path, labels: Mapping[str, str], *, language: str) -> None:
    records = _risk_records(data)
    with visual_context(language):
        fig, ax = new_canvas((11.5, 5.3), language)
        ax.set_xlim(0.25, 6.45)
        ax.set_ylim(0.0, 3.15)
        ax.axis("off")

        ax.text(0.35, 3.00, labels["title"], fontsize=15.5, fontweight="bold", ha="left", va="top")
        ax.text(0.35, 2.73, labels["subtitle"], fontsize=9.3, color=COLORS["muted"], ha="left", va="top")

        ceiling_x = 4.0
        ax.plot([ceiling_x, ceiling_x], [0.43, 2.33], color=COLORS["navy"], linewidth=1.25, linestyle=(0, (4, 3)), zorder=2)
        ax.text(ceiling_x, 2.47, labels["ceiling"], ha="center", va="bottom", fontsize=9.0, color=COLORS["navy"], fontweight="bold")

        y_positions = [1.78, 0.78]
        client_colors = [COLORS["teal"], COLORS["slate"]]
        for y, client_id, color in zip(y_positions, records.index, client_colors):
            row = records.loc[client_id]
            purchased = int(row["purchased_risk"])
            category = labels[f"category_{row['product_category']}"]
            ax.add_patch(FancyBboxPatch((0.35, y - 0.34), 5.75, 0.67, boxstyle="round,pad=0.02,rounding_size=0.09", facecolor=COLORS["paper"], edgecolor=COLORS["grid"], linewidth=0.9, zorder=0))
            ax.text(0.55, y + 0.10, client_id, ha="left", va="center", fontsize=10.3, fontweight="bold", color=COLORS["ink"])
            profile = labels["profile"].format(
                growth=float(row["profile_growth_score"]),
                loss=float(row["profile_loss_tolerance"]),
                horizon=float(row["profile_horizon_score"]),
            )
            ax.text(0.55, y - 0.13, profile, ha="left", va="center", fontsize=8.5, color=COLORS["muted"])
            ax.plot([1.85, 4.0], [y, y], color=COLORS["grid"], linewidth=4.2, solid_capstyle="round", zorder=1)
            ax.scatter([purchased], [y], s=130, color=color, edgecolor=COLORS["paper"], linewidth=1.5, zorder=4)
            ax.text(purchased, y + 0.20, f"R{purchased} · {category}", ha="center", va="bottom", fontsize=9.2, color=color, fontweight="bold")

        for level in range(1, 7):
            ax.text(level, 0.25, f"R{level}", ha="center", va="top", fontsize=9.2, color=COLORS["muted"])
        ax.plot([1, 6], [0.36, 0.36], color=COLORS["grid"], linewidth=0.9)
        ax.text(3.5, 0.02, labels["axis"], ha="center", va="bottom", fontsize=9.0, color=COLORS["muted"])
        save_figure(fig, output, pad=0.30)


def render_control_map(output: Path, labels: Mapping[str, object], *, language: str) -> None:
    with visual_context(language):
        fig, ax = new_canvas((12.0, 5.5), language)
        ax.set_xlim(0, 12)
        ax.set_ylim(0, 5.5)
        ax.axis("off")
        ax.text(0.45, 5.15, labels["title"], fontsize=15.5, fontweight="bold", ha="left", va="top")
        ax.text(0.45, 4.84, labels["subtitle"], fontsize=9.4, color=COLORS["muted"], ha="left", va="top")

        xs = [0.45, 2.80, 5.15, 7.50, 9.85]
        accents = [COLORS["navy"], COLORS["slate"], COLORS["red"], COLORS["teal"], COLORS["navy"]]
        fills = [COLORS["navy_soft"], COLORS["slate_soft"], COLORS["red_soft"], COLORS["teal_soft"], COLORS["navy_soft"]]
        for i, (x, text, accent, fill) in enumerate(zip(xs, labels["steps"], accents, fills), start=1):
            draw_card(ax, x, 2.20, 1.70, 1.18, text, face=fill, edge=accent, accent=accent, fontsize=9.7, weight="semibold")
            draw_badge(ax, x + 0.28, 3.18, str(i), face=accent, radius=0.15, fontsize=8.4)
        for left, right in zip(xs[:-1], xs[1:]):
            draw_orthogonal_arrow(ax, [(left + 1.72, 2.79), (right - 0.04, 2.79)], color=COLORS["navy"], width=1.15)

        ax.add_patch(FancyBboxPatch((1.65, 0.62), 8.70, 0.72, boxstyle="round,pad=0.025,rounding_size=0.10", facecolor=COLORS["paper"], edgecolor=COLORS["grid"], linewidth=0.9))
        ax.text(6.0, 0.98, labels["footer"], ha="center", va="center", fontsize=10.1, color=COLORS["ink"], fontweight="semibold")
        save_figure(fig, output, pad=0.25)


def render_decision_trace(trace_path: Path, output: Path, labels: Mapping[str, object], *, language: str) -> None:
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    rule_names = labels["rule_names"]
    rules = trace["triggered_rules"]
    strictest = min(rule["outcome_piw"] for rule in rules)
    with visual_context(language):
        fig, ax = new_canvas((11.5, 6.4), language)
        ax.set_xlim(0, 11.5)
        ax.set_ylim(0, 6.4)
        ax.axis("off")
        ax.text(0.55, 6.05, labels["title"], fontsize=15.5, fontweight="bold", ha="left", va="top")
        ax.text(0.55, 5.73, labels["subtitle"], fontsize=9.4, color=COLORS["muted"], ha="left", va="top")

        draw_card(ax, 0.65, 4.45, 2.05, 0.88, labels["raw"].format(value=trace["raw_score"]), face=COLORS["slate_soft"], edge=COLORS["slate"], accent=COLORS["slate"], fontsize=10.5, weight="semibold")
        draw_card(ax, 3.25, 4.45, 2.05, 0.88, labels["initial"].format(value=trace["initial_piw"]), face=COLORS["navy_soft"], edge=COLORS["navy"], accent=COLORS["navy"], fontsize=10.5, weight="semibold")
        draw_orthogonal_arrow(ax, [(2.72, 4.89), (3.20, 4.89)], color=COLORS["navy"], width=1.2)

        ax.text(3.25, 3.95, labels["rules_title"], ha="left", va="center", fontsize=9.2, color=COLORS["muted"], fontweight="bold")
        draw_path(ax, [(4.28, 4.45), (4.28, 3.72)], color=COLORS["navy"], width=1.15)

        y = 3.03
        strictest_center_y = None
        for idx, rule in enumerate(rules):
            outcome = int(rule["outcome_piw"])
            selected = outcome == strictest
            edge = COLORS["red"] if selected else COLORS["slate"]
            face = COLORS["red_soft"] if selected else COLORS["paper"]
            draw_card(ax, 2.15, y, 5.10, 0.64, rule_names.get(rule["rule_id"], rule["rule_id"]), face=face, edge=edge, accent=edge if selected else None, fontsize=9.6, weight="semibold" if selected else "normal", align="left", shadow=False)
            ax.add_patch(FancyBboxPatch((6.28, y + 0.12), 0.70, 0.40, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=edge, edgecolor="none", zorder=5))
            ax.text(6.63, y + 0.32, labels["cap"].format(value=outcome), ha="center", va="center", fontsize=8.6, color=COLORS["paper"], fontweight="bold", zorder=6)
            if selected:
                strictest_center_y = y + 0.32
            y -= 0.82

        draw_card(ax, 8.55, 2.40, 2.25, 1.18, labels["final"].format(value=trace["final_piw"]), face=COLORS["teal_soft"], edge=COLORS["teal"], accent=COLORS["teal"], fontsize=12.0, weight="bold")
        if strictest_center_y is None:
            raise ValueError("No strictest rule was identified.")
        draw_orthogonal_arrow(ax, [(7.25, strictest_center_y), (8.05, strictest_center_y), (8.05, 2.99), (8.50, 2.99)], color=COLORS["red"], width=1.25)
        ax.add_patch(FancyBboxPatch((7.42, 3.08), 1.12, 0.32, boxstyle="round,pad=0.015,rounding_size=0.07", facecolor=COLORS["red_soft"], edgecolor=COLORS["red"], linewidth=0.8, zorder=5))
        ax.text(7.98, 3.24, labels["strictest"], ha="center", va="center", fontsize=7.9, color=COLORS["red"], fontweight="bold", zorder=6)

        ax.add_patch(FancyBboxPatch((1.35, 0.42), 8.85, 0.68, boxstyle="round,pad=0.02,rounding_size=0.09", facecolor=COLORS["paper"], edgecolor=COLORS["grid"], linewidth=0.9))
        ax.text(5.78, 0.76, labels["footer"], ha="center", va="center", fontsize=9.7, color=COLORS["muted"])
        save_figure(fig, output, pad=0.25)


def _s012_summary(raw: pd.DataFrame) -> pd.DataFrame:
    gap = raw[raw["outcome"] == "PIW utilisation gap"].copy()
    pivot = gap.pivot_table(index=["scenario", "split_seed"], columns="feature_set", values="r2", aggfunc="first").reset_index()
    pivot["questionnaire"] = pivot["PIW + questionnaire detail"] - pivot["PIW only"]
    pivot["offer"] = pivot["PIW + product offer/exposure"] - pivot["PIW only"]
    return (
        pivot.melt(id_vars=["scenario", "split_seed"], value_vars=["questionnaire", "offer"], var_name="layer", value_name="incremental_r2")
        .groupby(["scenario", "layer"])["incremental_r2"]
        .agg(["mean", "std"])
        .reset_index()
    )


def render_s012(raw: pd.DataFrame, output: Path, labels: Mapping[str, object], *, language: str) -> None:
    summary = _s012_summary(raw)
    scenarios = ["S0", "S1", "S2"]
    with visual_context(language):
        fig, ax = new_canvas((11.5, 6.4), language)
        add_title(ax, labels["title"], labels["subtitle"])
        x = np.arange(3, dtype=float)
        width = 0.29
        for i, scenario in enumerate(scenarios):
            ax.axvspan(i - 0.48, i + 0.48, facecolor=SCENARIO_FILLS[scenario], alpha=0.58, zorder=0)
        colors = {"questionnaire": COLORS["teal"], "offer": COLORS["amber"]}
        positions = {"questionnaire": x - width / 2, "offer": x + width / 2}
        for layer in ["questionnaire", "offer"]:
            block = summary[summary["layer"] == layer].set_index("scenario").loc[scenarios]
            means = block["mean"].to_numpy()
            errors = block["std"].to_numpy()
            bars = ax.bar(positions[layer], means, width=width, yerr=errors, capsize=4, color=colors[layer], edgecolor=COLORS["paper"], linewidth=0.8, label=labels[f"layer_{layer}"], zorder=3)
            for bar, value, error in zip(bars, means, errors):
                ax.text(bar.get_x() + bar.get_width() / 2, value + error + 0.012, f"{value:.3f}", ha="center", va="bottom", fontsize=8.5, color=COLORS["ink"], zorder=5)

        threshold_specs = [
            (0, 0.03, labels["threshold_s0"], COLORS["slate"], 0.0, "center"),
            (1, 0.15, labels["threshold_s1"], COLORS["teal"], 1.38, "right"),
            (2, 0.20, labels["threshold_s2"], COLORS["amber"], 2.38, "right"),
        ]
        for idx, value, text, color, text_x, ha in threshold_specs:
            ax.hlines(value, idx - 0.38, idx + 0.38, color=color, linestyle=(0, (3, 2)), linewidth=1.1, zorder=2)
            ax.text(text_x, value + 0.008, text, ha=ha, va="bottom", fontsize=8.0, color=color, fontweight="bold", bbox=dict(facecolor=SCENARIO_FILLS[scenarios[idx]], edgecolor="none", alpha=0.92, pad=0.15))

        ax.axhline(0, color=COLORS["grid"], linewidth=0.9)
        ax.set_xticks(x, [labels[f"scenario_{s}"] for s in scenarios])
        ax.set_ylabel(labels["ylabel"])
        ax.set_ylim(-0.035, 0.39)
        ax.legend(loc="upper left", ncol=2)
        style_data_axes(ax)
        save_figure(fig, output, pad=0.30)


def _measurement_values(stress: pd.DataFrame):
    s1 = stress[(stress["scenario"] == "S1") & stress["measurement_view"].isin(["complete", "questionnaire_noise_20", "questionnaire_noise_35"])]
    s2 = stress[(stress["scenario"] == "S2") & stress["measurement_view"].isin(["complete", "exposure_noise_20", "exposure_noise_35"])]
    def increments(frame, target, order):
        pivot = frame.pivot_table(index="measurement_view", columns="feature_set", values="r2", aggfunc="first")
        return [float(pivot.loc[level, target] - pivot.loc[level, "PIW only"]) for level in order]
    return (
        increments(s1, "PIW + questionnaire detail", ["complete", "questionnaire_noise_20", "questionnaire_noise_35"]),
        increments(s2, "PIW + product offer/exposure", ["complete", "exposure_noise_20", "exposure_noise_35"]),
    )


def render_measurement(stress: pd.DataFrame, output: Path, labels: Mapping[str, str], *, language: str) -> None:
    s1_values, s2_values = _measurement_values(stress)
    with visual_context(language):
        fig, ax = new_canvas((10.2, 5.9), language)
        add_title(ax, labels["title"], labels["subtitle"])
        x = np.arange(3, dtype=float)
        ax.plot(x, s1_values, color=COLORS["teal"], linewidth=2.5, marker="o", markersize=7, markeredgecolor=COLORS["paper"], markeredgewidth=1.2, label=labels["s1"], zorder=3)
        ax.plot(x, s2_values, color=COLORS["amber"], linewidth=2.5, marker="s", markersize=6.5, markeredgecolor=COLORS["paper"], markeredgewidth=1.2, label=labels["s2"], zorder=3)
        for values, color, offset in [(s1_values, COLORS["teal"], -0.012), (s2_values, COLORS["amber"], 0.012)]:
            for position, value in zip(x, values):
                ax.text(position, value + offset, f"{value:.3f}", ha="center", va="bottom" if offset > 0 else "top", fontsize=8.6, color=color, fontweight="bold")
        ax.set_xticks(x, ["0%", "20%", "35%"])
        ax.set_xlabel(labels["xlabel"])
        ax.set_ylabel(labels["ylabel"])
        ax.set_ylim(0.10, 0.35)
        ax.legend(loc="upper right")
        ax.text(0.0, -0.20, labels["footnote"], transform=ax.transAxes, ha="left", va="top", fontsize=8.3, color=COLORS["muted"])
        style_data_axes(ax)
        save_figure(fig, output, pad=0.35)


def render_s4(seed_metrics: pd.DataFrame, output: Path, labels: Mapping[str, object], *, language: str) -> None:
    series = [
        (labels["within_early"], "within_early_r2", COLORS["navy_mid"]),
        (labels["within_later"], "within_later_r2", COLORS["navy"]),
        (labels["random"], "random_grouped_r2", COLORS["slate"]),
        (labels["forward"], "forward_r2", COLORS["red"]),
        (labels["period"], "period_aware_r2", COLORS["teal"]),
    ]
    with visual_context(language):
        fig, ax = new_canvas((11.5, 6.4), language)
        add_title(ax, labels["title"], labels["subtitle"])
        ax.axvspan(-0.45, 1.45, facecolor=COLORS["navy_soft"], alpha=0.58, zorder=0)
        ax.axvspan(1.55, 3.45, facecolor=COLORS["slate_soft"], alpha=0.60, zorder=0)
        ax.axvspan(3.55, 4.45, facecolor=COLORS["teal_soft"], alpha=0.62, zorder=0)
        jitter = np.linspace(-0.11, 0.11, len(seed_metrics))
        for position, (label, column, color) in enumerate(series):
            values = seed_metrics[column].to_numpy(dtype=float)
            ax.scatter(np.full(len(values), position) + jitter, values, color=color, alpha=0.35, s=28, edgecolor="none", zorder=2)
            mean = float(values.mean())
            sd = float(values.std(ddof=1))
            ax.errorbar(position, mean, yerr=sd, fmt="o", color=color, markerfacecolor=color, markeredgecolor=COLORS["paper"], markeredgewidth=1.2, markersize=8, capsize=5, linewidth=1.8, zorder=4)
            ax.text(position, mean + sd + 0.020, f"{mean:.3f}", ha="center", va="bottom", fontsize=8.8, color=color, fontweight="bold")
        ax.axhline(0, color=COLORS["grid"], linewidth=0.9)
        ax.set_xticks(range(5), [item[0] for item in series])
        ax.set_ylabel(labels["ylabel"])
        ax.set_ylim(-0.04, 0.58)
        ax.text(0.5, 0.548, labels["region_within"], ha="center", fontsize=8.3, color=COLORS["navy"], fontweight="bold")
        ax.text(2.5, 0.548, labels["region_transfer"], ha="center", fontsize=8.3, color=COLORS["slate"], fontweight="bold")
        ax.text(4.0, 0.548, labels["region_regime"], ha="center", fontsize=8.3, color=COLORS["teal"], fontweight="bold")
        style_data_axes(ax)
        save_figure(fig, output, pad=0.30)


def render_decision_map(output: Path, labels: Mapping[str, str], *, language: str) -> None:
    layout = DECISION_MAP_LAYOUT
    branch_centers = layout["branch_centers"]
    with visual_context(language):
        fig, ax = new_canvas((14.0, 8.0), language)
        ax.set_xlim(0, 14)
        ax.set_ylim(0, 8)
        ax.axis("off")

        # Connectors are drawn first so they terminate cleanly beneath cards.
        draw_orthogonal_arrow(ax, [(7.0, 7.10), (7.0, 6.78)], color=COLORS["navy"], width=1.25)
        draw_orthogonal_arrow(ax, [(7.0, 5.88), (7.0, 5.52)], color=COLORS["navy"], width=1.25)
        draw_orthogonal_arrow(ax, [(4.10, 6.27), (3.72, 6.27), (3.72, 5.42), (3.35, 5.42)], color=COLORS["red"], width=1.20)
        draw_path(ax, [(7.0, 4.64), (7.0, layout["split_bus_y"])], color=COLORS["navy"], width=1.25)
        draw_path(ax, [(branch_centers[0], layout["split_bus_y"]), (branch_centers[-1], layout["split_bus_y"])], color=COLORS["navy"], width=1.25)
        for center in branch_centers:
            draw_orthogonal_arrow(ax, [(center, layout["split_bus_y"]), (center, layout["branch_top"] + 0.03)], color=COLORS["navy"], width=1.20)
            draw_path(ax, [(center, layout["branch_bottom"]), (center, layout["merge_bus_y"])], color=COLORS["navy_mid"], width=1.10)
        draw_path(ax, [(branch_centers[0], layout["merge_bus_y"]), (branch_centers[-1], layout["merge_bus_y"])], color=COLORS["navy"], width=1.20)
        draw_orthogonal_arrow(ax, [(7.0, layout["merge_bus_y"]), (7.0, layout["monitor_top"] + 0.02)], color=COLORS["navy"], width=1.20)

        # Junction points make the branch/merge logic explicit.
        ax.scatter([7.0], [layout["split_bus_y"]], s=26, color=COLORS["navy"], zorder=2.5)
        ax.scatter([7.0], [layout["merge_bus_y"]], s=26, color=COLORS["navy"], zorder=2.5)

        draw_card(ax, 4.15, 7.10, 5.70, 0.64, labels["prompt"], face=COLORS["navy_soft"], edge=COLORS["navy"], accent=COLORS["navy"], fontsize=12.5, weight="bold")
        draw_card(ax, 4.10, 5.88, 5.80, 0.90, labels["control"], face=COLORS["paper"], edge=COLORS["navy"], accent=COLORS["navy"], fontsize=11.1, weight="semibold")
        draw_badge(ax, 4.42, 6.56, "1", face=COLORS["navy"], radius=0.15, fontsize=8.0)
        draw_card(ax, 0.40, 4.90, 2.95, 1.02, labels["failure"], face=COLORS["red_soft"], edge=COLORS["red"], accent=COLORS["red"], fontsize=9.9, weight="semibold")
        ax.text(3.78, 6.49, labels["invalid"], fontsize=8.2, color=COLORS["red"], fontweight="bold", ha="right")
        draw_card(ax, 4.00, 4.64, 6.00, 0.88, labels["diagnosis"], face=COLORS["paper"], edge=COLORS["navy"], accent=COLORS["navy"], fontsize=10.8, weight="semibold")
        draw_badge(ax, 4.32, 5.30, "2", face=COLORS["navy"], radius=0.15, fontsize=8.0)
        ax.text(7.16, 5.62, labels["valid"], fontsize=8.2, color=COLORS["navy"], fontweight="bold", ha="left")

        branch_specs = [
            (branch_centers[0] - layout["branch_width"] / 2, labels["s0"], COLORS["slate_soft"], COLORS["slate"], "S0"),
            (branch_centers[1] - layout["branch_width"] / 2, labels["s1"], COLORS["teal_soft"], COLORS["teal"], "S1"),
            (branch_centers[2] - layout["branch_width"] / 2, labels["s2"], COLORS["amber_soft"], COLORS["amber"], "S2"),
        ]
        for x, text, face, edge, badge in branch_specs:
            draw_card(ax, x, layout["branch_bottom"], layout["branch_width"], layout["branch_top"] - layout["branch_bottom"], text, face=face, edge=edge, accent=edge, fontsize=9.8, weight="semibold")
            draw_badge(ax, x + 0.30, layout["branch_top"] - 0.20, badge, face=edge, radius=0.16, fontsize=7.4)

        draw_card(ax, 2.00, 0.88, 10.00, 0.86, labels["monitor"], face=COLORS["navy_soft"], edge=COLORS["navy"], accent=COLORS["navy"], fontsize=10.5, weight="semibold")
        draw_badge(ax, 2.34, 1.52, "4", face=COLORS["navy"], radius=0.15, fontsize=8.0)
        ax.text(7.0, 2.38, labels["all_branches"], ha="center", va="bottom", fontsize=8.1, color=COLORS["muted"], fontweight="bold")

        ax.plot([2.2, 4.15], [0.34, 0.34], color=COLORS["grid"], linewidth=1.0)
        ax.plot([9.85, 11.8], [0.34, 0.34], color=COLORS["grid"], linewidth=1.0)
        ax.text(7.0, 0.34, labels["takeaway"], ha="center", va="center", fontsize=11.6, fontweight="bold", color=COLORS["ink"])
        save_figure(fig, output, pad=0.22)


def render_distribution(design: pd.DataFrame, output: Path, labels: Mapping[str, str], *, language: str) -> None:
    with visual_context(language):
        fig, ax = new_canvas((9.5, 5.7), language)
        add_title(ax, labels["title"], labels["subtitle"])
        x = np.arange(len(design))
        colors = [COLORS["teal"] if int(level) == 4 else COLORS["navy_mid"] for level in design["final_piw"]]
        bars = ax.bar(x, design["actual_share"], color=colors, edgecolor=COLORS["paper"], linewidth=0.8, width=0.72, zorder=3)
        for bar, value, level in zip(bars, design["actual_share"], design["final_piw"]):
            ax.text(bar.get_x() + bar.get_width() / 2, float(value) + 0.007, f"{float(value):.0%}", ha="center", va="bottom", fontsize=8.6, color=COLORS["teal"] if int(level) == 4 else COLORS["muted"], fontweight="bold" if int(level) == 4 else "normal")
        ax.set_xticks(x, [str(int(value)) for value in design["final_piw"]])
        ax.set_xlabel(labels["xlabel"])
        ax.set_ylabel(labels["ylabel"])
        ax.set_ylim(0, max(design["actual_share"]) * 1.23)
        focus_idx = list(design["final_piw"]).index(4)
        ax.text(focus_idx, float(design.iloc[focus_idx]["actual_share"]) * 0.52, labels["focus"], ha="center", va="center", fontsize=8.3, color=COLORS["paper"], fontweight="bold", rotation=90)
        style_data_axes(ax)
        save_figure(fig, output, pad=0.30)
