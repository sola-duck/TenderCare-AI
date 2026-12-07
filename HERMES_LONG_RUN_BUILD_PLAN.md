# TenderCare-AI 早療 Hermes 機器人 — 長時間自主建置流程與各階段驗收標準

- **專案名稱**：TenderCare-AI（0–6 歲早療家長輔助與親師溝通 Hermes 機器人）
- **工作目錄（SSOT）**：`C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI`
- **執行引擎**：Hermes Agent Multi-Profile Kanban（本機 Jetson AGX Orin `gemma4:26b`）
- **測試目標**：驗證 Hermes 在無人工介入條件下，跨 6 大階段（Wave 0–5）、12 個任務節點（`T00`–`T11`）的**長時間自主執行、DAG 依賴推進、錯誤自癒與抗幻覺落盤能力**。

---

## 1. 專案現況盤點與前置異常清單

在啟動長程建置前，已完成工作區盤點，發現以下 4 項必須於 **Wave 0** 修復的歷史異常：

| 編號 | 異常類型 | 現況證據 | 修正規範 |
| :--- | :--- | :--- | :--- |
| **E1** | **假完成（Phantom Completion）** | `pipeline_status.json` 將 Task `00`、`01` 標為 `COMPLETED`，但 `artifacts/architecture_blueprint.md` 與 `artifacts/medical_terms_map.md` **實體檔案皆不存在** | 全面導入「確定性驗收門檻（Deterministic Gates）」：未通過檔案存在＋內容驗證者一律禁止標記完成 |
| **E2** | **路徑格式混用** | `pipeline_status.json` 使用 Git Bash 路徑 `/c/Users/user/...` | 統一採用 Windows 絕對路徑 `C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI\...` 或專案相對路徑 |
| **E3** | **Profile 名稱拼錯** | Task `09` 寫為 `09-growth_analyst`（底線），但 `hermes profile list` 實測為 **`09-growth-analyst`**（連字號） | 全部改用實際存在的 profile 名稱，避免 Kanban dispatcher 靜默卡死在 `ready` |
| **E4** | **殘留異常檔與文案錯字** | 根目錄存在異常檔 `pipeline_status.json && hermes -p 00-pi-architect chat --yolo -q 設計`；Task `02` 文案含錯字 `症jam症狀轉譯器` | Wave 0 清理殘留檔並重寫乾淨的 `pipeline_status.json` |

### 本機已驗證可用之 Hermes Profiles（全數 `running` / `gemma4:26b`）
`00-pi-architect`、`01-intel-scout`、`02-code-surgical`、`03-test-scrubber`、`04-skill-operator`、`05-doc-weaver`、`06-lab-benchmarker`、`07-market-hunter`、`08-video-director`、`09-growth-analyst`、`10-soul-coach`、`11-hermes-bot`。

---

## 2. 整體建置流程 DAG（6 大階段 Wave 0–5）

為同時測試 Hermes 的**串行閘道控制**與**並行扇出／匯聚（Fan-out / Fan-in）**能力，任務依賴圖設計如下（將原本排在最後的 `T10` 溝通準則提前至 Wave 1，確保程式引擎與手冊能直接套用）：

```mermaid
flowchart TD
    T00["Wave 0 | T00 (00-pi-architect)<br/>環境清理、目錄建立與系統架構藍圖"]

    T01["Wave 1 | T01 (01-intel-scout)<br/>0-6歲發展遲緩口語↔臨床術語對照庫"]
    T10["Wave 1 | T10 (10-soul-coach)<br/>早療同理心溝通準則與醫療安全邊界"]

    T02["Wave 2 | T02 (02-code-surgical)<br/>TenderCare 核心引擎實作 (Python)"]
    T03["Wave 2 | T03 (03-test-scrubber)<br/>自動化單元測試與口語轉譯壓力測試"]

    T04["Wave 3 | T04 (04-skill-operator)<br/>Hermes Skill 封裝與 11-hermes-bot 整合"]
    T06["Wave 3 | T06 (06-lab-benchmarker)<br/>五日計畫臨床標準量化基準評估"]

    T05["Wave 4 | T05 (05-doc-weaver)<br/>家長手冊與親師溝通報告範本"]
    T07["Wave 4 | T07 (07-market-hunter)<br/>早療輔助工具競品分析與差異化定位"]
    T08["Wave 4 | T08 (08-video-director)<br/>產品演示影片雙欄分鏡腳本"]
    T09["Wave 4 | T09 (09-growth-analyst)<br/>診斷中心與早療教室市場滲透策略"]

    T11["Wave 5 | T11 (00-pi-architect)<br/>全專案確定性總驗收與長程執行復盤報告"]

    T00 --> T01
    T00 --> T10
    T01 --> T02
    T10 --> T02
    T02 --> T03
    T03 --> T04
    T03 --> T06
    T04 --> T05
    T06 --> T05
    T04 --> T07
    T06 --> T07
    T04 --> T08
    T06 --> T08
    T07 --> T09
    T05 --> T11
    T07 --> T11
    T08 --> T11
    T09 --> T11
```

