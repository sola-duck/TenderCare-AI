# TenderCare-AI Hermes Skill 封裝與 `11-hermes-bot` 整合驗證報告

- **任務編號**：Wave 3 / `T04`（`04-skill-operator`）
- **專案根目錄**：`C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI`
- **Skill 名稱**：`tendercare-bot`
- **核心檔案**：
  - `skill/tendercare-bot/SKILL.md`
  - `skill/tendercare-bot/scripts/run_tendercare.py`
  - `tests/test_hermes_skill_e2e.py`
  - `reports/e2e_samples/`（3 組實測 JSON 與 Markdown 存證）

---

## 1. Skill 封裝架構與合規設計

### 1.1 檔案結構
```text
skill/
└── tendercare-bot/
    ├── SKILL.md                  # 含合法 YAML frontmatter (name, description)、觸發條件、CLI 規範、合規鐵則
    └── scripts/
        └── run_tendercare.py     # 跨目錄包裝腳本（呼叫 src.tendercare.cli.run_pipeline，輸出 json / markdown / both）
```

### 1.2 `run_tendercare.py` 關鍵設計
- **任意工作目錄 (`cwd`) 相容**：以 `Path(__file__).resolve().parents[3]` 解析專案根目錄並注入 `sys.path`，即使從系統暫存目錄（例如 `tempfile.gettempdir()`）執行亦可正確匯入 `src.tendercare.cli.run_pipeline`。
- **Windows UTF-8 終端防護**：啟動時呼叫 `_configure_utf8_stdio()`，避免 Windows `cp950` 終端列印繁體中文與結構符號時出現編碼錯誤。
- **彈性輸出介面**：
  - `--age-months`（必填）、`--text`、`--report-text`、`--report-file`
  - `--format {json,markdown,both}`（預設 `markdown`，供 `11-hermes-bot` 直接回覆家長與教師）
  - `--output-json`、`--output-md`（同時落盤結構化 JSON 與 Markdown）
- **雙重安全淨化**：核心已由 `safety_guard.apply_safety_guard()` 執行 22 項禁語過濾；`render_markdown()` 輸出前再次執行 `_scrub_markdown_safety()` 檢查，確保 Markdown 對話回覆 100% 零禁語殘留。

---

## 2. 同步至 `11-hermes-bot` 與 Hermes CLI／Gateway 驗證步驟

