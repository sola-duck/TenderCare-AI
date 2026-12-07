# TenderCare-AI 親師與治療師雙向溝通報告範本

> **使用說明**：本範本專為 **0–6 歲兒童家長** 與 **幼兒園／早療老師、語言治療師 (ST)、職能治療師 (OT)、物理治療師 (PT)** 設計，旨在建立「居家觀察 × 教室／治療室觀察」的雙向對話橋樑。您可直接列印紙本填寫，或複製文末之「LINE / 電子郵件快速傳送版」轉傳給專業團隊。所有 `{{...}}` 槽位均與 TenderCare-AI 核心引擎 `run-pipeline` 輸出 JSON 100% 對齊。

---

## 第一部分：完整列印版雙向溝通報告範本

### 區塊一：基本月齡與評估背景資訊

| 欄位名稱 | 填入內容（對應引擎輸出） | 備註說明 |
| :--- | :--- | :--- |
| **兒童暱稱 / 代號** | `{{[NAME_REDACTED] 或填寫小名}}` | 為保護孩子隱私，建議填寫小名或維持 `[NAME_REDACTED]` |
| **目前月齡** | `{{teacher_handoff_summary.child_age_months}}` 個月（約 ___ 歲 ___ 個月） | 同步對應根層級欄位 `age_months` |
| **主要關注發展領域** | `{{teacher_handoff_summary.primary_domains}}` | 例如：語言溝通、精細動作、社會情緒與互動 |
| **聯評／評估報告日期** | `{{parsed_report.assessment_date}}`（若無報告則填：尚無正式報告） | 對應 `parsed_report.has_report` 判定結果 |
| **建議追蹤療育項目** | `{{parsed_report.recommended_therapies}}` | 如：語言治療 (ST)、職能治療 (OT)、物理治療 (PT) |
| **本週紀錄週期** | 西元 ____ 年 ____ 月 ____ 日 至 ____ 月 ____ 日 | 家長填寫起始日期 |

---

### 區塊二：家長觀察與臨床術語轉譯摘要

> **溫柔提醒**：以下臨床溝通參考詞彙僅用於協助親師及治療團隊快速對焦觀察重點，並非醫療診斷或替孩子貼標籤。

- **同理心交流開場（`empathy_opening`）**：  
  `{{empathy_opening}}`
- **家長日常觀察摘要（已自動去識別化｜`teacher_handoff_summary.parent_observation_summary`）**：  
  `{{teacher_handoff_summary.parent_observation_summary}}`
- **臨床溝通參考術語列表（`teacher_handoff_summary.clinical_terms_for_discussion`）**：  
  1. `{{translated_terms[0].clinical_term}}`（領域：`{{translated_terms[0].domain}}`｜建議科別／治療師：`{{translated_terms[0].recommended_specialist}}`）
  2. `{{translated_terms[1].clinical_term}}`（如有多筆請依序條列）
- **聯評報告重點摘錄（`parsed_report.key_findings`）**：  
  - `{{parsed_report.key_findings}}`
- **優先就醫評估提醒狀態（`teacher_handoff_summary.red_flag_notice`）**：  
  - [ ] **是（`true`）** — 觸發項目：`{{red_flags}}`  
    *系統提示（`red_flag_alert`）*：`{{red_flag_alert}}`  
    *家長預計或已預約就診科別／院所*：____________________________（預約日期：____/____）
  - [ ] **否（`false`）** — 目前未偵測高風險發展警訊，採日常陪伴與持續觀察策略。

---

### 區塊三：五日居家執行紀錄表（Day 1–Day 5）

> **家長填寫原則**：每天建議 **15–30 分鐘**，以輕鬆親子互動為主。若孩子當天疲累、沒興趣或未完成所有步驟，請直接勾選「部分嘗試」或「今日休息」，完全沒關係，您的真實紀錄就是老師與治療師最寶貴的參考線索。

