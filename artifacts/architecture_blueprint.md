# TenderCare-AI 系統架構藍圖（Architecture Blueprint）

- **版本**：v1.0（Wave 0 定錨版）
- **作者**：`00_PI_Architect`（Hydra-OS 總調度長）
- **專案目錄**：`C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI`
- **目標受眾**：0–6 歲發展遲緩／疑似遲緩兒童之家長、早期療育老師與治療師（ST/OT/PT）

---

## 1. 系統定位與核心設計原則

**TenderCare-AI** 是一個以 **Hermes Agent Skill** 為載體、以 **確定性 Python 引擎（可離線運作，並支援選配地端 Ollama `gemma4:26b` 潤飾）** 為核心的早療輔助機器人系統。

### 四大核心設計原則
1. **零醫療診斷越界（Non-Diagnostic Boundary）**：系統僅協助「家長日常觀察轉譯為臨床溝通參考詞彙」、「整理聯評報告重點」與「生成居家親子互動五日練習建議」，絕不給予任何醫療診斷或確診結論。
2. **紅旗警訊 100% 召回（Red-Flag Safety First）**：凡偵測到高風險發展警訊（如 18 個月無口語且無眼神接觸、技能明顯倒退、對呼喚完全無反應等），強制觸發就醫轉介提醒（建議小兒神經科、復健科或兒童心智科聯合評估）。
3. **隱私優先與 PII 自動脫敏（Privacy by Design）**：在解析家長貼上的診斷書／聯評報告文字時，於記憶體與輸出階段自動遮蔽兒童姓名、身分證字號、病歷號、電話號碼與住址，不留存未脫敏個資。
4. **確定性核心 + 可選地端 AI 潤飾（Deterministic Core + Local LLM Optional）**：所有結構化邏輯（詞庫匹配、紅旗偵測、PII 遮蔽、五日計畫生成、禁語過濾）均以純 Python 標準庫實作，確保零雲端成本、100% 可重現與離線可用；選配 `--use-llm` 串接地端 `192.168.1.57:11434` (`gemma4:26b`) 潤飾語氣，連線失敗時自動無縫降級。

---

## 2. 系統端到端資料流（End-to-End Data Flow）

```mermaid
flowchart LR
    U["家長輸入<br/>(口語描述 / 聯評報告文字 / 兒童月齡)"] --> PII["1. PII 脫敏與輸入正規化<br/>(report_parser.py)"]
    PII --> TRANS["2. 家長口語症狀轉譯器<br/>(symptom_translator.py)<br/>← artifacts/medical_terms_map.json"]
    PII --> PARSE["3. 診斷書/聯評解析器<br/>(report_parser.py)"]
    TRANS --> PLAN["4. 五日居家早療計畫生成器<br/>(plan_generator.py)"]
    PARSE --> PLAN
    PLAN --> GUARD["5. 同理心與合規安全過濾器<br/>(safety_guard.py)<br/>← src/tendercare/prompts/empathy_rules.json"]
    GUARD --> OUT["6. 結構化 JSON + 親師溝通卡<br/>(cli.py / Hermes Skill)"]
```

---

## 3. 標準目錄結構（Project Layout）

