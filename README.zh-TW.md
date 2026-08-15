# 同一個 PIW，為什麼客戶會做出不同選擇？

[English](README.md)

本案例以 PIW 為例；PIW 指的是一套客戶投資風險屬性與適配性評估（a client investment risk-profiling and suitability assessment），透過客戶問卷與保護規則界定可承受的商品風險範圍。

不同金融機構可能使用不同名稱與評估模型，但都面臨相近的問題：風險上限不等於完整的投資取向，也無法告訴我們客戶實際看到了哪些商品。因此，當相同風險屬性的客戶做出不同選擇時，問題不只是「PIW 是否夠準」，而是究竟哪一個系統層造成差異。這個案例展示如何判斷該修復控制層、保留既有風險框架、在合格商品範圍內使用偏好訊號、調整商品呈現流程，或加入前向監控。

本案例的問卷結構與控制邏輯依公開法規要求、公開資料與實務領域經驗重構，不代表任何單一金融機構的實際 PIW 模型。分析使用刻意設計的 synthetic client 與購買資料，讓不同可能機制可以被控制、比較與診斷，而不使用真實客戶資料。

## 先看生成資料中實際存在的兩筆紀錄

下圖直接使用 S1 生成資料中的兩筆紀錄，沒有另外編造人物：

- **C000021**：最終 PIW 4、最高可見 R4，購買 R4 成長型商品；
- **C000006**：最終 PIW 4、最高可見 R4，購買 R2 收益型商品。

圖中將商品風險保留在序數 R1–R6 尺度；成長取向、損失承受度與投資期間則另外列為 profile signals，避免與風險等級混在同一數值軸。

![兩筆實際 S1 records](outputs/figures/zh-TW/same_piw_different_choices.png)

在 S1 的 PIW 4 客戶中，有 179 筆購買 R4 成長型商品、104 筆購買 R2 收益型商品。這些都是 synthetic evidence，不是真實客戶估計。

**誤判問題所在的層級，可能讓銀行在真正問題是商品曝光時重做問卷，或在沒有穩定訊號時增加不必要的偏好模型。**

真正要回答的是：**哪一層需要改？**

![決策地圖](outputs/figures/zh-TW/decision_map.png)

## 這個案例怎麼回答問題

案例依序考慮四種可能：

1. **控制層本身有錯。** 先修復規則語意或引用，再談客戶行為。
2. **控制可信，但新增資訊沒有穩定價值。** 保留 PIW。
3. **控制可信，問卷組成保留投資取向訊號。** PIW 上限不變，只把這個訊號作為 PIW 合格商品內的獨立輸入。
4. **控制可信，商品供給／曝光最能解釋結果。** PIW 不動；記錄 offered set 與主推曝光，再調整商品呈現流程。

所有分支都需要再做前向檢查：隨機切分看似穩定的關係，到了後續期間仍可能失效。

## 候選原因一｜控制層本身可能失效

![PIW 控制層](outputs/figures/zh-TW/control_system_map.png)

公開版本實作以下重構後的 PIW 機制：

```text
回答問卷
→ 依分數得到初始 PIW
→ 檢查保護規則
→ 採用最嚴格的有效結果
→ 形成最終 PIW
→ 設定商品風險上限
```

下面這筆軌跡從初始 PIW 6 開始。三項保護規則分別產生 PIW 4、2、4，因此最終 PIW 為 2。

![可讀的決策軌跡](outputs/figures/zh-TW/decision_trace.png)

控制失效不是例行前置檢查。它本身就是「哪一層需要改」的第一個候選答案。若規則契約或旗標引用有錯，就應停止解讀客戶行為並先修復控制層。

失效方式直接呈現在案例中：

```text
沒有引用完整性檢查時：
elderly_vulnerable 誤寫成 elderly_vunerable
→ 查不到旗標時被視為 false
→ 保護規則永遠不觸發

目前的 registry validation：
Rule configuration references undeclared flags: ['elderly_vunerable']
→ engine 拒絕啟動
```

