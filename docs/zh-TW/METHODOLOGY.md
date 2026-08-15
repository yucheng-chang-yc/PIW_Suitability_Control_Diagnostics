# 方法說明

## PIW 控制層

Engine 載入 public-safe 問卷與規則設定，計算 Q0–Q12、將原始分數映射至六個 PIW bands、從初始 PIW 評估每項保護規則，並選擇最嚴格結果。

公開案例的兩項承重控制完整性檢查為：

- 設定檔中的 resolution 名稱必須與實際執行政策一致；
- 所有被規則引用的 flags 必須存在於已宣告的 registry。

本 repository 的商品 eligibility 僅指 **risk-level eligibility**：商品風險等級不得高於最終 PIW。

`status_actions` 是宣告式輸出。本 repository 沒有實作 downstream consumer，這些 action 也不會在本 artifact 中改變 risk-level eligibility。

## Synthetic population

母體為本作品集案例獨立生成。PIW 1–6 的設計分布分別為 12%、16%、22%、20%、18% 與 12%。這些比例是分析設計，不是任何銀行或客戶母體的估計值。

## S0–S2 機制

三個情境皆維持相同 compliance constraint，並讓可見的 PIW utilisation surfaces 近似。

- **S0：**同一 PIW 內的結果差異獨立於問卷 profile 與已記錄 exposure。
- **S1：**問卷組成承載剩餘的偏好機制。
- **S2：**已記錄的商品供給與 featured-product exposure 承載主要機制。

主要公開證據使用 ridge regression 與 multinomial logistic regression，並以五組固定的 held-out splits 驗證。可解釋的 feature sets 分別隔離 PIW、問卷細節與商品供給／曝光紀錄。

## S4 監控模組

相同 synthetic clients 出現在前期與後期，結果直接由兩套 period-specific profile mechanisms 生成，並刻意讓平均 gap surfaces 接近。評估包括：

- 期間內 holdouts；
- 混合期間的 grouped random holdout；
- 前期到後期的 forward transfer；
- 納入期間 interactions 的模型；
- stationary regime 內的 true placebo breakpoints；
- 十組 generation seeds。

## 重現性

`python scripts/build_public_evidence.py` 會重新生成所有公開 data、tables、figures 與 hashes。Notebooks 讀取 frozen outputs，並呼叫與 build script 相同的 package code。


## Surface-similarity diagnostic

`mechanism_strength` 實際代表 mechanism-retention probability：weak = 0.35、moderate = 0.65、strong = 1.00。Weak／moderate 的 realised panel 含有 Bernoulli retention noise，因此單一 panel 的 conditional distance 只保留為 diagnostic。

Acceptance metric 會對 retention draw 取期望、在各 PIW stratum 內計算 total-variation distance，再依 synthetic PIW distribution 加權。宣告的 500-seed suite 必須在每個 scenario pair 上滿足平均距離 `weak < moderate < strong`，且 maximum expected population-weighted total variation 不得超過 0.02。
