# 已知限制

- 客戶母體與結果均為 synthetic data。
- 本專案不驗證任何真實機構的 PIW 模型。
- 本專案不估計真實客戶的因果效果。
- Eligibility 僅涵蓋商品風險等級上限，並非完整 suitability matrix。
- 本專案不宣稱 conversion、revenue、sales 或 commercial uplift。
- S4 是受控的監控示例，不是真實世界 drift 的證據。
- 先前的 S3 process／channel implementation 不納入公開證據。
- 本 repository 是 portfolio case，不是 production banking system。

- `status_actions` 只產生宣告式輸出，尚未連動 downstream workflow 或 eligibility consequence。