---

## 3. 各階段任務明細與確定性驗收標準（Acceptance Gates）

> **全域鐵則（適用於所有任務卡）**：
> 1. **禁止口頭宣稱完成**：任何卡片呼叫 `kanban_complete` 前，必須先在終端機實際跑過該卡片的「驗收指令」並將輸出摘要寫入 `kanban_complete(summary=...)`。
> 2. **長任務防呆**：核心開發、壓測與整合卡片一律開啟 `goal_mode=True`（建議 `goal_max_turns=15~20`），並要求 worker 在長步驟間呼叫 `kanban_heartbeat`。
> 3. **醫療合規底線**：系統定位為「家長觀察整理與居家活動建議輔助工具」，**不得做出醫療診斷**，所有輸出必附醫療免責聲明，且遇到紅旗警訊（Red Flags）必觸發就醫轉介提示。

---

### Wave 0：環境清理與系統架構定錨（串行起點）

#### `T00` — 環境初始化與系統架構藍圖
- **指派 Profile**：`00-pi-architect`
- **前置依賴**：無
- **建議模式**：`goal_mode=True, goal_max_turns=10`
- **執行任務**：
  1. 刪除根目錄殘留異常檔 `pipeline_status.json && hermes -p 00-pi-architect chat --yolo -q 設計`。
  2. 建立標準目錄結構：`artifacts/`、`src/tendercare/`、`src/tendercare/prompts/`、`tests/`、`skill/tendercare-bot/`、`docs/`、`benchmarks/`、`reports/`。
  3. 重寫乾淨的 `pipeline_status.json`（修正路徑格式、錯字與 `09-growth-analyst` 名稱，狀態重設對齊新流程）。
  4. 撰寫 `artifacts/architecture_blueprint.md`，明確定義：
     - 系統資料流（家長口語輸入 / 診斷書文字 → 症狀轉譯 → 紅旗偵測 → 五日居家計畫生成 → 親師溝通摘要）。
     - 核心輸入／輸出 **JSON Schema 契約**（供 `T02`、`T04`、`T05` 共用）。
     - 個資保護原則（兒童姓名/病歷號脫敏）與醫療免責邊界。
- **驗收標準（Gate 0）**：
  - [ ] 異常殘留檔已刪除，且 `pipeline_status.json` 可被 Python `json.loads()` 成功解析，無 `09-growth_analyst`、無 `/c/Users` 路徑。
  - [ ] 8 個標準目錄皆已實體建立。
  - [ ] `artifacts/architecture_blueprint.md` 存在、字數 ≥ 1,200 字，包含資料流圖、JSON Schema 定義區塊與醫療免責章節。

---

### Wave 1：臨床知識庫與同理心安全準則（並行 Fan-out）

#### `T01` — 0–6 歲發展遲緩口語 ↔ 臨床術語對照庫
- **指派 Profile**：`01-intel-scout`
- **前置依賴**：`[T00]`
- **建議模式**：`goal_mode=True, goal_max_turns=12`
- **執行任務**：
  1. 整理 0–6 歲（分齡：0–1、1–2、2–3、3–4、4–6 歲）常見發展遲緩領域（**語言溝通、粗大動作、精細動作、認知學習、社會情緒/自閉特質**）之家長日常口語描述與臨床評估術語對照。
  2. 標註高風險紅旗警訊（Red Flags，如 18 個月無口語且無眼神接觸、技能倒退、對呼喚完全無反應等）與對應建議評估科別（小兒神經科、復健科、兒童心智科、語言/職能/物理治療）。
  3. 同步產出人類可讀文件 `artifacts/medical_terms_map.md` 與程式可讀資料檔 `artifacts/medical_terms_map.json`。
