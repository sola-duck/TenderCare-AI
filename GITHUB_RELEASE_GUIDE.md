# TenderCare-AI — GitHub 公開命名推薦與發布流程指南

## 一、GitHub 專案命名推薦（5 個方向供挑選）

| 排名 | 推薦 Repository 名稱 | 定位與亮點 | 適用目標族群 |
| :---: | :--- | :--- | :--- |
| **1（首推）** | **`TenderCare-AI`** | 溫暖、好記、與專案內部文件／套件名完全一致，兼具「溫柔陪伴（Tender Care）」與 AI 科技感，最利於後續建立開源品牌。 | 台灣／國際開發者、家長社群、早療機構 |
| **2** | **`EarlyCare-Agent`** | 一眼看出是「早期療育（Early Intervention / Early Care）＋ 跨平台 AI Agent Skill」，在 GitHub 搜尋 `early-intervention`、`agent-skill` 曝光度極高。 | AI Agent 開發者（Antigravity / Claude / Hermes） |
| **3** | **`KinderBridge-AI`** | 強調「串起家長、老師與治療師的溝通橋樑（Bridge）」，完全呼應非醫療診斷、專注親師醫溝通的合規定位。 | 幼教／特教老師、職能與語言治療師 |
| **4** | **`SproutStep-AI`** | 「幼苗的每一步」，形象柔和去標籤化，適合主打 0–6 歲五日居家親子互動小遊戲。 | 親子育兒與家長自媒體推廣 |
| **5** | **`Pediatric-EarlyCare-Skill`** | 偏工具型與功能導向命名，適合直接被列在各大 AI Agent Skill 市集／目錄中檢索。 | 技能市集收錄與企業內部整合 |

> **建議**：Repository 名稱使用 **`TenderCare-AI`**，並在 GitHub Repo 的 **About / Topics** 加上：
> `early-intervention`, `pediatrics`, `ai-agent`, `agent-skill`, `rag`, `privacy-first`, `pii-redaction`, `traditional-chinese`, `antigravity`, `hermes-agent`

---

## 二、上傳 GitHub 前的安全與隱私檢查清單

1. **零私密憑證**：確認 `.env`、Discord Bot Token、API Key 未被 `git add`（已於 `.gitignore` 排除）。
2. **零個人路徑與內網 IP**：核心程式碼（`src/`、`skill/`、`scripts/`）已全面改為環境變數與相對路徑自動偵測。
3. **選擇性清理內部開發過程檔**（可依個人偏好決定是否納入公開 repo）：
   - 建議**公開保留**：`README.md`、`LICENSE`、`pyproject.toml`、`.gitignore`、`src/`、`skill/`、`artifacts/`、`docs/`、`benchmarks/`、`tests/`、`scripts/`、`reports/`
   - 建議**移除或移出 repo**（屬個人內部多代理排程紀錄，不一定要公開）：`pipeline_status.json`、`HERMES_LONG_RUN_BUILD_PLAN.md`、`reports/FINAL_LONG_RUN_AUDIT.md`（若想展示 Hydra-OS 自動建置歷程也可保留，但建議先確認不含本機路徑）。
4. **全測試通過**：上傳前實跑 `python -m unittest discover -s tests` 確認 49/49 全綠。

---

## 三、GitHub 公開發布完整流程（PowerShell 逐步執行）

### 方式 A：使用 GitHub CLI (`gh`) 一鍵建立公開 Repo 並推送（最快）

```powershell
# 1. 進入專案目錄並初始化 Git
cd C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI
git init -b main

# 2. 檢查即將提交的檔案（確認沒有 .env 或 *.db）
git status

# 3. 建立第一次 Commit
git add .
git commit -m "feat: initial open-source release of TenderCare-AI v1.0.0"

# 4. 建立 GitHub 公開 Repository 並自動推送（請先執行 gh auth login 登入）
gh repo create TenderCare-AI --public --source=. --remote=origin --push --description "Offline-first 0-6 early-intervention pediatric assistant, PII-redacted report parser, 5-day home play planner & cross-platform AI Agent Skill (Antigravity / Claude / Codex / Hermes)."
```

### 方式 B：在 GitHub 網頁手動建 Repo 再推送

1. 前往 https://github.com/new
2. Repository name 填入 `TenderCare-AI`（選擇 **Public**，**不要**勾選 Add a README / .gitignore / license，因為本地都已經建好了）。
3. 回到終端機執行：
```powershell
cd C:\Users\user\Documents\Hydra-OS\projects\TenderCare-AI
git init -b main
git add .
git commit -m "feat: initial open-source release of TenderCare-AI v1.0.0"
git remote add origin https://github.com/<你的GitHub帳號>/TenderCare-AI.git
git push -u origin main
```

### 四、發布 v1.0.0 Release（提升開源專業度）
推送完成後，打上版本標籤並在 GitHub 建立 Release：
```powershell
git tag -a v1.0.0 -m "TenderCare-AI v1.0.0: Offline core engine, 47 clinical terms, PII redaction, local RAG & universal AI Agent Skill"
git push origin v1.0.0
```
接著可在 GitHub 網頁的 **Releases → Draft a new release** 選擇 `v1.0.0`，貼上核心亮點與免責聲明即可正式公開！