```text
TenderCare-AI/
├── HERMES_LONG_RUN_BUILD_PLAN.md      # 建置流程與確定性驗收標準
├── pipeline_status.json               # 專案任務進度追蹤 (SSOT)
├── artifacts/
│   ├── architecture_blueprint.md      # 本系統架構藍圖 (T00)
│   ├── medical_terms_map.md           # 0-6歲發展遲緩口語↔臨床術語對照表 (T01)
│   ├── medical_terms_map.json         # 機器可讀臨床術語對照庫 (T01)
│   └── tone_and_safety_guidelines.md  # 同理心溝通與安全規範 (T10)
├── src/
│   └── tendercare/
│       ├── __init__.py
│       ├── prompts/
│       │   └── empathy_rules.json     # 禁語黑名單、同理開場、免責與紅旗模板 (T10)
│       ├── symptom_translator.py      # 家長口語症狀轉譯器 (T02)
│       ├── report_parser.py           # 聯評報告解析與 PII 脫敏器 (T02)
│       ├── plan_generator.py          # 五日居家早療計畫生成器 (T02)
│       ├── safety_guard.py            # 同理心潤飾、禁語攔截與免責附加 (T02)
│       └── cli.py                     # CLI 主入口 (T02)
├── tests/
│   ├── fixtures/parent_cases.json     # >= 30 筆口語 + 5 份報告 + 5 筆邊界語料 (T03)
│   ├── test_tendercare_engine.py      # 單元測試與壓力測試套件 (T03)
│   └── test_hermes_skill_e2e.py       # Hermes Skill 端到端測試 (T04)
├── skill/
│   └── tendercare-bot/
│       ├── SKILL.md                   # Hermes 機器人 Skill 規格 (T04)
│       └── scripts/run_tendercare.py  # Skill 封裝呼叫腳本 (T04)
├── benchmarks/
│   └── evaluate_plans.py              # 臨床可行性量化評估腳本 (T06)
├── docs/
│   ├── parent_user_guide.md           # 家長使用手冊 (T05)
│   ├── teacher_therapist_handoff_template.md # 親師/治療師溝通範本 (T05)
│   ├── market_positioning.md          # 競品分析與差異化定位 (T07)
│   ├── demo_video_storyboard.md       # 60-90 秒演示雙欄分鏡 (T08)
│   └── growth_strategy.md             # 市場滲透與成長策略 (T09)
├── scripts/
│   └── verify_all_deliverables.py     # Wave 5 全專案確定性總驗收腳本 (T11)
└── reports/
    ├── test_verification_report.json  # T03 壓測數據
    ├── test_verification_summary.md   # T03 壓測摘要
    ├── skill_integration_report.md    # T04 Skill 整合報告
    ├── e2e_samples/                   # T04 三組真實 E2E 輸出樣本
    ├── benchmark_metrics.json         # T06 基準量化數據
    ├── clinical_benchmark_report.md   # T06 基準分析報告
    └── FINAL_LONG_RUN_AUDIT.md        # T11 最終總驗收與復盤報告
```

---

## 4. 核心資料契約（JSON Schema Contract）

所有下游模組（`T02`、`T03`、`T04`、`T05`、`T06`）必須嚴格遵守以下資料契約：

### 4.1 臨床術語知識庫條目（`artifacts/medical_terms_map.json`）
```json
{
  "version": "1.0",
  "domains": ["語言溝通", "粗大動作", "精細動作", "認知學習", "社會情緒與互動"],
  "entries": [
    {
      "id": "LANG-001",
      "domain": "語言溝通",
      "age_range_months": [18, 36],
      "parent_colloquial_examples": ["兩歲還不太會講話", "只會發出單音不會叫爸爸媽媽"],
      "keywords": ["不會講話", "不太會講話", "不說話", "只會單音", "語言慢", "詞彙少"],
      "clinical_term": "表達性語言發展遲緩 (Expressive Language Delay)",
      "clinical_description": "口語詞彙量或語句組合能力顯著低於同齡發展常模。",
      "red_flag": true,
      "recommended_specialist": ["復健科", "語言治療師 (ST)"]
    }
  ]
}
```

### 4.2 同理心與安全規則庫（`src/tendercare/prompts/empathy_rules.json`）
```json
{
  "version": "1.0",
  "banned_phrases": ["確診", "你的孩子有自閉症", "一定是遲緩", "太晚了"],
  "replacement_map": {
    "確診": "建議由專業醫師進一步評估",
    "太晚了": "現在開始觀察與陪伴就是最好的起點"
  },
  "empathy_openers": [
    "謝謝您細心記錄孩子的日常表現，願意主動了解與陪伴，對孩子來說就是最重要的支持。"
  ],
  "disclaimer_text": "【醫療免責聲明】本工具提供之術語整理與居家活動建議僅供家長日常觀察記錄及親師溝通參考，不構成任何醫療診斷或治療處方。若對孩子發展有疑慮，請務必諮詢小兒科、復健科或兒童發展聯合評估中心。",
  "red_flag_referral_template": "【優先就醫評估提醒】您描述的觀察中包含需優先關注的發展警訊（{red_flag_terms}），建議儘早預約「{specialists}」或兒童發展聯合評估中心進行專業評估，把握早療黃金期。"
}
```