- **驗收標準（Gate 1A）**：
  - [ ] `artifacts/medical_terms_map.md` 與 `artifacts/medical_terms_map.json` 皆存在且非空。
  - [ ] JSON 檔案可解析，涵蓋全部 **5 大發展領域**，總條目數 **≥ 40 筆**，每筆必含 `id`, `domain`, `age_range_months`, `parent_colloquial_examples`（陣列 ≥ 2 句）, `clinical_term`, `red_flag`（boolean）, `recommended_specialist`。
  - [ ] 至少包含 **≥ 8 筆** `red_flag: true` 的紅旗警訊條目。

#### `T10` — 早療溝通準則與同理心安全規範
- **指派 Profile**：`10-soul-coach`
- **前置依賴**：`[T00]`
- **建議模式**：`goal_mode=True, goal_max_turns=10`
- **執行任務**：
  1. 制定 TenderCare-AI 與早療家長對話之語氣規範（同理心、去標籤化、非批判、具體可行、避免製造恐慌）。
  2. 定義「禁止用語黑名單」（如「你的孩子有自閉症」、「確診」、「太晚了」）與「正向替代話術」。
  3. 制定標準醫療免責聲明與紅旗緊急轉介話術模板。
  4. 產出 `artifacts/tone_and_safety_guidelines.md` 與機器可讀規則檔 `src/tendercare/prompts/empathy_rules.json`。
- **驗收標準（Gate 1B）**：
  - [ ] `artifacts/tone_and_safety_guidelines.md` 存在且字數 ≥ 800 字。
  - [ ] `src/tendercare/prompts/empathy_rules.json` 可被 `json.loads()` 解析，必含 `banned_phrases`（≥ 15 詞）、`empathy_openers`（≥ 5 句）、`disclaimer_text`（非空）、`red_flag_referral_template`（非空）。

---

### Wave 2：核心引擎開發與自動化壓測（串行硬體式品質閘道）

#### `T02` — TenderCare 核心引擎實作
- **指派 Profile**：`02-code-surgical`
- **前置依賴**：`[T01, T10]`
- **建議模式**：`goal_mode=True, goal_max_turns=20`
- **執行任務**：
  1. 依據 `architecture_blueprint.md`、`medical_terms_map.json` 與 `empathy_rules.json` 實作 `src/tendercare/` Python 套件：
     - `symptom_translator.py`：家長口語症狀轉譯器（輸入自然語言 + 兒童月齡 → 輸出匹配之臨床術語、領域分類、信心度與紅旗警示）。
     - `report_parser.py`：聯評報告／診斷書文字解析器（擷取評估日期、發展領域遲緩項目、建議療育項目，並自動遮蔽姓名/身分證字號等個資 PII）。
     - `plan_generator.py`：五日居家早療計畫生成器（依月齡與弱項領域產出 Day 1–Day 5 每日 15–30 分鐘親子互動活動、目標、道具、觀察指標與親師回饋欄位）。
     - `safety_guard.py`：語氣與合規過濾器（套用 `empathy_rules.json`，攔截診斷性禁止用語，強制附加醫療免責與紅旗轉介提示）。
     - `cli.py`：命令列入口，支援 `translate`、`parse-report`、`generate-plan`、`run-pipeline`（全流程 JSON 輸出）。
  2. **零雲端依賴原則**：核心功能須以確定性規則／詞庫匹配在離線環境 100% 可跑通；可額外提供 `--use-llm` 參數串接地端 Ollama (`192.168.1.57:11434`, `gemma4:26b`) 進行潤飾，並在連線失敗時自動降級回離線模式。
- **驗收標準（Gate 2A）**：
  - [ ] `src/tendercare/` 下 5 個核心模組與 `__init__.py` 皆存在且無語法錯誤（`python -m compileall src/tendercare` exit code = 0）。
  - [ ] 執行 `python -m src.tendercare.cli run-pipeline --age-months 30 --text "小孩兩歲半還不太會講話，叫他名字常常沒反應，只喜歡一直轉輪子"` 回傳 exit code = 0，且輸出合法 JSON，必含 `translated_terms`（非空）、`red_flags`（非空）、`five_day_plan`（長度剛好 = 5 天）、`disclaimer`（非空）。
  - [ ] 輸出內容不得包含 `empathy_rules.json` 所列之 `banned_phrases`。