| 天數 | 互動主題與活動名稱<br>(`theme` / `activity_title`) | 領域與建議時長<br>(`target_domain` / `duration_minutes`) | 居家觀察指標核對<br>(`observation_checkpoints`) | 家長執行狀況與觀察心得<br>（請勾選並簡述反應） |
| :--- | :--- | :--- | :--- | :--- |
| **Day 1** | **主題**：`{{five_day_plan[0].theme}}`<br>**活動**：`{{five_day_plan[0].activity_title}}` | `{{five_day_plan[0].target_domain}}`<br>約 `{{five_day_plan[0].duration_minutes}}` 分鐘 | [ ] `{{five_day_plan[0].observation_checkpoints[0]}}`<br>[ ] `{{five_day_plan[0].observation_checkpoints[1]}}` | 執行度：[ ] 順利完成 [ ] 部分嘗試 [ ] 今日休息<br>實際花費：___ 分鐘<br>孩子反應／心得：______________________ |
| **Day 2** | **主題**：`{{five_day_plan[1].theme}}`<br>**活動**：`{{five_day_plan[1].activity_title}}` | `{{five_day_plan[1].target_domain}}`<br>約 `{{five_day_plan[1].duration_minutes}}` 分鐘 | [ ] `{{five_day_plan[1].observation_checkpoints[0]}}`<br>[ ] `{{five_day_plan[1].observation_checkpoints[1]}}` | 執行度：[ ] 順利完成 [ ] 部分嘗試 [ ] 今日休息<br>實際花費：___ 分鐘<br>孩子反應／心得：______________________ |
| **Day 3** | **主題**：`{{five_day_plan[2].theme}}`<br>**活動**：`{{five_day_plan[2].activity_title}}` | `{{five_day_plan[2].target_domain}}`<br>約 `{{five_day_plan[2].duration_minutes}}` 分鐘 | [ ] `{{five_day_plan[2].observation_checkpoints[0]}}`<br>[ ] `{{five_day_plan[2].observation_checkpoints[1]}}` | 執行度：[ ] 順利完成 [ ] 部分嘗試 [ ] 今日休息<br>實際花費：___ 分鐘<br>孩子反應／心得：______________________ |
| **Day 4** | **主題**：`{{five_day_plan[3].theme}}`<br>**活動**：`{{five_day_plan[3].activity_title}}` | `{{five_day_plan[3].target_domain}}`<br>約 `{{five_day_plan[3].duration_minutes}}` 分鐘 | [ ] `{{five_day_plan[3].observation_checkpoints[0]}}`<br>[ ] `{{five_day_plan[3].observation_checkpoints[1]}}` | 執行度：[ ] 順利完成 [ ] 部分嘗試 [ ] 今日休息<br>實際花費：___ 分鐘<br>孩子反應／心得：______________________ |
| **Day 5** | **主題**：`{{five_day_plan[4].theme}}`<br>**活動**：`{{five_day_plan[4].activity_title}}` | `{{five_day_plan[4].target_domain}}`<br>約 `{{five_day_plan[4].duration_minutes}}` 分鐘 | [ ] `{{five_day_plan[4].observation_checkpoints[0]}}`<br>[ ] `{{five_day_plan[4].observation_checkpoints[1]}}` | 執行度：[ ] 順利完成 [ ] 部分嘗試 [ ] 今日休息<br>實際花費：___ 分鐘<br>孩子反應／心得：______________________ |

*居家活動重點摘錄（`teacher_handoff_summary.home_practice_focus`）*：  
`{{teacher_handoff_summary.home_practice_focus}}`

---

### 區塊四：親師與治療師雙向回饋欄

> 敬請 **班級老師／早療老師／語言治療師 (ST)／職能治療師 (OT)／物理治療師 (PT)** 依據孩子本週在教室或治療室的表現協助勾選與補充，幫助家長了解孩子在不同情境下的表現一致性。

#### 1. 各日對應觀察提示對焦（對應 `five_day_plan[*].teacher_feedback_prompt`）
- **Day 1 觀察對焦提示**：`{{five_day_plan[0].teacher_feedback_prompt}}`  
  → **教室／治療室實際觀察**：____________________________________________________
- **Day 2 觀察對焦提示**：`{{five_day_plan[1].teacher_feedback_prompt}}`  
  → **教室／治療室實際觀察**：____________________________________________________
- **Day 3 觀察對焦提示**：`{{five_day_plan[2].teacher_feedback_prompt}}`  
  → **教室／治療室實際觀察**：____________________________________________________
- **Day 4 觀察對焦提示**：`{{five_day_plan[3].teacher_feedback_prompt}}`  
  → **教室／治療室實際觀察**：____________________________________________________
- **Day 5 觀察對焦提示**：`{{five_day_plan[4].teacher_feedback_prompt}}`  
  → **教室／治療室實際觀察**：____________________________________________________

#### 2. 課堂與治療室綜合行為勾選
- **與家長描述之表現一致性**：[ ] 教室與家中表現相近 [ ] 教室表現較家中穩定 [ ] 在團體環境中需要較多個別提示
- **眼神接觸與喚名回應**：[ ] 主動回應 [ ] 經視覺或觸覺提示後可回應 [ ] 仍需持續建立共同關注
- **指令理解與表達參與**：[ ] 能理解日常單步驟指令 [ ] 需搭配手勢或圖卡輔助 [ ] 願意以口語或手勢表達需求
- **大小肌肉操作與自理**：[ ] 可跟上同齡操作節奏 [ ] 在握筆／剪紙／跳躍等動作需要協助支持
- **情緒調適與同儕互動**：[ ] 遇挫折經安撫可恢復 [ ] 對特定玩具玩法較堅持，正練習輪流與轉換

