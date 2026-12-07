"""Command-line interface and end-to-end pipeline orchestrator for TenderCare-AI.

Supports ``translate``, ``parse-report``, ``generate-plan``, and
``run-pipeline`` subcommands using Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .plan_generator import generate_five_day_plan
from .report_parser import analyze_report, parse_report, sanitize_pii
from .safety_guard import DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_URL, apply_safety_guard
from .symptom_translator import translate_symptoms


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
        path = Path(report_file)
        content = path.read_text(encoding="utf-8")
        if content.strip():
            parts.append(content.strip())
    return "\n".join(parts)


def _build_observation_summary(
    sanitized_input: str,
    parsed_report: dict[str, Any],
    translated_terms: list[dict[str, Any]],
) -> str:
    """Create a concise, parent-friendly observation summary for teacher handoff."""
    parts: list[str] = []
    if sanitized_input.strip():
        clipped = sanitized_input.strip()
        if len(clipped) > 120:
            clipped = clipped[:117] + "..."
        parts.append(f"家長日常觀察：{clipped}")
    if parsed_report.get("has_report"):
        therapies = parsed_report.get("recommended_therapies") or []
        if therapies:
            parts.append(f"報告建議追蹤項目：{'、'.join(therapies)}")
        elif parsed_report.get("key_findings"):
            parts.append(f"報告重點：{parsed_report['key_findings'][0]}")
    if not parts:
        if translated_terms:
            parts.append("家長觀察到孩子在特定發展領域需要更多日常引導與支持。")
        else:
            parts.append("家長目前希望建立適齡且輕鬆的居家全方位發展親子互動習慣。")
    return "；".join(parts)


def run_pipeline(
    age_months: int,
    text: str = "",
    report_text: str = "",
    use_llm: bool = False,
    llm_url: str = DEFAULT_OLLAMA_URL,
    llm_model: str = DEFAULT_OLLAMA_MODEL,
) -> dict[str, Any]:
    """Execute the full deterministic TenderCare-AI pipeline and return contract JSON."""
    sanitized_input, input_pii_count = sanitize_pii(text)
    parsed_report, report_pii_count, _, report_red_flags = analyze_report(report_text)
    total_pii_redacted = input_pii_count + report_pii_count

    translated_terms = translate_symptoms(sanitized_input, age_months=age_months)

    red_flags: list[dict[str, Any]] = []
    seen_rf_terms: set[str] = set()
    for term in translated_terms:
        if term.get("red_flag"):
            c_term = str(term["clinical_term"])
            if c_term not in seen_rf_terms:
                seen_rf_terms.add(c_term)
                red_flags.append(
                    {
                        "id": term["id"],
                        "clinical_term": c_term,
                        "recommended_specialist": list(term.get("recommended_specialist", [])),
                    }
                )
    for r_rf in report_red_flags:
        c_term = str(r_rf["clinical_term"])
        if c_term not in seen_rf_terms:
            seen_rf_terms.add(c_term)
            red_flags.append(r_rf)

    five_day_plan = generate_five_day_plan(
        age_months=age_months,
        translated_terms=translated_terms,
        parsed_report=parsed_report,
    )

    primary_domains: list[str] = []
    for term in translated_terms:
        dom = term.get("domain")
        if dom and dom not in primary_domains:
            primary_domains.append(dom)
    for dom in parsed_report.get("detected_domains", []):
        if dom and dom not in primary_domains:
            primary_domains.append(dom)
    if not primary_domains:
        primary_domains = ["全方位發展互動觀察"]

    clinical_terms_for_discussion: list[str] = []
    for term in translated_terms:
        c_term = str(term["clinical_term"])
        if c_term not in clinical_terms_for_discussion:
            clinical_terms_for_discussion.append(c_term)
    for rf in report_red_flags:
        c_term = str(rf["clinical_term"])
        if c_term not in clinical_terms_for_discussion:
            clinical_terms_for_discussion.append(c_term)

    raw_payload: dict[str, Any] = {
        "schema_version": "1.0",
        "age_months": int(age_months),
        "sanitized_input": sanitized_input,
        "pii_redacted_count": total_pii_redacted,
        "empathy_opening": "",
        "translated_terms": translated_terms,
        "parsed_report": parsed_report,
        "red_flags": red_flags,
        "red_flag_alert": "",
        "five_day_plan": five_day_plan,
        "teacher_handoff_summary": {
            "child_age_months": int(age_months),
            "primary_domains": primary_domains,
            "parent_observation_summary": _build_observation_summary(
                sanitized_input, parsed_report, translated_terms
            ),
            "clinical_terms_for_discussion": clinical_terms_for_discussion,
            "red_flag_notice": bool(red_flags),
            "home_practice_focus": [
                f"Day {day['day']}: {day['activity_title']}（{day['target_domain']}）"
                for day in five_day_plan
            ],
        },
        "disclaimer": "",
        "safety_audit": {
            "banned_phrases_removed": 0,
            "llm_enhanced": False,
        },
    }

    return apply_safety_guard(
        raw_payload,
        use_llm=use_llm,
        base_url=llm_url,
        model=llm_model,
    )


def _emit_json(data: Any, output_path: str | None = None) -> None:
    """Serialize JSON with UTF-8 ensure_ascii=False and optionally write to disk."""
    formatted = json.dumps(data, ensure_ascii=False, indent=2)
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(formatted + "\n", encoding="utf-8")
    print(formatted)


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser with all 4 subcommands."""
    parser = argparse.ArgumentParser(
        prog="tendercare",
        description="TenderCare-AI 0–6 歲早期療育家長日常觀察轉譯與五日居家互動建議引擎",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # translate
    p_trans = subparsers.add_parser("translate", help="將家長口語觀察轉譯為臨床參考詞彙")
    p_trans.add_argument("--text", required=True, help="家長口語描述文字")
    p_trans.add_argument("--age-months", type=int, default=None, help="兒童月齡（0-72）")
    p_trans.add_argument("--output", default=None, help="選填：輸出 JSON 檔案路徑")

    # parse-report
    p_parse = subparsers.add_parser("parse-report", help="PII 脫敏並解析聯評／診斷報告")
    p_parse.add_argument("--report-text", default="", help="聯評報告或診斷書文字")
    p_parse.add_argument("--report-file", default=None, help="UTF-8 純文字報告檔案路徑")
    p_parse.add_argument("--output", default=None, help="選填：輸出 JSON 檔案路徑")

    # generate-plan
    p_plan = subparsers.add_parser("generate-plan", help="生成五日居家親子早療互動計畫")
    p_plan.add_argument("--age-months", type=int, required=True, help="兒童月齡（0-72）")
    p_plan.add_argument("--text", default="", help="家長口語描述文字")
    p_plan.add_argument("--report-text", default="", help="聯評報告文字")
    p_plan.add_argument("--report-file", default=None, help="UTF-8 純文字報告檔案路徑")
    p_plan.add_argument("--output", default=None, help="選填：輸出 JSON 檔案路徑")

    # run-pipeline
    p_pipe = subparsers.add_parser("run-pipeline", help="執行完整端到端分析、脫敏、計畫生成與安全過濾")
    p_pipe.add_argument("--age-months", type=int, required=True, help="兒童月齡（0-72）")
    p_pipe.add_argument("--text", default="", help="家長口語描述文字")
    p_pipe.add_argument("--report-text", default="", help="聯評報告文字")
    p_pipe.add_argument("--report-file", default=None, help="UTF-8 純文字報告檔案路徑")
    p_pipe.add_argument("--use-llm", action="store_true", help="選配啟用地端 Ollama 語氣潤飾")
    p_pipe.add_argument("--llm-url", default=DEFAULT_OLLAMA_URL, help="地端 Ollama API URL")
    p_pipe.add_argument("--llm-model", default=DEFAULT_OLLAMA_MODEL, help="地端 Ollama 模型名稱")
    p_pipe.add_argument("--output", default=None, help="選填：輸出 JSON 檔案路徑")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning process exit code."""
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "translate":
        sanitized_text, pii_count = sanitize_pii(args.text)
        terms = translate_symptoms(sanitized_text, age_months=args.age_months)
        result = {
            "sanitized_input": sanitized_text,
            "pii_redacted_count": pii_count,
            "age_months": args.age_months,
            "translated_terms": terms,
        }
        _emit_json(result, args.output)
        return 0

    if args.command == "parse-report":
        combined_report = _read_report_input(args.report_text, args.report_file)
        parsed = parse_report(combined_report)
        _emit_json(parsed, args.output)
        return 0

    if args.command == "generate-plan":
        combined_report = _read_report_input(args.report_text, args.report_file)
        sanitized_text, _ = sanitize_pii(args.text)
        terms = translate_symptoms(sanitized_text, age_months=args.age_months)
        parsed = parse_report(combined_report)
        plan = generate_five_day_plan(args.age_months, terms, parsed_report=parsed)
        _emit_json({"age_months": args.age_months, "five_day_plan": plan}, args.output)
        return 0

    if args.command == "run-pipeline":
        combined_report = _read_report_input(args.report_text, args.report_file)
        result = run_pipeline(
            age_months=args.age_months,
            text=args.text,
            report_text=combined_report,
            use_llm=args.use_llm,
            llm_url=args.llm_url,
            llm_model=args.llm_model,
        )
        _emit_json(result, args.output)
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