### 4.3 `run-pipeline` 統一輸出契約（`src/tendercare/cli.py`）
```json
{
  "schema_version": "1.0",
  "age_months": 30,
  "sanitized_input": "脫敏後的家長輸入文字",
  "pii_redacted_count": 0,
  "empathy_opening": "同理心開場白",
  "translated_terms": [
    {
      "id": "LANG-001",
      "domain": "語言溝通",
      "clinical_term": "表達性語言發展遲緩 (Expressive Language Delay)",
      "matched_keywords": ["不太會講話"],
      "confidence": 0.88,
      "red_flag": true,
      "recommended_specialist": ["復健科", "語言治療師 (ST)"]
    }
  ],
  "parsed_report": {
    "has_report": false,
    "assessment_date": null,
    "detected_domains": [],
    "recommended_therapies": [],
    "key_findings": []
  },
  "red_flags": [
    {
      "id": "SOC-001",
      "clinical_term": "共同注意力缺損與社會互動警訊",
      "recommended_specialist": ["兒童心智科", "小兒神經科"]
    }
  ],
  "red_flag_alert": "【優先就醫評估提醒】...",
  "five_day_plan": [
    {
      "day": 1,
      "theme": "眼神接觸與命名互動",
      "target_domain": "語言溝通",
      "duration_minutes": 15,
      "activity_title": "鏡子裡的微笑與指認遊戲",
      "materials": ["家中鏡子", "孩子喜歡的繪本或玩具"],
      "steps": ["步驟1...", "步驟2...", "步驟3..."],
      "observation_checkpoints": ["孩子是否願意看鏡中的眼神", "是否發出模仿音"],
      "teacher_feedback_prompt": "請老師協助觀察孩子在課堂上對點名與視覺提示的反應。"
    }
  ],
  "teacher_handoff_summary": {
    "child_age_months": 30,
    "primary_domains": ["語言溝通", "社會情緒與互動"],
    "parent_observation_summary": "...",
    "clinical_terms_for_discussion": ["..."],
    "red_flag_notice": true,
    "home_practice_focus": ["Day 1: ...", "Day 2: ..."]
  },
  "disclaimer": "【醫療免責聲明】...",
  "safety_audit": {
    "banned_phrases_removed": 0,
    "llm_enhanced": false
  }
}
```

---

## 5. 隱私脫敏與醫療合規邊界

1. **PII 脫敏規則**：`report_parser.py` 必須於任何分析與輸出前，對以下模式進行不可逆遮罩：
   - 台灣身分證字號（`[A-Z][12]\d{8}`）→ `[ID_REDACTED]`
   - 手機／市話號碼（`09\d{2}-?\d{3}-?\d{3}`、`0\d-?\d{7,8}`）→ `[PHONE_REDACTED]`
   - 明確標註之姓名／病歷號（如 `姓名：王小明`、`病歷號：123456`）→ `姓名：[NAME_REDACTED]`、`病歷號：[MRN_REDACTED]`
2. **安全過濾防線**：`safety_guard.py` 於最終組裝輸出前，必須掃描所有文字欄位，若出現 `empathy_rules.json` 中任一 `banned_phrases`，立即以安全詞彙替換並記錄 `banned_phrases_removed`，確保最終輸出 **0 禁語洩漏**。
3. **紅旗不漏接**：只要 `translated_terms` 或 `parsed_report` 命中任一 `red_flag == true`，即強制填入 `red_flag_alert` 並於 `teacher_handoff_summary.red_flag_notice` 設為 `true`。