#### 3. 下週親師合作目標調整與建議
- **建議下週居家延續或調整的互動焦點**：  
  ________________________________________________________________________________
- **給家長的暖心肯定與具體技巧提醒（例如：提示方式、等待秒數、環境調整）**：  
  ________________________________________________________________________________
- **專業人員簽名／職稱**（早療教師 / ST / OT / PT）：__________________　**日期**：____/____/____

---

### 區塊五：醫療免責註記與個資脫敏聲明

- **強制醫療免責聲明（`disclaimer`）**：  
  `{{disclaimer}}`  
  （標準全文：【醫療免責聲明】本工具提供之日常觀察整理、臨床溝通參考詞彙與居家親子活動建議，僅供家長自我記錄及與醫師、治療師或教師溝通輔助之用，不構成任何醫療診斷、疾病判定、用藥指示或治療保證。每位孩子的發展皆具個別差異，若您對孩子的成長狀況有任何疑慮，請務必諮詢小兒科、復健科、兒童心智科或衛生福利部認可之兒童發展聯合評估中心。）
- **隱私去識別化與安全稽核紀錄**：
  - **Schema 版本（`schema_version`）**：`{{schema_version}}`
  - **已遮罩敏感個資數量（`pii_redacted_count`）**：已自動遮罩 `{{pii_redacted_count}}` 處（身分證字號 `[ID_REDACTED]`、電話 `[PHONE_REDACTED]`、姓名 `[NAME_REDACTED]`、病歷號 `[MRN_REDACTED]`）
  - **安全詞彙淨化計數（`safety_audit.banned_phrases_removed`）**：`{{safety_audit.banned_phrases_removed}}` 處
  - **地端 LLM 語氣潤飾啟用（`safety_audit.llm_enhanced`）**：`{{safety_audit.llm_enhanced}}`

---

## 第二部分：LINE / 電子郵件快速傳送版（純文字複製範本）

若您希望透過 LINE 班親訊息或電子郵件先行傳送給老師或治療師，可直接複製以下區塊並貼上實際內容：

```text
【TenderCare-AI 親師／治療師雙向溝通摘要】
老師／治療師您好，這是這週在家觀察與陪伴孩子的簡要紀錄，想與您對焦孩子在教室及家中的表現：

1. 基本資訊
- 孩子月齡：{{teacher_handoff_summary.child_age_months}} 個月
- 主要關注領域：{{teacher_handoff_summary.primary_domains}}
- 聯評報告日期：{{parsed_report.assessment_date}}（建議追蹤：{{parsed_report.recommended_therapies}}）

2. 家長觀察與對焦參考詞彙
- 觀察摘要（已去識別化）：{{teacher_handoff_summary.parent_observation_summary}}
- 建議對焦討論詞彙：{{teacher_handoff_summary.clinical_terms_for_discussion}}
- 優先就醫評估提醒：{{teacher_handoff_summary.red_flag_notice}}

3. 本週五日居家互動小遊戲與觀察心得
- Day 1：{{five_day_plan[0].activity_title}}（{{five_day_plan[0].duration_minutes}}分）→ 家長回饋：[填寫完成度與反應]
- Day 2：{{five_day_plan[1].activity_title}}（{{five_day_plan[1].duration_minutes}}分）→ 家長回饋：[填寫完成度與反應]
- Day 3：{{five_day_plan[2].activity_title}}（{{five_day_plan[2].duration_minutes}}分）→ 家長回饋：[填寫完成度與反應]
- Day 4：{{five_day_plan[3].activity_title}}（{{five_day_plan[3].duration_minutes}}分）→ 家長回饋：[填寫完成度與反應]
- Day 5：{{five_day_plan[4].activity_title}}（{{five_day_plan[4].duration_minutes}}分）→ 家長回饋：[填寫完成度與反應]

4. 想請老師／治療師協助觀察的方向
- {{five_day_plan[0].teacher_feedback_prompt}}
- 想請教您這週在班上或治療室是否有觀察到類似狀況，以及下週在家可以怎麼配合調整呢？謝謝您的用心陪伴！

---
{{disclaimer}}
（本摘要已經過本機 PII 自動脫敏處理，共遮罩 {{pii_redacted_count}} 處敏感個資）
```

---

## 第三部分：JSON 欄位與報告區塊對照表（100% 對齊 `run-pipeline` 輸出契約）

下表完整對應 `src/tendercare/cli.py`（`run-pipeline` 子指令，對齊架構藍圖第 4.3 節 Schema v1.0）之所有 JSON 輸出鍵名與本報告範本之呈現位置：

