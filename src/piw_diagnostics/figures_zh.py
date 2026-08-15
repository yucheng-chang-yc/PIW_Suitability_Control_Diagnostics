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
            "title": "同為 PIW 4、同樣最高可見 R4，實際選擇仍不同",
            "subtitle": "取自生成 S1 資料的兩筆實際 synthetic records",
            "ceiling": "共同 PIW／商品可見上限 · R4",
            "profile": "成長取向 {growth:.2f}  ·  損失承受度 {loss:.2f}  ·  投資期間 {horizon:.2f}",
            "axis": "實際購買商品風險等級（序數 R1–R6）",
            "category_growth": "成長型",
            "category_income": "收益型",
            "category_balanced": "平衡型",
            "category_capital_preservation": "資產保全型",
        },
        language="zh",
    )


def control_system_map(output: Path) -> None:
    render_control_map(
        output,
        {
            "title": "PIW 建立可追溯的風險控制邊界",
            "subtitle": "控制鏈決定可接觸的風險上限，但不直接預測客戶最後會選哪一類商品。",
            "steps": [
                "回答\n問卷",
                "依分數得到\n初始 PIW",
                "套用\n保護規則",
                "形成\n最終 PIW",
                "設定可接觸的\n風險上限",
            ],
            "footer": "可追溯的控制邊界  ≠  商品選擇預測",
        },
        language="zh",
    )


def decision_trace(trace_path: Path, output: Path) -> None:
    render_decision_trace(
        trace_path,
        output,
        {
            "title": "Decision trace 清楚呈現最終 PIW 為何改變",
            "subtitle": "最嚴格且有效的保護性結果，決定最後的風險控制邊界。",
            "raw": "問卷總分\n{value:.1f}",
            "initial": "初始 PIW\n{value}",
            "rules_title": "已觸發的保護規則",
            "rule_names": {
                "education_junior_high_or_below": "學歷條件",
                "guardianship_or_assistance": "監護／輔助狀態",
                "risk_weighted_above_return": "風險與報酬回答矛盾",
            },
            "cap": "上限 {value}",
            "strictest": "最嚴格",
            "final": "最終 PIW\n{value}",
            "footer": "讀者可以辨認哪一條規則改變結果，並稽核最後形成的風險邊界。",
        },
        language="zh",
    )


def s0_s1_s2_evidence(raw: pd.DataFrame, output: Path) -> None:
    render_s012(
        raw,
        output,
        {
            "title": "哪一類資訊能穩定增加診斷價值？",
            "subtitle": "五次 repeated splits 的平均留出 R² 增量；誤差棒呈現切分間差異。",
            "layer_questionnaire": "問卷組成",
            "layer_offer": "商品供給／曝光",
            "threshold_s0": "兩者皆 ≤ 0.03",
            "threshold_s1": "問卷訊號 ≥ 0.15",
            "threshold_s2": "供給／曝光 ≥ 0.20",
            "scenario_S0": "S0\n保留 PIW",
            "scenario_S1": "S1\n新增訊號層",
            "scenario_S2": "S2\n調整流程",
            "ylabel": "相較 PIW-only 的留出 R² 增量",
        },
        language="zh",
    )


def s4_random_vs_forward(seed_metrics: pd.DataFrame, output: Path) -> None:
    render_s4(
        seed_metrics,
        output,
        {
            "title": "後期資料本身可學習；前期到後期的直接轉移失效",
            "subtitle": "十個固定 generation seeds，分開檢查各期間可學習性與跨期轉移。",
            "within_early": "前期內部\n留出",
            "within_later": "後期內部\n留出",
            "random": "跨期間\n隨機切分",
            "forward": "前期 → 後期\n前向驗證",
            "period": "納入\n期間差異",
            "ylabel": "各 generation seed 的留出 R²",
            "region_within": "期間內部",
            "region_transfer": "轉移驗證",
            "region_regime": "納入 REGIME",
        },
        language="zh",
    )


def measurement_error_stress(stress: pd.DataFrame, output: Path) -> None:
    render_measurement(
        stress,
        output,
        {
            "title": "測量雜訊使診斷訊號衰減，但訊號仍保持為正",
            "subtitle": "問卷與商品供給／曝光資料品質下降時的輔助穩健性證據。",
            "s1": "S1 問卷訊號",
            "s2": "S2 商品供給／曝光訊號",
            "xlabel": "設定的測量雜訊",
            "ylabel": "相較 PIW-only 的留出 R² 增量",
            "footnote": "本圖採單一 deterministic split；主 S0／S1／S2 圖呈現五次切分平均。",
        },
        language="zh",
    )


def decision_map(output: Path) -> None:
    render_decision_map(
        output,
        {
            "prompt": "同一 PIW，客戶選擇卻不同",
            "control": "第一個候選原因：PIW 控制層本身是否可信？",
            "failure": "規則語意或引用無效\n→ 先修復控制層",
            "invalid": "無效",
            "valid": "有效",
            "diagnosis": "控制有效時，加入哪一類資訊會改變診斷？",
            "s0": "沒有穩定改善\n→ 保留 PIW",
            "s1": "投資取向訊號仍有資訊\n→ 用於合格商品內排序",
            "s2": "商品曝光主導\n→ 調整商品呈現流程",
            "all_branches": "每一條診斷分支都必須檢查",
            "monitor": "這段關係能否向未來期間轉移？  →  持續監測",
            "takeaway": "先找出原因，再改正確的系統層級。",
        },
        language="zh",
    )


def synthetic_distribution(design: pd.DataFrame, output: Path) -> None:
    render_distribution(
        design,
        output,
        {
            "title": "獨立設計的 synthetic PIW 分布",
            "subtitle": "這是公開作品的設計輸入，不重構任何機構的真實客群比例。",
            "xlabel": "最終 PIW",
            "ylabel": "Synthetic population share",
            "focus": "案例焦點",
        },
        language="zh",
    )