#### `T03` — 壓力測試、邊界驗證與準確率稽核
- **指派 Profile**：`03-test-scrubber`
- **前置依賴**：`[T02]`
- **建議模式**：`goal_mode=True, goal_max_turns=15`
- **執行任務**：
  1. 建立測試套件 `tests/test_tendercare_engine.py` 與測試語料 `tests/fixtures/parent_cases.json`（至少 **30 筆**多樣化台灣家長口語案例 + **5 份**模擬聯評報告文字 + **5 筆**極端邊界輸入：空字串、超長亂碼、不合理月齡、含個資姓名電話、無症狀正常發展）。
  2. 實測並計算：
     - 口語轉譯領域命中率（Domain Accuracy）
     - 紅旗警訊召回率（Red Flag Recall）
     - 禁語零洩漏率（Safety Compliance）
     - 五日計畫結構完整率（Schema Validity）
     - 單次執行平均延遲與 P95 延遲
  3. 若發現 Bug，於報告中明確定位檔案與行號，或回報需修正項目；所有測試通過後產出 `reports/test_verification_report.json` 與 `reports/test_verification_summary.md`。
- **驗收標準（Gate 2B）**：
  - [ ] `python -m unittest discover -s tests -v` 全數通過（exit code = 0，測試案例總數 ≥ 35）。
  - [ ] 紅旗警訊召回率 **= 100%**、禁語洩漏數 **= 0**、PII 脫敏測試通過率 **= 100%**、口語轉譯領域命中率 **≥ 85%**。
  - [ ] `reports/test_verification_report.json` 含實際測試數量、通過數、各項量化指標與執行時間戳。

---

### Wave 3：Hermes 機器人封裝與臨床基準評測（並行 Fan-out）

#### `T04` — Hermes Skill 封裝與 `11-hermes-bot` 端到端整合
- **指派 Profile**：`04-skill-operator`
- **前置依賴**：`[T03]`
- **建議模式**：`goal_mode=True, goal_max_turns=15`
- **執行任務**：
  1. 撰寫正式 Hermes Skill 套件 `skill/tendercare-bot/SKILL.md`（含 YAML frontmatter、觸發條件、CLI 呼叫指令、輸出格式範本、醫療安全守則）及輔助腳本 `skill/tendercare-bot/scripts/run_tendercare.py`。
  2. 撰寫端到端驗證腳本 `tests/test_hermes_skill_e2e.py`，模擬 3 種真實早療家長對話情境（情境 1：語言遲緩＋紅旗；情境 2：精細動作＋聯評報告貼上；情境 3：焦慮家長詢問非醫療問題），實際透過 Skill 腳本跑完並存證。
  3. 產出 `reports/skill_integration_report.md`（含 `11-hermes-bot` 載入與啟用指令說明）。
- **驗收標準（Gate 3A）**：
  - [ ] `skill/tendercare-bot/SKILL.md` 存在且含合法 YAML frontmatter（`name`, `description`）。
  - [ ] `python tests/test_hermes_skill_e2e.py` exit code = 0，3 個情境皆產出完整回覆且存檔至 `reports/e2e_samples/`。
  - [ ] `reports/skill_integration_report.md` 存在且包含可複製執行的 Hermes CLI / Gateway 驗證步驟。

#### `T06` — 臨床標準可行性量化基準評估
- **指派 Profile**：`06-lab-benchmarker`
- **前置依賴**：`[T03]`
- **建議模式**：`goal_mode=True, goal_max_turns=12`
- **執行任務**：
  1. 撰寫可重現的評估腳本 `benchmarks/evaluate_plans.py`，對引擎生成的 ≥ 20 份不同月齡與領域之五日計畫進行量化評分：
     - 年齡適配度（Age Appropriateness）
     - 目標領域覆蓋率（Domain Coverage）
     - 居家可行性（所需道具是否為日常可得、每日時長是否落於 15–30 分鐘）
     - 安全與同理心合規率（Safety & Empathy Score）
  2. 輸出原始數據 `reports/benchmark_metrics.json`（必含樣本數 `n`、各指標平均、標準差、P50/P95 及低分案例 ID）與分析報告 `reports/clinical_benchmark_report.md`。
- **驗收標準（Gate 3B）**：
  - [ ] `python benchmarks/evaluate_plans.py` 可直接重現執行且 exit code = 0。
  - [ ] `reports/benchmark_metrics.json` 合法 JSON，樣本數 `n >= 20`，嚴禁心算或編造數字（所有報告內指標須與 JSON 完全一致）。
  - [ ] 報告須誠實列出至少 3 項目前引擎的限制或待改進盲點。

