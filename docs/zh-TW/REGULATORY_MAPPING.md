# 法規與實作對應

公開法規足以支持 PIW／KYC 機制的**資料面向與適合度目的**，但沒有直接規定本 artifact 的完整選項、配分、六個 PIW bands、caps 或 executable thresholds。

因此設定檔分成兩個獨立維度：

- `normative`：該資料面向或控制目的的公開規範／作業脈絡；
- `implementation`：具體配分、aggregation、threshold、control 或 output 在本重構中如何被 operationalise。

例如：

| 項目 | Normative basis | Implementation basis | 含義 |
|---|---|---|---|
| Q3 職業 | `product_specific_regulatory_context` | `operationalised_scoring` | 職業是公開 KYC 考量因素；2 分配分並非法規分數。 |
| Q8／Q9 一致性 | `general_suitability_regulatory_baseline` | `operationalised_threshold` | 風險理解與投資經驗需要評估；具體矛盾門檻是實作選擇。 |
| PIW bands | `general_suitability_regulatory_baseline` | `operationalised_threshold` | 法規要求風險分類；六級與切點屬重構設定。 |
| 風險等級 eligibility | `general_suitability_regulatory_baseline` | `operationalised_control` | 客戶與商品風險需配適；`product risk <= final PIW` 是本 artifact 的限縮實作。 |

完整逐項 mapping 位於 [`REGULATORY_MAPPING.csv`](REGULATORY_MAPPING.csv)，來源名稱、日期、角色與網址位於 [`REGULATORY_SOURCES.csv`](REGULATORY_SOURCES.csv)。

除非公開規範直接指定 exact implementation，否則不會把配分或門檻描述成法規直接要求。
