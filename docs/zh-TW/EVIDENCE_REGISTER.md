# 證據登錄表

公開案例只使用具有明確證據路徑的主張。主畫面優先使用業務語言；R²、MAE、重複切分與 placebo 留在技術層。

| Claim ID | 人類閱讀版主張 | 技術證據 | 邊界 |
|---|---|---|---|
| P-01 | PIW 被呈現為可追溯的風險控制層。 | `config/questionnaire.yaml`、`config/piw_rules.yaml`、`src/piw_control/engine.py`、`sample_decision_trace.json` | 不宣稱 production readiness。 |
| P-02 | 規則語意與引用完整性構成解讀客戶選擇前的第一個診斷分支。 | `tests/test_engine.py`、`outputs/tables/integrity_negative_test.txt` | 只涵蓋兩項限縮檢查。 |
| P-03 | 若加入更多資料仍沒有穩定改善，應保留 PIW。 | S0 held-out 最大增量約 0.014。 | 合成情境。 |
| P-04 | 若問卷組成保留同一 PIW 內的投資取向訊號，只在 PIW 合格商品內使用該訊號，不提高風險上限。 | S1 問卷資訊增量約 0.200。 | 條件式證據，不代表真實客戶效果。 |
| P-05 | 若商品供給／曝光主導選擇，應先記錄 offered set／主推曝光並調整商品呈現流程，不先重做 PIW。 | S2 offer／exposure 增量約 0.305。 | 不屬於現場因果估計。 |
| P-06 | 隨機驗證看似可用，不代表模型能向未來期間轉移。 | random R² 0.267；forward R² 0.005；period-aware R² 0.409。 | 輔助性的合成 monitoring lesson。 |
| P-07 | 不同證據分別支持修復、保留、新增、調整或監控。 | `integrated_decision_map.csv`、`decision_map.png` | 總結性主張。 |

## R² 在本案例中的角色

R² 只用來比較：在未參與訓練的合成資料上，加入某一層資訊後，是否比只看 PIW 更能解釋購買風險差距。

它不是：

- 預測成功率；
- 業務提升百分比；
- conversion／revenue uplift；
- 真實客戶因果效果。

## 禁止延伸的主張

- 本 artifact 不代表特定機構目前的 production system。
- 本案例不驗證真實 PIW 模型或真實客戶行為。
- 本案例不建立 conversion、revenue、sales 或 commercial uplift。
- 本案例沒有實作完整的 suitability matrix。


## 稽核性控制

- `public_build_acceptance.csv` 記錄觀測值、比較運算子、門檻、單位與判定結果。
- `conditional_distance_realised.csv` 僅作為診斷輸出。
- `conditional_distance_expected_summary.csv` 是表面相似度的 acceptance evidence。
- 設定檔中的 `basis` 欄位將規範脈絡與具體實作分開，同時避免揭露內部來源脈絡。