原本外觀看起來正常的靜默失效，會轉成 fail-closed 的設定錯誤。

每個問項與控制也分開標記**公開規範依據**及**具體實作方式**，避免把「法規要求蒐集這類資訊」誤寫成「法規規定這個分數、門檻或 cap」。詳見[法規與實作對應](docs/zh-TW/REGULATORY_MAPPING.md)。


## 控制可信後｜比較 S0、S1 與 S2

三個 synthetic scenarios 具有相近的整體購買表面。我們比較的是：在只看 PIW 的基礎上，加入問卷組成或商品供給／曝光後，對**未參與訓練的 synthetic clients** 是否仍帶來穩定改善。

| 情境 | 診斷發現 | 代表什麼 | 系統行動 |
|---|---|---|---|
| **S0｜沒有穩定增量** | 問卷細節與商品供給／曝光都沒有穩定增加診斷價值 | 沒有證據顯示這個購買差異需要再增加一層客戶解釋機制 | **保留 PIW**；不因表面差異重做問卷或增加模型／流程 |
| **S1｜投資取向仍有訊號** | 相同 PIW 下，問卷組成仍能區分成長取向、投資期間與損失承受度 | PIW 負責風險上限，但沒有涵蓋所有投資取向 | **PIW 上限不變**；將偏好訊號作為 PIW-eligible 商品內的排序、分群或推薦輸入 |
| **S2｜商品曝光主導** | offered set／主推商品等資訊比問卷組成更能解釋結果 | 問題比較像「系統提供了什麼選項」，而不是「客戶分數不夠精準」 | **PIW 不動**；記錄 offered set／主推曝光，調整商品排序、campaign 或介面呈現流程 |

![留出資料上的增量證據](outputs/figures/zh-TW/s0_s1_s2_evidence.png)

### S0｜沒有穩定增量：保留 PIW

問卷組成與商品供給／曝光，相較 PIW-only 都沒有帶來實質的留出診斷增量。

**決策：保留現行 PIW；不因這個購買差異重做問卷、增加偏好模型或新增流程。**

S0 的系統動作就是刻意維持較簡單的設計：現有證據不足以支持再增加一層客戶解釋機制。

### S1｜風險上限相同，投資取向仍不同：在 PIW 合格範圍內使用偏好訊號

同為 PIW 4 的客戶，成長取向、投資期間與損失承受度仍可能不同。PIW 繼續負責**最高可以承受多高的商品風險**；問卷組成則可能保留另一種可用的投資取向訊號。

具體來說，兩位 PIW 4 客戶都只能在 PIW 允許的風險範圍內選商品。若成長取向、投資期間與損失承受度的訊號穩定存在，可以把這些訊號作為**合格商品集合內的排序、分群或推薦輸入**。例如，同樣都可接觸 R1–R4，一位客戶可優先呈現較偏成長的選項，另一位則可優先呈現較偏收益的選項，而不需要改變任何一人的 PIW 上限。

**決策：保留 PIW 作為適配性上限；若要利用這個訊號，只把它用在 PIW-eligible 商品範圍內，不改 PIW 配分，也不提高風險上限。**

這個訊號應被理解為**投資取向 proxy**，不代表問卷已直接觀察到客戶的真實潛在偏好，也不代表本案例已實作完整推薦系統。

### S2｜客戶看到的商品環境不同：記錄 offered set，調整商品呈現流程

相似客戶可能接觸不同的主推商品、campaign 類別與可見風險範圍。在這個情境中，商品供給／曝光紀錄提供最強的診斷訊號。

這時真正需要補的不是另一個客戶分數，而是 exposure data：客戶當時實際看到哪些商品、哪些商品被主推、所屬 campaign 類別，以及可見的商品風險範圍。若這些欄位最能解釋購買差異，介入點就在商品排序、主推、campaign 或介面呈現流程。

**決策：PIW 不動；先把 offered set／主推曝光變成可追溯資料，再檢查並調整商品呈現流程。**

<details>
<summary><strong>選讀：技術數值怎麼讀？</strong></summary>

