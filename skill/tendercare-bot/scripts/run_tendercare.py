"""Hermes Skill wrapper script for TenderCare-AI.

Executable from any working directory. Automatically adds the TenderCare-AI
project root to ``sys.path``, calls ``src.tendercare.cli.run_pipeline``, and
renders either structured JSON, warm parent/teacher-ready Markdown, or both.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

import os

def _resolve_project_root() -> Path:
    candidates = [
        Path(__file__).resolve().parents[3],
        Path.cwd(),
    ]
    env_root = os.environ.get("TENDERCARE_PROJECT_ROOT")
    if env_root:
        candidates.insert(0, Path(env_root))
    for cand in candidates:
        if (cand / "src" / "tendercare").exists():
            return cand
    return Path(__file__).resolve().parents[3]

PROJECT_ROOT = _resolve_project_root()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.tendercare.cli import run_pipeline  # noqa: E402
from src.tendercare.safety_guard import (  # noqa: E402
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OLLAMA_URL,
    load_empathy_rules,
)


def _configure_utf8_stdio() -> None:
    """Ensure UTF-8 stdout/stderr on Windows terminals to avoid cp950 encoding errors."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


def _read_report_input(report_text: str | None, report_file: str | None) -> str:
    """Combine inline report text and optional UTF-8 report file contents."""
    parts: list[str] = []
    if report_text and report_text.strip():
        parts.append(report_text.strip())
    if report_file:
        content = Path(report_file).read_text(encoding="utf-8")
        if content.strip():
            parts.append(content.strip())
    return "\n".join(parts)


def _format_age_label(age_months: int) -> str:
    """Format child age in months with a friendly years-and-months hint."""
    clamped = max(0, int(age_months))
    years, months = divmod(clamped, 12)
    if years == 0:
        return f"{clamped} 個月"
    if months == 0:
        return f"{clamped} 個月（約 {years} 歲）"
    return f"{clamped} 個月（約 {years} 歲 {months} 個月）"


def _scrub_markdown_safety(text: str) -> str:
    """Apply final banned-phrase safety replacement to rendered Markdown."""
    rules = load_empathy_rules()
    banned_phrases = [str(p) for p in rules.get("banned_phrases", []) if p]
    sorted_banned = sorted(banned_phrases, key=len, reverse=True)
    replacement_map: dict[str, str] = {
        str(k): str(v) for k, v in (rules.get("replacement_map") or {}).items()
    }
    cleaned = text
    for phrase in sorted_banned:
        if phrase in cleaned:
            cleaned = cleaned.replace(
                phrase,
                replacement_map.get(phrase, "建議由專業團隊進一步評估"),
            )
    return cleaned


