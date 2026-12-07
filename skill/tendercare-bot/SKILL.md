---
name: tendercare-bot
description: 0–6 歲早期療育家長輔助與親師溝通通用 AI Skill（支援 Antigravity、Claude Code、Codex、Hermes Agent 與純 Python CLI）。將台灣家長日常觀察口語與聯評報告（自動 PII 脫敏）轉譯為臨床溝通參考詞彙、紅旗轉介提醒、Day 1–Day 5 五日居家親子互動計畫、親師溝通摘要卡與早療本地 RAG 知識庫檢索，嚴格遵守零醫療診斷與禁語過濾規範。
---

# TenderCare-AI 早療親子支持與親師溝通技能 (`tendercare-bot`)

本技能將 **TenderCare-AI** 確定性早療支持引擎與離線 RAG 知識庫封裝為標準跨平台 AI Agent Skill，適用於 **Antigravity、Claude Code、OpenAI Codex、Hermes Agent** 或任何支援 `SKILL.md` / CLI 工具呼叫的 AI 助理，協助 0–6 歲（0–72 個月）孩童的家長、主要照顧者與早療教師／治療師完成觀察整理與雙向溝通。

---

## 1. 觸發條件 (When to Trigger)

當使用者或家長在對話中出現以下任一情境時，立即啟用 `tendercare-bot`：
1. **日常發展觀察描述**：描述 0–6 歲孩子在語言溝通、粗大動作、精細動作、認知學習或社交互動上的表現或疑問（例如：「兩歲半不太會講話、叫名字常沒反應」、「四歲拿湯匙一直掉、不會握筆」）。
2. **貼上聯評報告／診斷書／聯絡簿文字**：提供醫院綜合發展評估報告書、治療建議或幼兒園觀察筆記，希望整理成白話重點與居家練習方向。
3. **育兒焦慮與日常陪伴詢問**：對孩子發展節奏感到擔心，想了解適齡居家互動遊戲，或詢問某行為是否需要進一步評估。
4. **產生親師／就醫溝通卡**：需要將觀察整理為可直接轉傳給幼兒園老師、語言治療師 (ST)、職能治療師 (OT)、物理治療師 (PT) 或小兒科／復健科／兒童心智科醫師的摘要卡。

---

## 2. 單行安全 CLI 呼叫規範 (Safe Single-Line CLI Protocol)

### 安全呼叫鐵則
- **嚴禁**在命令列使用 `;`、`&&`、`|`、`$env:...` 或 `$(...)` 串接多條指令。
- **一律**使用單一 `python` 執行檔開頭，搭配本技能腳本的字面絕對路徑；腳本會自動將專案根目錄加入 `sys.path`，**可從任何工作目錄（`cwd`）直接執行**。
- **離線確定性優先**：預設不連接外部雲端，純 Python 標準庫本機完成脫敏、轉譯與計畫生成；僅在顯式加上 `--use-llm` 時才嘗試連線區域網路地端 Ollama，且失敗時自動降級回離線模式。

### 常用指令範本（於專案根目錄執行，或設定 `TENDERCARE_PROJECT_ROOT` 環境變數）

1. **對話回覆模式（預設推薦，直接輸出完整 Markdown 親師回覆）**
```bash
python skill/tendercare-bot/scripts/run_tendercare.py --age-months 30 --text "小孩兩歲半還不太會講話，叫他名字常常沒反應，只喜歡一直轉輪子" --format markdown
```

2. **含聯評報告文字＋同步儲存 JSON 與 Markdown 檔案**
```bash
python skill/tendercare-bot/scripts/run_tendercare.py --age-months 48 --text "孩子四歲拿湯匙一直掉，不會握筆" --report-text "評估日期：2026年11月18日 建議職能治療 (OT) 與語言治療 (ST)" --format both --output-json out.json --output-md out.md
```

3. **純 JSON 契約輸出（供自動化管線或下游系統串接）**
```bash
python skill/tendercare-bot/scripts/run_tendercare.py --age-months 24 --text "寶寶兩歲很愛問為什麼，有時會搶玩具" --format json
```

4. **本地早療知識庫 RAG 建置與檢索（離線零依賴）**
```bash
# 首次建立本地 SQLite RAG 索引（約 1 秒）
python skill/tendercare-bot/scripts/rag_retriever.py build

# 查詢臨床術語、紅旗警訊、家長手冊與就醫資源
python skill/tendercare-bot/scripts/rag_retriever.py query --query "兩歲半不會講話叫名字沒反應的紅旗警訊與就醫科別" --top-k 5 --format markdown
```

### 支援參數說明
| 參數 | 必填 | 說明 |
| :--- | :--- | :--- |
| `--age-months` | 是 | 兒童月齡（整數 `0–72`） |
| `--text` | 否 | 家長日常口語觀察文字 |
| `--report-text` | 否 | 貼上之聯評報告或診斷書文字（系統自動脫敏） |
| `--report-file` | 否 | UTF-8 純文字報告檔案路徑 |
| `--format` | 否 | `markdown`（預設）、`json` 或 `both` |
| `--output-json` | 否 | 選填：將完整 JSON 契約寫入指定路徑 |
| `--output-md` | 否 | 選填：將完整 Markdown 回覆寫入指定路徑 |
| `--use-llm` | 否 | 選配：啟用地端 Ollama 語氣潤飾（預設關閉，失敗自動降級） |