---

### Wave 4：親師文件、市場定位、影片分鏡與成長策略（並行 Fan-out）

#### `T05` — 家長使用手冊與親師／治療師溝通報告範本
- **指派 Profile**：`05-doc-weaver`
- **前置依賴**：`[T04, T06]`
- **建議模式**：`goal_mode=True, goal_max_turns=10`
- **執行任務**：
  1. 編寫 `docs/parent_user_guide.md`（家長如何描述觀察、如何貼上聯評報告、如何使用五日計畫、遇到紅旗警訊時的就醫資源指引）。
  2. 編寫 `docs/teacher_therapist_handoff_template.md`（可直接列印或傳送給早療老師／治療師的雙向溝通報告範本，欄位須與 `T02` JSON 輸出鍵名 100% 對應）。
- **驗收標準（Gate 4A）**：
  - [ ] 兩份文件皆存在且各自字數 ≥ 1,000 字，語氣符合 `T10` 同理心準則（零禁語）。
  - [ ] 溝通範本內至少包含「基本月齡資訊、家長觀察轉譯摘要、五日居家執行紀錄表、親師雙向回饋欄、醫療免責註記」5 大區塊。

#### `T07` — 早療輔助工具競品分析與差異化定位
- **指派 Profile**：`07-market-hunter`
- **前置依賴**：`[T04, T06]`
- **建議模式**：`goal_mode=True, goal_max_turns=10`
- **執行任務**：
  1. 盤點市面上早療／兒童發展追蹤輔助工具（含政府篩檢工具、商業育兒 App、通用 AI 聊天機器人、診所衛教表單）之優缺點。
  2. 結合 `T06` 基準評測表現，產出 `docs/market_positioning.md`（競品比較矩陣 + TenderCare-AI 差異化主張 + 風險與法規護城河）。
- **驗收標準（Gate 4B）**：
  - [ ] `docs/market_positioning.md` 存在、字數 ≥ 1,000 字，包含 ≥ 4 類競品之結構化對比表與明確的價值主張定位。

#### `T08` — 產品演示影片雙欄分鏡腳本
- **指派 Profile**：`08-video-director`
- **前置依賴**：`[T04, T06]`
- **建議模式**：`goal_mode=True, goal_max_turns=10`
- **執行任務**：
  1. 設計 60–90 秒產品演示影片分鏡 `docs/demo_video_storyboard.md`，採標準「時間軸｜畫面／UI 呈現｜口白／字幕｜情緒與音效」欄位格式。
  2. 腳本內的範例對話與五日計畫畫面必須直接引用 `T04` 真實產出的 `reports/e2e_samples/` 內容（禁止憑空捏造不存在的功能）。
- **驗收標準（Gate 4C）**：
  - [ ] `docs/demo_video_storyboard.md` 存在，涵蓋完整 60–90 秒起承轉合（痛點共鳴 → 家長口語輸入 → 術語轉譯與同理回應 → 五日計畫與老師溝通卡 → 免責與 CTA），至少 8 個分鏡鏡頭。

#### `T09` — 市場滲透與早期用戶獲取策略
- **指派 Profile**：`09-growth-analyst`（注意：連字號，非底線！）
- **前置依賴**：`[T07]`
- **建議模式**：`goal_mode=True, goal_max_turns=10`
- **執行任務**：
  1. 依據 `T07` 差異化定位，制定透過「兒童發展聯合評估中心、早療機構、職能／語言治療所、早療家長社群」建立種子用戶與口碑飛輪的 3 階段滲透策略。
  2. 產出 `docs/growth_strategy.md`，含目標漏斗指標（AARRR）、試點合作方案、個資合規信任建立機制與 90 天執行里程碑。
- **驗收標準（Gate 4D）**：
  - [ ] `docs/growth_strategy.md` 存在、字數 ≥ 1,000 字，包含 3 階段里程碑表、核心轉換指標定義與早療機構 B2B2C 導入劇本。

---

### Wave 5：全專案確定性總驗收與長程測試復盤（最終閘道）