def render_markdown(payload: dict[str, Any]) -> str:
    """Render a warm, structured parent/teacher Markdown reply from pipeline JSON."""
    age_months = int(payload.get("age_months", 0))
    age_label = _format_age_label(age_months)
    pii_count = int(payload.get("pii_redacted_count", 0))
    empathy_opening = str(payload.get("empathy_opening", "")).strip()
    translated_terms: list[dict[str, Any]] = list(payload.get("translated_terms") or [])
    parsed_report: dict[str, Any] = dict(payload.get("parsed_report") or {})
    red_flags: list[dict[str, Any]] = list(payload.get("red_flags") or [])
    red_flag_alert = str(payload.get("red_flag_alert", "")).strip()
    five_day_plan: list[dict[str, Any]] = list(payload.get("five_day_plan") or [])
    handoff: dict[str, Any] = dict(payload.get("teacher_handoff_summary") or {})
    disclaimer = str(payload.get("disclaimer", "")).strip()
    safety_audit: dict[str, Any] = dict(payload.get("safety_audit") or {})

    lines: list[str] = [
        "# TenderCare-AI 早療親子支持與親師溝通回覆",
        "",
        f"- **孩子月齡**：{age_label}",
        f"- **個資去識別化保護**：已自動檢查並遮罩 `{pii_count}` 處敏感個資",
        "",
        "## 1. 溫暖開場與同理支持",
        "",
        empathy_opening,
        "",
    ]

    # Red-flag referral or positive encouragement section
    if red_flags:
        lines.extend(
            [
                "## 2. 優先關注發展訊號與轉介提醒",
                "",
                red_flag_alert,
                "",
                "### 優先對焦項目與建議評估資源",
                "",
            ]
        )
        for rf in red_flags:
            term = str(rf.get("clinical_term", "")).strip()
            specs = "、".join(str(s) for s in rf.get("recommended_specialist", []) if s)
            lines.append(f"- **{term}**（建議預約：{specs or '小兒科 / 兒童發展聯合評估中心'}）")
        lines.extend(
            [
                "",
                "### 就醫前準備三件事（幫助門診更順利對焦）",
                "",
                "1. **拍攝日常短片**：在孩子自然放鬆時錄製 1–2 分鐘說話、抓握、移動或互動片段，避免在診間緊張而未表現。",
                "2. **攜帶下方「親師／就醫溝通摘要卡」**：將整理後的觀察重點提供給醫師或治療師參考。",
                "3. **記錄時間軸**：簡記該行為大約從幾歲幾個月開始出現，以及近期是否有變化。",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "## 2. 發展觀察回饋與正向鼓勵",
                "",
                red_flag_alert,
                "",
            ]
        )

    # Colloquial -> Clinical terms table
    lines.extend(
        [
            "## 3. 家長口語觀察 ↔ 臨床參考術語整理",
            "",
            "> 以下臨床參考詞彙僅用於協助家長與醫師、治療師及早療老師對焦溝通，並非醫療診斷或貼標籤。",
            "",
        ]
    )
    if translated_terms:
        lines.extend(
            [
                "| 發展領域 | 口語觀察線索 | 臨床溝通參考術語 | 建議評估科別／治療師 | 優先關注 |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for item in translated_terms:
            domain = str(item.get("domain", "發展觀察"))
            matched = "、".join(str(k) for k in item.get("matched_keywords", []) if k) or "日常觀察描述"
            clinical = str(item.get("clinical_term", ""))
            specialists = "、".join(str(s) for s in item.get("recommended_specialist", []) if s) or "小兒科"
            flag_label = "是（建議優先評估）" if item.get("red_flag") else "持續觀察"
            lines.append(f"| {domain} | {matched} | {clinical} | {specialists} | {flag_label} |")
        lines.append("")
    else:
        lines.extend(
            [
                "本次描述屬於日常育兒互動與發展節奏詢問，目前未對應到特定臨床遲緩警訊詞條；建議透過下方適齡五日遊戲持續陪伴觀察即可。",
                "",
            ]
        )

    # Parsed report summary (when provided)
    if parsed_report.get("has_report"):
        assessment_date = parsed_report.get("assessment_date") or "未明確標註日期"
        detected_domains = "、".join(parsed_report.get("detected_domains") or []) or "待評估團隊補充"
        therapies = "、".join(parsed_report.get("recommended_therapies") or []) or "依門診評估結果規劃"
        findings = list(parsed_report.get("key_findings") or [])
        lines.extend(
            [
                "## 4. 聯評／診斷報告重點摘要（已自動個資脫敏）",
                "",
                f"- **評估日期**：{assessment_date}",
                f"- **偵測發展領域**：{detected_domains}",
                f"- **建議追蹤療育項目**：{therapies}",
                "- **報告重點摘錄**：",
            ]
        )
        if findings:
            for finding in findings:
                lines.append(f"  - {finding}")
        else:
            lines.append("  - 已完成報告重點檢視，建議搭配原報告正本與治療師討論細節。")
        lines.append("")
        plan_section_num = 5
    else:
        plan_section_num = 4

    # 5-day home plan overview + detailed daily cards
    lines.extend(
        [
            f"## {plan_section_num}. Day 1–Day 5 五日居家親子互動計畫表",
            "",
            "| 日期 | 互動主題 | 目標發展領域 | 建議時間 | 親子活動名稱 |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for day in five_day_plan:
        lines.append(
            f"| Day {day['day']} | {day['theme']} | {day['target_domain']} | "
            f"{day['duration_minutes']} 分鐘 | {day['activity_title']} |"
        )
    lines.append("")

    for day in five_day_plan:
        materials = "、".join(str(m) for m in day.get("materials", []))
        lines.extend(
            [
                f"### Day {day['day']}：{day['activity_title']}（{day['target_domain']}｜{day['duration_minutes']} 分鐘）",
                "",
                f"- **練習主題**：{day['theme']}",
                f"- **日常道具**：{materials}",
                "- **居家互動步驟**：",
            ]
        )
        for idx, step in enumerate(day.get("steps", []), start=1):
            lines.append(f"  {idx}. {step}")
        lines.append("- **觀察指標**：")
        for cp in day.get("observation_checkpoints", []):
            lines.append(f"  - {cp}")
        lines.append(f"- **給老師／治療師的觀察筆記**：{day.get('teacher_feedback_prompt', '')}")
        lines.append("")

    # Teacher handoff summary card
    card_num = plan_section_num + 1
    primary_domains = "、".join(handoff.get("primary_domains") or []) or "全方位發展互動觀察"
    terms_list = "、".join(handoff.get("clinical_terms_for_discussion") or []) or "無特定臨床詞條，以日常適齡互動為主"
    rf_notice_text = "是（建議儘早安排專業團隊評估）" if handoff.get("red_flag_notice") else "否（持續日常觀察與正向陪伴）"
    lines.extend(
        [
            f"## {card_num}. 親師溝通摘要卡（可直接轉傳老師／治療師）",
            "",
            f"> - **兒童月齡**：{handoff.get('child_age_months', age_months)} 個月",
            f"> - **主要關注領域**：{primary_domains}",
            f"> - **紅旗優先轉介提醒**：{rf_notice_text}",
            f"> - **觀察摘要（已脫敏）**：{handoff.get('parent_observation_summary', '')}",
            f"> - **建議對焦討論術語**：{terms_list}",
            "> - **本週居家互動焦點**：",
        ]
    )
    for focus in handoff.get("home_practice_focus", []):
        lines.append(f">   - {focus}")
    lines.append("")

    # Disclaimer & audit footer
    disclaimer_num = card_num + 1
    removed_count = int(safety_audit.get("banned_phrases_removed", 0))
    llm_flag = "啟用" if safety_audit.get("llm_enhanced") else "離線確定性引擎"
    lines.extend(
        [
            f"## {disclaimer_num}. 醫療免責聲明與隱私稽核",
            "",
            disclaimer,
            "",
            f"*安全與隱私稽核：處理模式 `{llm_flag}`｜PII 去識別化 `{pii_count}` 處｜安全詞彙淨化 `{removed_count}` 處。*",
        ]
    )

    rendered = "\n".join(lines).rstrip() + "\n"
    return _scrub_markdown_safety(rendered)


def _write_text_file(path_str: str, content: str) -> None:
    """Write UTF-8 text to path_str, creating parent directories as needed."""
    out = Path(path_str)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for the Hermes TenderCare Skill wrapper."""
    parser = argparse.ArgumentParser(
        prog="run_tendercare.py",
        description="TenderCare-AI Hermes Skill 執行腳本（支援 JSON 與親師溝通 Markdown 輸出）",
    )
    parser.add_argument("--age-months", type=int, required=True, help="兒童月齡（0-72）")
    parser.add_argument("--text", default="", help="家長口語描述文字")
    parser.add_argument("--report-text", default="", help="聯評報告或診斷書文字")
    parser.add_argument("--report-file", default=None, help="選填：UTF-8 聯評報告純文字檔路徑")
    parser.add_argument(
        "--format",
        choices=("json", "markdown", "both"),
        default="markdown",
        help="標準輸出格式：json、markdown 或 both（預設 markdown）",
    )
    parser.add_argument("--output-json", default=None, help="選填：JSON 輸出檔案路徑")
    parser.add_argument("--output-md", default=None, help="選填：Markdown 輸出檔案路徑")
    parser.add_argument("--use-llm", action="store_true", help="選配啟用地端 Ollama 語氣潤飾")
    parser.add_argument("--llm-url", default=DEFAULT_OLLAMA_URL, help="地端 Ollama API URL")
    parser.add_argument("--llm-model", default=DEFAULT_OLLAMA_MODEL, help="地端 Ollama 模型名稱")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Execute the TenderCare pipeline and emit requested outputs."""
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    combined_report = _read_report_input(args.report_text, args.report_file)
    result = run_pipeline(
        age_months=args.age_months,
        text=args.text,
        report_text=combined_report,
        use_llm=args.use_llm,
        llm_url=args.llm_url,
        llm_model=args.llm_model,
    )

    json_text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    markdown_text = render_markdown(result)

    if args.output_json:
        _write_text_file(args.output_json, json_text)
    if args.output_md:
        _write_text_file(args.output_md, markdown_text)

    if args.format == "json":
        print(json_text, end="")
    elif args.format == "markdown":
        print(markdown_text, end="")
    else:
        print(markdown_text, end="")
        print("\n---\n\n### JSON Payload\n\n```json")
        print(json_text, end="")
        print("```")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
