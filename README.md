# TenderCare-AI｜0–6 歲早期療育家長輔助與親師溝通開源引擎

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-brightgreen.svg)](#快速開始)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Non-SaMD](https://img.shields.io/badge/Compliance-Non--SaMD%20%7C%20Zero%20Diagnosis-orange.svg)](#醫療免責聲明)

**TenderCare-AI** 是一套**離線優先、零外部付費依賴、隱私原生（Privacy-by-Design）**的 0–6 歲早期療育輔助引擎與跨平台 AI Agent Skill。

它不綁定任何單一 AI 平台——無論你使用 **純 Python CLI、Google Antigravity、Claude Code、OpenAI Codex、Hermes Agent（搭配 Discord／Telegram）或本機 Ollama**，都能立即掛載使用，協助早療家庭跨越「聯評排隊空窗期」與「親師溝通資訊斷層」。

---

## 核心功能

| 模組 | 功能說明 | 實測驗證指標 |
| :--- | :--- | :--- |
| **家長口語 ↔ 臨床術語轉譯** | 內建 0–6 歲五大發展領域（語言、粗大動作、精細動作、認知、社會情緒）共 **47 筆**口語對照與 **16 筆**高風險紅旗警訊 | 30 筆台灣家長口語領域命中率 **100%**、紅旗召回率 **100%** |
| **聯評報告解析與 PII 自動脫敏** | 自動擷取西元／民國評估日期、發展領域與 ST/OT/PT 建議，並於分析前不可逆遮罩姓名、身分證字號、病歷號、電話與住址 | 26 / 26 筆敏感個資 **100% 脫敏**（0 外洩） |
| **五日居家親子互動計畫** | 依兒童月齡（5 分層）與弱項領域，生成 Day 1–Day 5 每日 15–30 分鐘、家中日常可得道具之具體步驟與觀察指標 | 臨床基準評測（`n = 30`）綜合得分 **`0.9583`**、平均延遲 **`1.08 ms`** |
| **同理心安全護欄** | 內建 **22 項禁語黑名單**（攔截診斷、標籤化與指責用語）、強制附加醫療免責與紅旗溫和轉介提醒 | 全輸出與文件掃描 **0 禁語洩漏** |
| **離線本地 RAG 知識庫** | 純 Python + SQLite 中文 n-gram BM25 檢索引擎，秒建早療臨床術語、家長手冊與親師範本索引（191 段落） | 零雲端成本、離線毫秒級檢索 |

---

## 專案架構

```text
TenderCare-AI/
├── pyproject.toml                       # 標準 Python 套件設定（零第三方依賴）
├── src/tendercare/                      # 核心確定性引擎
│   ├── symptom_translator.py            # 口語↔臨床術語轉譯器
│   ├── report_parser.py                 # 聯評報告解析與 PII 不可逆脫敏
│   ├── plan_generator.py                # 50 組分齡居家五日計畫生成器
│   ├── safety_guard.py                  # 同理心開場、22 項禁語過濾與 Ollama 選配降級
│   ├── cli.py                           # 命令列主入口 (`tendercare`)
│   └── prompts/empathy_rules.json       # 同理心與合規規則庫
├── skill/tendercare-bot/                # 跨平台 AI Agent Skill（Antigravity / Claude / Codex / Hermes 通用）
│   ├── SKILL.md                         # 標準 Skill 規格書
│   └── scripts/
│       ├── run_tendercare.py            # 一鍵產出 Markdown 親師回覆或 JSON 契約
│       └── rag_retriever.py             # 本地 SQLite 早療 RAG 建索引與檢索引擎
├── artifacts/                           # 系統藍圖、47 條臨床術語庫、同理心安全規範
├── docs/                                # 家長手冊、親師雙向溝通範本、競品定位、演示分鏡、成長策略
├── benchmarks/evaluate_plans.py         # 可重現臨床基準量化評測腳本
├── tests/                               # 49 項自動化單元、壓測與跨目錄 E2E 測試
└── scripts/                             # 全專案確定性總驗收與 Hermes 一鍵部署腳本
```

---

## 快速開始（純 Python，零依賴）

只需 **Python 3.10+**，不需安裝任何第三方套件、不需 API Key：

```bash
git clone https://github.com/sola-duck/TenderCare-AI.git
cd TenderCare-AI

# （選用）安裝為本機可編輯套件，取得全域 tendercare 指令
pip install --no-build-isolation -e .
```

### 1. 產出完整 Markdown 親師回覆（含五日計畫與溝通卡）
```bash
python skill/tendercare-bot/scripts/run_tendercare.py \
  --age-months 30 \
  --text "小孩兩歲半還不太會講話，叫他名字常常沒反應，只喜歡一直轉輪子" \
  --format markdown
```

### 2. 解析含個資之聯評報告（自動脫敏）
```bash
python skill/tendercare-bot/scripts/run_tendercare.py \
  --age-months 48 \
  --text "孩子四歲拿湯匙一直掉也不太會握筆" \
  --report-text "姓名：王小明，身分證字號：A123456789，病歷號：88776655，評估日期：115年11月18日，建議職能治療(OT)與語言治療(ST)" \
  --format markdown
```

### 3. 建立並查詢本地早療 RAG 知識庫
```bash
# 建置離線 SQLite RAG 索引（產出 knowledge/rag_index.db）
python skill/tendercare-bot/scripts/rag_retriever.py build

# 查詢早療紅旗警訊、就醫準備或臨床術語
python skill/tendercare-bot/scripts/rag_retriever.py query \
  --query "兩歲半不會講話叫名字沒反應紅旗警訊就醫科別" \
  --top-k 5
```

### 4. 選配：串接本機 Ollama 進行語氣潤飾
預設完全離線運作；若欲搭配本機 Ollama 模型（連線失敗時會自動無縫降級回離線模式）：
```bash
export TENDERCARE_OLLAMA_URL="http://127.0.0.1:11434/api/generate"
export TENDERCARE_OLLAMA_MODEL="gemma4:26b"
python -m src.tendercare.cli run-pipeline --age-months 30 --text "兩歲半不太會講話" --use-llm
```

---

## 各大 AI Agent 平台整合指南（不限 Hermes）

本專案採用業界通用的 `SKILL.md` 結構，可直接掛載到任何主流 AI 代理平台：

### 1. Google Antigravity
將 `skill/tendercare-bot/` 資料夾複製到你的 Antigravity Skills 目錄：
- **Windows**：`%USERPROFILE%\.gemini\config\skills\tendercare-bot\`
- **macOS / Linux**：`~/.gemini/config/skills/tendercare-bot/`
- 設定環境變數 `TENDERCARE_PROJECT_ROOT` 指向本專案路徑，即可直接對 Antigravity 說：「請用 `tendercare-bot` 幫我整理 30 個月寶寶的語言觀察並產出五日計畫」。

### 2. Claude Code / OpenAI Codex / Cursor
- 直接在本專案目錄開啟 Claude Code、Codex 或 Cursor，要求 AI 讀取 `skill/tendercare-bot/SKILL.md` 並調用 `run_tendercare.py` 或 `rag_retriever.py`。
- 也可將 `skill/tendercare-bot/` 複製至 `~/.claude/skills/tendercare-bot/`（Claude Code）或 `~/.codex/skills/tendercare-bot/`（Codex）作為全域技能。

### 3. Hermes Agent（支援 Discord / Telegram / LINE 24/7 早療機器人）
```bash
# 1. 建立獨立早療機器人 Profile
hermes profile create 12-pediatrician-bot --no-skills --description "0-6歲早療兒科輔助與親師溝通機器人"

# 2. 一鍵部署技能與編譯本地 RAG 知識庫
python scripts/deploy_to_pediatrician_bot.py

# 3. 驗證掛載並開始對話（或用 hermes -p 12-pediatrician-bot gateway setup 接上 Discord）
hermes -p 12-pediatrician-bot skills list
hermes -p 12-pediatrician-bot chat
```

---

## 測試與基準驗證

```bash
# 執行全部 49 項單元測試、30 筆口語壓測與跨目錄 Skill E2E 測試
python -m unittest discover -s tests -v

# 重現 30 筆個案臨床可行性量化基準評估
python benchmarks/evaluate_plans.py

# 全專案確定性交付與 0 禁語稽核
python scripts/verify_all_deliverables.py
```

---

## 醫療免責聲明

> **【非醫療器材聲明 / Non-SaMD Medical Disclaimer】**  
> 本開源專案提供之口語整理、臨床溝通參考詞彙、聯評報告摘要與居家親子互動活動，僅供家長自我記錄及與醫師、治療師（ST/OT/PT）或教師溝通輔助之用，**不構成任何醫療診斷、疾病判定、用藥指示或治療保證**。若對 0–6 歲兒童發展有疑慮，請務必諮詢小兒科、小兒神經科、復健科、兒童心智科或衛生福利部認可之兒童發展聯合評估中心。

## License
本專案採用 [MIT License](LICENSE) 開源授權，歡迎臨床治療師、特教老師與開發者共同協作擴充詞庫與分齡活動！