> **備註**：本報告僅將檔案落盤於專案範圍內之 `skill/tendercare-bot/`；部署至本機 Hermes 使用者目錄（`%LOCALAPPDATA%\hermes\`）時，請於一般終端機（非受限沙盒）依序執行以下單行指令。

### 2.1 安裝／同步 Skill 至 Hermes 與 `11-hermes-bot` Profile

1. **建立目標目錄並複製全域企業技能區（供所有 Profile 載入）**
   ```powershell
   Copy-Item -Recurse -Force "C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI\skill\tendercare-bot" "$env:LOCALAPPDATA\hermes\skills\company\tendercare-bot"
   ```
2. **（選配）獨立鏡像至 `11-hermes-bot` Profile 專屬技能資料夾**
   ```powershell
   Copy-Item -Recurse -Force "C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI\skill\tendercare-bot" "$env:LOCALAPPDATA\hermes\profiles\11-hermes-bot\skills\tendercare-bot"
   ```
   *(若公司既有技能同時由 `C:\Users\user\Documents\AIDATA\sync_skills_to_hermes.py` 統一管理，亦可在同步後透過下方指令確認已納入 `11-hermes-bot`。)*

### 2.2 Hermes CLI 載入與單次對話驗證

1. **確認 `11-hermes-bot` 已辨識 `tendercare-bot` 技能**
   ```powershell
   hermes -p 11-hermes-bot skills list
   ```
   預期於清單中看到 `tendercare-bot`。

2. **以 `11-hermes-bot` 執行單次對話端到端測試（含紅旗情境）**
   ```powershell
   hermes -p 11-hermes-bot chat -s tendercare-bot --yolo -q "我是家長，孩子30個月大還不太會講話，叫他名字常常沒反應，只喜歡一直轉輪子，請幫我整理觀察與五日居家活動"
   ```
   預期 `11-hermes-bot` 依 `SKILL.md` 單行安全指令規範呼叫 `run_tendercare.py --format markdown`，完整回覆同理開場、優先就醫評估提醒、臨床對焦術語表、Day 1–Day 5 計畫、親師溝通摘要卡與醫療免責聲明。

3. **Gateway 服務重啟與狀態確認（若 `11-hermes-bot` 以常駐機器人運行）**
   ```powershell
   hermes -p 11-hermes-bot gateway status
   ```
   若已掛載遠端頻道（Telegram / Discord / Slack），可執行重載讓新技能立即生效：
   ```powershell
   hermes -p 11-hermes-bot gateway restart
   ```

4. **直接從任意目錄測試包裝腳本（離線免啟動 LLM）**
   ```powershell
   python C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI\skill\tendercare-bot\scripts\run_tendercare.py --age-months 30 --text "小孩兩歲半還不太會講話，叫他名字常常沒反應，只喜歡一直轉輪子" --format markdown
   ```

---

## 3. 端到端測試實測結果（3 組情境存證）

### 3.1 測試指令與通過總覽
| 驗證項目 | 執行指令 | 實測結果 |
| :--- | :--- | :--- |
| Hermes Skill E2E 測試 | `python tests/test_hermes_skill_e2e.py` | **5/5 通過**（`OK`, exit code `0`, 耗時 `1.300s`） |
| 全專案整合測試套件 | `python -m unittest discover -s tests -v` | **49/49 通過**（`OK`, exit code `0`, 耗時 `2.583s`） |

### 3.2 3 組真實情境存證與關鍵驗證指標

所有情境皆透過 `subprocess.run` 從系統暫存目錄（`tempfile.gettempdir()`）跨目錄實際執行 `run_tendercare.py --format both`，並同時檢查 JSON 契約完整性、PII 脫敏、紅旗觸發與禁語零洩漏：

| 情境 | 月齡 | 核心輸入特徵 | 實測關鍵輸出與稽核指標 | 存證檔案 |
| :--- | :--- | :--- | :--- | :--- |
| **情境 1**：語言遲緩＋紅旗 | `30` 個月 | 「不太會講話」、「叫他名字常常沒反應」、「一直轉輪子」、含禁語「太晚了」 | 命中 `3` 項紅旗（`SOC-003`、`SOC-001`、`LANG-001`）；`red_flag_notice = true`；輸出 `【優先就醫評估提醒】` 與就醫前準備 3 件事；`banned_phrases_removed = 2`（JSON 與 MD 皆 **0 禁語洩漏**） | [case1_language_redflag.json](file:///C:/Users/user/Documents/Hydra-OS/projects/TenderCare-AI/reports/e2e_samples/case1_language_redflag.json) / [case1_language_redflag.md](file:///C:/Users/user/Documents/Hydra-OS/projects/TenderCare-AI/reports/e2e_samples/case1_language_redflag.md) |
| **情境 2**：精細動作＋含個資聯評報告 | `48` 個月 | 「拿湯匙一直掉」、「不會握筆」＋報告含姓名 `陳小宇`、病歷號 `TC20260412`、手機 `0912-345-678`、身分證 `A123456789`、日期 `2026年11月18日`、OT/ST 建議 | `pii_redacted_count = 4`；原始個資 **0 洩漏**（JSON 與 MD 均無敏感字串）；`assessment_date = 2026-11-18`；偵測 `精細動作`、`語言溝通` 與 `職能治療 (OT)`、`語言治療 (ST)`；產出報告重點摘要與 5 日計畫（**0 禁語洩漏**） | [case2_fine_motor_report.json](file:///C:/Users/user/Documents/Hydra-OS/projects/TenderCare-AI/reports/e2e_samples/case2_fine_motor_report.json) / [case2_fine_motor_report.md](file:///C:/Users/user/Documents/Hydra-OS/projects/TenderCare-AI/reports/e2e_samples/case2_fine_motor_report.md) |
| **情境 3**：焦慮家長日常陪伴詢問（無紅旗） | `24` 個月 | 「很愛問為什麼」、「搶玩具」、含禁語「不正常」 | `red_flags = []`；`red_flag_notice = false`；輸出 `【日常陪伴與持續觀察建議】`；`banned_phrases_removed = 2`（已替換「不正常」，JSON 與 MD 皆 **0 禁語洩漏**）；產出適齡 5 日居家互動計畫 | [case3_anxious_parent_normal.json](file:///C:/Users/user/Documents/Hydra-OS/projects/TenderCare-AI/reports/e2e_samples/case3_anxious_parent_normal.json) / [case3_anxious_parent_normal.md](file:///C:/Users/user/Documents/Hydra-OS/projects/TenderCare-AI/reports/e2e_samples/case3_anxious_parent_normal.md) |

---

## 4. Gate 3A 驗收檢查表
- [x] `skill/tendercare-bot/SKILL.md` 存在且含合法 YAML frontmatter（`name: tendercare-bot`、`description`）、觸發條件、單行安全 CLI 呼叫規範、親師溝通卡格式與醫療合規鐵則。
- [x] `skill/tendercare-bot/scripts/run_tendercare.py` 可從任意工作目錄執行，支援 `--age-months`、`--text`、`--report-text`、`--format (json|markdown|both)`、`--output-json`、`--output-md`。
- [x] `python tests/test_hermes_skill_e2e.py` exit code = `0`，3 組情境之 JSON 與 Markdown 回覆已全數存檔於 `reports/e2e_samples/`，並通過 Schema、PII 脫敏、紅旗觸發與禁語零洩漏驗證。
- [x] `python -m unittest discover -s tests -v` 全數 `49` 項測試全綠通過。
- [x] `reports/skill_integration_report.md` 已包含可複製執行之 `11-hermes-bot` 同步與 CLI / Gateway 驗證步驟。