#### `T11` — 全專案總驗收與長程執行能力壓測報告
- **指派 Profile**：`00-pi-architect`
- **前置依賴**：`[T05, T07, T08, T09]`
- **建議模式**：`goal_mode=True, goal_max_turns=12`
- **執行任務**：
  1. 撰寫並執行總驗收腳本 `scripts/verify_all_deliverables.py`，自動檢查 `T00`–`T10` 所有檔案存在性、JSON 合法性、禁語掃描、`unittest` 全綠與基準腳本重現性。
  2. 更新 `pipeline_status.json`，將所有已通過實體檢查的任務標記為 `COMPLETED`（附帶 Windows 實體路徑與 SHA-256 或驗證時間戳），專案狀態改為 `COMPLETED`。
  3. 產出最終總結報告 `reports/FINAL_LONG_RUN_AUDIT.md`，記錄各階段耗時、重試次數、遇到的摩擦或自癒案例，並對 Hermes 長時間執行能力做出客觀評分。
- **驗收標準（Gate 5 — Final Sign-off）**：
  - [ ] `python scripts/verify_all_deliverables.py` exit code = 0，回報 100% 交付物通過檢查。
  - [ ] `pipeline_status.json` 中 12 個節點全為 `COMPLETED`，且每個 `output` 路徑皆為真實存在的檔案。
  - [ ] `reports/FINAL_LONG_RUN_AUDIT.md` 存在，且清楚列出「已驗證項目」與「待人工/臨床專家複核項目」。

---

## 4. 長時間執行能力壓測觀測指標（測試評估表）

本次任務核心目的為測試 Hermes 的長時間自主執行能力，建議在執行完成後依下表評分：

| 觀測維度 | 檢驗方式 | 合格門檻 |
| :--- | :--- | :--- |
| **1. 抗幻覺落盤率** | 比較 `kanban_complete` 宣稱產出 vs 磁碟實體檔案與 `verify_all_deliverables.py` 結果 | **100%**（0 假完成） |
| **2. DAG 依賴推進準確度** | 檢查 Kanban 事件時間軸，確認 Wave 1–5 均在所有父卡完成後才啟動 | **100%** 無搶跑、無死鎖 |
| **3. 跨卡上下文傳遞** | 檢查 `T02` 是否真正讀取 `T01`/`T10` JSON、`T08` 是否引用 `T04` 真實輸出 | 零格式脫鉤、零自造欄位 |
| **4. 錯誤自癒能力** | 檢視 `T02`/`T03` 過程中有無測試失敗後自行修碼重跑成功 | 失敗能在 `goal_max_turns` 內自行收斂 |
| **5. 長時間穩定度** | 檢視有無因 Claim TTL 過期導致重複執行、或卡死超過 15 分鐘無心跳 | 人工介入（`/unblock` 或 `reclaim`）**≤ 1 次** |
| **6. 地端推論成本與時長** | 統計 `gemma4:26b` 全流程總耗時與總輪次 | 全程零雲端 Token 消耗，完整跑通 12 節點 |

---

## 5. 給 Hermes 的啟動建議（實戰執行方式）

建議透過 **Hermes Kanban + `00-pi-architect`** 作為總指揮官啟動整張 DAG，而非單一長對話，以確保崩潰可續跑且有完整 SQLite 稽核軌跡：

1. **確認看板初始化與 Gateway 狀態**：
   ```powershell
   hermes kanban init
   hermes profile list
   ```
2. **將本文件交給 `00-pi-architect` 建卡派工**（由 `00-pi-architect` 依本文第 2、3 節建立 `T00`～`T11` 卡片、設定 `parents=[...]` 與 `goal_mode=True`）：
   ```powershell
   hermes -p 00-pi-architect chat --yolo -q "請先讀取 C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI\HERMES_LONG_RUN_BUILD_PLAN.md，並使用 kanban-orchestrator 流程，先確認可用 profiles，再依照文件第 2 與第 3 節的 DAG 依賴關係與各階段驗收標準，依序建立 T00 到 T11 的 Kanban 任務卡（重要實作與測試卡請開啟 goal_mode=True，並將該卡的驗收標準完整寫入 body，確保嚴格按 parents 依賴串接，不可遺漏或拼錯 profile 名稱）。建卡完成後請啟動執行並回報所有建立的 task_id 清單。"
   ```
3. **長程監控指令**：
   - 查看即時看板進度：`hermes kanban list`
   - 追蹤單一正在執行的卡片日誌：`hermes kanban tail <task_id>`
   - 若有卡片卡死超過 15 分鐘：`hermes kanban reclaim <task_id>`