---

## 3. 親師溝通卡與 Markdown 回覆輸出格式

當 `--format markdown`（或 `both`）執行時，腳本輸出專為早療家長與老師設計的結構化回覆，包含以下區塊：

1. **基本資訊與隱私提示**：孩子月齡換算（如 `30 個月（約 2 歲 6 個月）`）及自動完成脫敏之個資數量。
2. **溫暖開場與同理支持**：先肯定家長敏銳覺察與日常陪伴，不指責、不製造恐慌。
3. **發展訊號與轉介／觀察提醒**：
   - 若命中高風險紅旗（`red_flags` 非空）：顯示 `【優先就醫評估提醒】`、明確點出關鍵訊號與建議評估科別，並附上「就醫前準備三件事」（拍攝 1–2 分鐘日常短片、攜帶親師溝通摘要卡、記錄時間軸）。
   - 若未命中紅旗：顯示 `【日常陪伴與持續觀察建議】`，給予正向支持與持續追蹤建議。
4. **家長口語觀察 ↔ 臨床參考術語整理表**：說明術語僅作醫病／親師溝通對焦之用，逐項列出發展領域、口語線索、臨床參考術語、建議評估科別／治療師及優先關注狀態。
5. **聯評／診斷報告重點摘要**（若提供報告）：顯示評估日期、偵測領域、建議追蹤療育項目（ST/OT/PT）及已脫敏之重點摘錄。
6. **Day 1–Day 5 五日居家親子互動計畫表**：總覽表 + 每日具體活動卡片（主題、目標領域、15–30 分鐘時長、家中易得道具、3 步驟以上玩法、觀察指標與給老師／治療師的回饋提示）。
7. **親師溝通摘要卡（Teacher Handoff Summary Card）**：可直接複製轉傳給幼兒園老師或治療師的區塊，完整對應 JSON `teacher_handoff_summary` 欄位：
   ```markdown
   > - **兒童月齡**：<child_age_months> 個月
   > - **主要關注領域**：<primary_domains>
   > - **紅旗優先轉介提醒**：<red_flag_notice>
   > - **觀察摘要（已脫敏）**：<parent_observation_summary>
   > - **建議對焦討論術語**：<clinical_terms_for_discussion>
   > - **本週居家互動焦點**：Day 1 ~ Day 5 重點清單
   ```
8. **醫療免責聲明與隱私稽核**：強制附加完整 `disclaimer` 與處理模式／PII 遮罩／禁語淨化紀錄。

---

## 4. 醫療合規與隱私保護鐵則 (Non-Negotiable Safety Rules)

1. **零醫療診斷與零用藥建議**：本工具定位為「日常觀察整理與親師溝通輔助工具」，**嚴禁**做出疾病判定、用藥指導或療效保證；所有臨床詞彙均明確標示為溝通參考方向。
2. **紅旗警訊必觸發轉介**：只要輸入或報告中命中任一 `red_flag: true` 條目（例如：叫名字無反應、重複刻板轉輪子、發展技能倒退、明顯肌張力異常等），系統強制輸出 `【優先就醫評估提醒】` 並將 `red_flag_notice` 設為 `true`，建議預約小兒神經科、復健科、兒童心智科或兒童發展聯合評估中心。
3. **22 項禁語黑名單零洩漏**：輸出前必經 `src/tendercare/safety_guard.py` 與 `prompts/empathy_rules.json` 雙層掃描替換，確保「確診」、「你的孩子有自閉症」、「自閉症確診」、「一定是遲緩」、「太晚了」、「沒救了」、「家長疏忽」、「你沒教好」、「智商低」、「笨」、「白癡」、「不正常」、「病童」、「殘障」、「開藥」、「處方」、「保證治癒」、「一定會好」、「放棄」、「腦部受損」、「天生缺陷」、「不用看醫生」**100% 攔截與溫暖改寫，絕不對外洩漏**。
4. **個資不可逆脫敏（Privacy by Design）**：`src/tendercare/report_parser.py` 於任何分析前先以正規表達式不可逆遮罩台灣身分證字號（`[ID_REDACTED]`）、手機／市話（`[PHONE_REDACTED]`）、明確標註姓名（`姓名：[NAME_REDACTED]`）、病歷號（`病歷號：[MRN_REDACTED]`）與地址（`住址：[ADDRESS_REDACTED]`），且絕不上傳未脫敏兒童個資至外部雲端。
5. **保持腳本輸出完整**：`11-hermes-bot` 轉述腳本結果給家長時，**禁止刪除或縮略**醫療免責聲明與紅旗轉介提醒，亦不得自行增添診斷性用語。