圖上的長條是五組固定留出切分中，相較 PIW-only 的 paired R² 增量：

- S0：最大改善約 **0.014**
- S1：問卷組成改善約 **0.200**
- S2：商品供給／曝光改善約 **0.305**

R² 只用來比較資訊層的診斷增量，**不是**成功率、商業提升幅度或因果效果。

</details>

## 選讀穩健性｜測量品質下降時，訊號是否仍存在？

在設定的問卷或商品供給／曝光雜訊下，核心診斷訊號會衰減，但仍保持為正。這是輔助技術證據，不是新的業務分支，也不新增 acceptance gate。

此面板採用**單一 deterministic held-out split**；主證據圖則呈現**五次 repeated held-out splits 的平均值**，因此兩張圖的增量數字不需要完全相同。

![測量誤差壓力測試](outputs/figures/zh-TW/measurement_error_stress.png)

## 所有分支皆需檢查｜能否向未來期間轉移

十個 generation seeds 顯示前期與後期資料各自都能被學習，其中後期內部驗證是五種比較中最高的一組。真正失效的是把前期學到的關係直接轉移到後期。

![五種多 seed 時間驗證](outputs/figures/zh-TW/s4_random_vs_forward.png)

**決策：重新校準前，必須加入 forward validation 與時間監控。**

S4 是輔助性的 validation lesson，不是第四種核心業務機制，也不代表任何真實機構的 PIW 已經發生 drift。

## 最後得到的決策地圖

| 發現 | 應採取的行動 |
|---|---|
| PIW 規則或引用有問題 | 停止行為解讀，先修復控制層 |
| 加入資料仍沒有穩定改善 | 保留 PIW；不因表面差異增加模型或流程 |
| 問卷組成保留投資取向訊號 | PIW 上限不變；只在 PIW-eligible 商品內使用偏好訊號 |
| 商品供給／曝光主導結果 | 記錄 offered set／主推曝光，調整商品呈現流程 |
| 隨機驗證無法向未來轉移 | 加入 forward validation 與時間監控 |

PIW 回答的是**「風險邊界到哪裡？」**；偏好輸入回答的是**「在已符合 PIW 的商品裡，哪些選項值得優先呈現？」**；exposure data 回答的是**「客戶實際看到了哪些選項？」**。把三種責任拆開後，相似的購買表面才不會被錯誤送去同一個系統層處理。

## 這個案例展示的能力

- 將金融問卷與保護規則轉成可測試、可追溯的系統；
- 區分風險適配性、投資取向訊號與商品曝光；
- 找出問題位於控制、模型、商品流程或監控的哪一層；
- 將分析結果轉成具體系統決策；
- 在沒有穩定證據時保留較簡單的做法。

## 重現

```bash
python -m pip install -r requirements.lock
python -m pip install -e . --no-deps
python scripts/build_public_evidence.py
pytest -q
python scripts/execute_notebooks.py
```

Build script 會使用固定 seeds 重新生成 synthetic data、證據表、英文與繁中圖表及 evidence manifest。

所有公開圖表（包含 `decision_map.png`）都由 repository 內的 `src/piw_diagnostics/visual_system.py`、`figures.py`、`figures_zh.py` 經 build script 產生；不依賴外部或另外生成的圖片素材。

## 證據邊界

所有客戶與購買結果均為 synthetic。本案例展示方法、系統設計與決策邏輯，沒有驗證任何機構的真實 PIW 成效、真實客戶因果效果或商業提升。

## 文件導航

- [方法說明](docs/zh-TW/METHODOLOGY.md)
- [證據登錄表](docs/zh-TW/EVIDENCE_REGISTER.md)
- [法規與實作對應](docs/zh-TW/REGULATORY_MAPPING.md)
- [公開法規來源](docs/zh-TW/REGULATORY_SOURCES.csv)
- [來源與匿名化](docs/zh-TW/SOURCE_AND_ANONYMISATION.md)
- [已知限制](docs/zh-TW/KNOWN_LIMITATIONS.md)