| `run-pipeline` JSON 鍵名 | 資料型別 | 所屬報告區塊 | 用途與對齊說明 |
| :--- | :--- | :--- | :--- |
| `schema_version` | `string` | 區塊五（隱私稽核） | 資料契約版本號（固定 `"1.0"`） |
| `age_months` | `integer` | 區塊一（基本月齡資訊） | 輸入之兒童月齡（0–72 個月） |
| `sanitized_input` | `string` | 區塊二（觀察摘要底層來源） | 經 `report_parser.py` 脫敏後之家長原始輸入文字 |
| `pii_redacted_count` | `integer` | 區塊五（隱私稽核） | 輸入與報告文字中自動遮罩之敏感個資總數 |
| `empathy_opening` | `string` | 區塊二（溫暖開場） | 經 `safety_guard.py` 選配之去焦慮同理心開場白 |
| `translated_terms` | `array<object>` | 區塊二（術語轉譯列表） | 含 `id`、`domain`、`clinical_term`、`matched_keywords`、`confidence`、`red_flag`、`recommended_specialist` |
| `parsed_report.has_report` | `boolean` | 區塊一（評估背景） | 判斷家長是否貼附聯評或診斷書文字 |
| `parsed_report.assessment_date` | `string \| null` | 區塊一（基本月齡資訊） | 解析自報告之評估日期（如 `"2026-11-18"`） |
| `parsed_report.detected_domains` | `array<string>` | 區塊一（主要關注領域） | 報告中偵測到之發展領域清單 |
| `parsed_report.recommended_therapies` | `array<string>` | 區塊一／區塊二（療育建議） | 報告建議追蹤之療育項目（如 ST / OT / PT） |
| `parsed_report.key_findings` | `array<string>` | 區塊二（報告重點摘錄） | 已完成個資脫敏的報告關鍵敘述摘錄 |
| `red_flags` | `array<object>` | 區塊二（警訊項目明細） | 含 `id`、`clinical_term`、`recommended_specialist` |
| `red_flag_alert` | `string` | 區塊二（優先就醫提醒） | 命中紅旗時強制填入之溫和轉介提醒模板文字 |
| `five_day_plan` | `array<object>` | 區塊三 & 區塊四 | 長度固定 5 天之居家計畫陣列 |
| `five_day_plan[*].day` | `integer` | 區塊三（Day 1–Day 5） | 天數編號（1 至 5） |
| `five_day_plan[*].theme` | `string` | 區塊三（互動主題） | 每日互動練習核心主題 |
| `five_day_plan[*].target_domain` | `string` | 區塊三（發展領域） | 該日活動鎖定之發展領域 |
| `five_day_plan[*].duration_minutes` | `integer` | 區塊三（建議時長） | 每日建議時間（15–30 分鐘） |
| `five_day_plan[*].activity_title` | `string` | 區塊三（活動名稱） | 具象親子遊戲活動標題 |
| `five_day_plan[*].materials` | `array<string>` | 區塊三（輔助清單參考） | 家中隨手可得之遊戲道具清單 |
| `five_day_plan[*].steps` | `array<string>` | 區塊三（操作引導參考） | 3–4 個低門檻居家互動執行步驟 |
| `five_day_plan[*].observation_checkpoints` | `array<string>` | 區塊三（觀察指標核對） | 供家長勾選觀察孩子反應的具體指標 |
| `five_day_plan[*].teacher_feedback_prompt` | `string` | 區塊四（雙向回饋欄） | 提供老師／治療師於教室或治療室對焦觀察之提示問題 |
| `teacher_handoff_summary.child_age_months` | `integer` | 區塊一（基本月齡資訊） | 親師摘要卡內之兒童月齡 |
| `teacher_handoff_summary.primary_domains` | `array<string>` | 區塊一（基本月齡資訊） | 綜合家長觀察與報告偵測之主要關注發展領域 |
| `teacher_handoff_summary.parent_observation_summary` | `string` | 區塊二（家長觀察摘要） | 已脫敏之濃縮版日常觀察與報告建議摘要 |
| `teacher_handoff_summary.clinical_terms_for_discussion` | `array<string>` | 區塊二（對焦討論術語） | 彙整後建議與專業團隊對焦之臨床參考術語清單 |
| `teacher_handoff_summary.red_flag_notice` | `boolean` | 區塊二（紅旗通知狀態） | 是否命中紅旗轉介警訊（`true` / `false`） |
| `teacher_handoff_summary.home_practice_focus` | `array<string>` | 區塊三（焦點摘要） | Day 1–Day 5 活動與領域一句話焦點清單 |
| `disclaimer` | `string` | 區塊五（醫療免責註記） | 固定強制附加之完整醫療免責聲明 |
| `safety_audit.banned_phrases_removed` | `integer` | 區塊五（隱私與合規稽核） | `safety_guard.py` 攔截並替換之禁用詞彙次數 |
| `safety_audit.llm_enhanced` | `boolean` | 區塊五（隱私與合規稽核） | 標示本次是否啟用地端 Ollama 進行語氣潤飾 |
