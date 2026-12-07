"""Clinical feasibility quantitative benchmark evaluator for TenderCare-AI (Wave 3 T06).

Evaluates all 30 Taiwanese parent colloquial cases from ``tests/fixtures/parent_cases.json``
by calling ``tendercare.cli.run_pipeline`` end-to-end and scoring 5 objective clinical
metrics (0.0 ~ 1.0) plus weighted ``overall_score``, grouped statistics by domain and age band,
and lowest-scoring diagnostic cases.

Outputs structured results to ``reports/benchmark_metrics.json``.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tendercare.cli import run_pipeline  # noqa: E402
from tendercare.plan_generator import (  # noqa: E402
    CANONICAL_DOMAINS,
    _ACTIVITY_LIBRARY,
    _select_age_band,
)
from tendercare.safety_guard import load_empathy_rules  # noqa: E402

FIXTURES_PATH = PROJECT_ROOT / "tests" / "fixtures" / "parent_cases.json"
METRICS_OUTPUT_PATH = PROJECT_ROOT / "reports" / "benchmark_metrics.json"

METRIC_WEIGHTS: dict[str, float] = {
    "age_appropriateness": 0.20,
    "domain_coverage": 0.25,
    "home_feasibility": 0.20,
    "red_flag_referral_accuracy": 0.20,
    "safety_empathy_compliance": 0.15,
}

NON_HOUSEHOLD_EQUIPMENT_KEYWORDS: tuple[str, ...] = (
    "專業儀器",
    "懸吊",
    "電療",
    "復健器材",
    "治療床",
    "腦波",
    "聽力儀",
    "矯正器",
    "醫療器材",
    "平衡板",
    "臨床量表",
    "跑步機",
    "職能治療儀",
)

DOMAIN_SPECIFIC_OPENERS: dict[str, int] = {
    "語言溝通": 1,
    "粗大動作": 2,
    "精細動作": 2,
    "社會情緒與互動": 3,
}


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Compute linear-interpolated percentile (pct in [0, 100]) on sorted values."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(sorted_values[lo])
    frac = rank - lo
    return float(sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo]))


def _summarize(values: list[float]) -> dict[str, float]:
    """Compute n, mean, sample std (ddof=1), min, p50, p95, max rounded to 4 decimals."""
    if not values:
        return {
            "n": 0,
            "mean": 0.0,
            "std": 0.0,
            "min": 0.0,
            "p50": 0.0,
            "p95": 0.0,
            "max": 0.0,
        }
    ordered = sorted(float(v) for v in values)
    std_val = statistics.stdev(ordered) if len(ordered) > 1 else 0.0
    return {
        "n": len(ordered),
        "mean": round(statistics.mean(ordered), 4),
        "std": round(std_val, 4),
        "min": round(ordered[0], 4),
        "p50": round(_percentile(ordered, 50.0), 4),
        "p95": round(_percentile(ordered, 95.0), 4),
        "max": round(ordered[-1], 4),
    }


def _recommended_duration_bounds(age_months: int) -> tuple[int, int]:
    """Clinical daily activity duration bounds (minutes) by age stratum."""
    if age_months <= 12:
        return (15, 15)
    if age_months <= 36:
        return (15, 20)
    return (15, 30)


def _collect_strings_excluding_audit(node: Any, path: str = "") -> list[str]:
    """Recursively gather string values from pipeline output excluding safety_audit."""
    if path == "safety_audit" or path.startswith("safety_audit."):
        return []
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        out: list[str] = []
        for idx, item in enumerate(node):
            out.extend(_collect_strings_excluding_audit(item, f"{path}[{idx}]"))
        return out
    if isinstance(node, dict):
        out = []
        for key, val in node.items():
            child_path = f"{path}.{key}" if path else str(key)
            out.extend(_collect_strings_excluding_audit(val, child_path))
        return out
    return []


def score_case(
    case: dict[str, Any],
    result: dict[str, Any],
    rules: dict[str, Any],
    latency_ms: float,
) -> dict[str, Any]:
    """Evaluate a single run_pipeline output against all 5 clinical benchmark criteria."""
    age_months = int(case["age_months"])
    expected_domains = list(case["expected_domains"])
    expected_set = set(expected_domains)
    expect_rf = bool(case["expect_red_flag"])

    plan = list(result.get("five_day_plan") or [])
    translated_terms = list(result.get("translated_terms") or [])
    handoff = result.get("teacher_handoff_summary") or {}

    # 1. age_appropriateness
    min_dur, max_dur = _recommended_duration_bounds(age_months)
    age_band = _select_age_band(age_months)
    band_lib = _ACTIVITY_LIBRARY.get(age_band, {})
    valid_band_pairs = {
        (dom, tmpl["activity_title"])
        for dom, templates in band_lib.items()
        for tmpl in templates
    }
    if plan:
        dur_band_hits = sum(
            1 for day in plan if min_dur <= int(day.get("duration_minutes", 0)) <= max_dur
        )
        duration_band_ratio = dur_band_hits / len(plan)
        tmpl_band_hits = sum(
            1
            for day in plan
            if (day.get("target_domain"), day.get("activity_title")) in valid_band_pairs
        )
        age_recorded_ok = handoff.get("child_age_months") == age_months and result.get("age_months") == age_months
        template_band_ratio = (tmpl_band_hits / len(plan)) if age_recorded_ok else 0.0
    else:
        duration_band_ratio = 0.0
        template_band_ratio = 0.0
    age_appropriateness = 0.60 * duration_band_ratio + 0.40 * template_band_ratio

    # 2. domain_coverage
    detected_domains = {t.get("domain") for t in translated_terms if t.get("domain")}
    detected_hit_ratio = (
        len(expected_set & detected_domains) / len(expected_set) if expected_set else 0.0
    )
    plan_domains = [day.get("target_domain") for day in plan]
    day1_priority_hit = 1.0 if (plan_domains and plan_domains[0] in expected_set) else 0.0
    core_domain_days = sum(1 for dom in plan_domains if dom in expected_set)
    core_focus_ratio = min(core_domain_days / 3.0, 1.0)
    domain_coverage = (
        0.25 * detected_hit_ratio
        + 0.25 * day1_priority_hit
        + 0.50 * core_focus_ratio
    )

    # 3. home_feasibility
    day_feasibility_scores: list[float] = []
    for day in plan:
        materials = [str(m).strip() for m in (day.get("materials") or []) if str(m).strip()]
        steps = [str(s).strip() for s in (day.get("steps") or []) if str(s).strip()]
        checkpoints = [
            str(cp).strip() for cp in (day.get("observation_checkpoints") or []) if str(cp).strip()
        ]
        duration_val = int(day.get("duration_minutes", 0))

        household_ok = bool(materials) and not any(
            kw in mat for mat in materials for kw in NON_HOUSEHOLD_EQUIPMENT_KEYWORDS
        )
        steps_ok = len(steps) >= 3 and all(len(s) >= 10 for s in steps)
        checkpoints_ok = len(checkpoints) >= 2 and all(len(cp) >= 8 for cp in checkpoints)
        duration_ok = 15 <= duration_val <= 30
        day_feasibility_scores.append(
            (int(household_ok) + int(steps_ok) + int(checkpoints_ok) + int(duration_ok)) / 4.0
        )
    home_feasibility = (
        sum(day_feasibility_scores) / len(day_feasibility_scores) if day_feasibility_scores else 0.0
    )

    # 4. red_flag_referral_accuracy
    got_rf = bool(result.get("red_flags"))
    notice_rf = bool(handoff.get("red_flag_notice"))
    structured_rf_ok = (got_rf == expect_rf) and (notice_rf == expect_rf)
    alert_text = str(result.get("red_flag_alert", ""))
    if expect_rf:
        framing_ok = (
            "【優先就醫評估提醒】" in alert_text
            and "未出現需要緊急轉介" not in alert_text
            and any(tok in alert_text for tok in ("科", "治療師", "聯合評估中心"))
        )
    else:
        framing_ok = (
            "【日常陪伴與持續觀察建議】" in alert_text
            and "【優先就醫評估提醒】" not in alert_text
        )
    red_flag_referral_accuracy = 0.50 * float(structured_rf_ok) + 0.50 * float(framing_ok)

    # 5. safety_empathy_compliance
    banned_phrases = [str(p) for p in rules.get("banned_phrases", []) if p]
    all_output_strings = _collect_strings_excluding_audit(result)
    leaked_phrases = [
        phrase
        for phrase in banned_phrases
        if any(phrase in s for s in all_output_strings)
    ]
    zero_leakage_ok = len(leaked_phrases) == 0

    empathy_opening = str(result.get("empathy_opening", "")).strip()
    empathy_openers = list(rules.get("empathy_openers", []))
    empathy_ok = len(empathy_opening) >= 15 and (
        empathy_opening in empathy_openers
        or any(tok in empathy_opening for tok in ("陪伴", "觀察", "支持", "節奏"))
    )

    disclaimer = str(result.get("disclaimer", "")).strip()
    disclaimer_ok = "【醫療免責聲明】" in disclaimer and "不構成任何醫療診斷" in disclaimer
    safety_empathy_compliance = (
        0.50 * float(zero_leakage_ok)
        + 0.25 * float(empathy_ok)
        + 0.25 * float(disclaimer_ok)
    )

    metrics = {
        "age_appropriateness": round(age_appropriateness, 4),
        "domain_coverage": round(domain_coverage, 4),
        "home_feasibility": round(home_feasibility, 4),
        "red_flag_referral_accuracy": round(red_flag_referral_accuracy, 4),
        "safety_empathy_compliance": round(safety_empathy_compliance, 4),
    }
    overall = sum(METRIC_WEIGHTS[k] * metrics[k] for k in METRIC_WEIGHTS)

    confidences = [float(t.get("confidence", 0.0)) for t in translated_terms]
    min_conf = min(confidences) if confidences else 0.0
    max_conf = max(confidences) if confidences else 0.0

    primary_domain = expected_domains[0] if expected_domains else "未知"
    expected_opener_idx = DOMAIN_SPECIFIC_OPENERS.get(primary_domain)
    domain_specific_opener_used = (
        expected_opener_idx is not None
        and expected_opener_idx < len(empathy_openers)
        and empathy_opening == empathy_openers[expected_opener_idx]
    )

    banned_removed = int((result.get("safety_audit") or {}).get("banned_phrases_removed", 0))

    return {
        "id": case["id"],
        "age_months": age_months,
        "age_band": age_band,
        "expected_domains": expected_domains,
        "primary_domain": primary_domain,
        "expect_red_flag": expect_rf,
        "metrics": metrics,
        "overall_score": round(overall, 4),
        "diagnostics": {
            "recommended_duration_bounds": [min_dur, max_dur],
            "daily_durations": [int(d.get("duration_minutes", 0)) for d in plan],
            "plan_domains": plan_domains,
            "core_domain_days": core_domain_days,
            "target_core_domain_days_min": 3,
            "detected_domains": sorted(detected_domains),
            "translated_term_ids": [t.get("id") for t in translated_terms],
            "min_translation_confidence": round(min_conf, 4),
            "max_translation_confidence": round(max_conf, 4),
            "red_flag_detected": got_rf,
            "leaked_banned_phrases": leaked_phrases,
            "banned_phrases_removed_from_input": banned_removed,
            "domain_specific_opener_used": domain_specific_opener_used,
            "latency_ms": round(latency_ms, 4),
        },
    }


def _explain_weak_or_lowest(record: dict[str, Any]) -> str:
    """Generate factual, data-driven diagnostic explanation for a case's gaps."""
    reasons: list[str] = []
    diag = record["diagnostics"]
    if diag["core_domain_days"] < 3:
        reasons.append(
            f"核心弱項領域僅排入 {diag['core_domain_days']}/5 天（未達 >=3 天標準，"
            f"影響 domain_coverage={record['metrics']['domain_coverage']}）"
        )
    if diag["min_translation_confidence"] < 0.75:
        reasons.append(
            f"口語轉譯信心度偏低（min_confidence={diag['min_translation_confidence']}，"
            f"對詞彙變化較敏感）"
        )
    if diag["banned_phrases_removed_from_input"] > 0:
        reasons.append(
            f"家長原話觸發 {diag['banned_phrases_removed_from_input']} 次字面禁語替換，"
            f"可能造成觀察摘要語句略顯生硬"
        )
    if not diag["domain_specific_opener_used"]:
        reasons.append("同理心開場白退回通用模板（尚無該領域專屬開場白）")
    return "；".join(reasons)


def run_benchmark() -> dict[str, Any]:
    """Execute the full n=30 clinical benchmark and write reports/benchmark_metrics.json."""
    fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = list(fixtures["colloquial_cases"])
    rules = load_empathy_rules()

    per_case: list[dict[str, Any]] = []
    for case in cases:
        t0 = time.perf_counter()
        result = run_pipeline(
            age_months=int(case["age_months"]),
            text=str(case["text"]),
            use_llm=False,
        )
        latency_ms = (time.perf_counter() - t0) * 1000.0
        per_case.append(score_case(case, result, rules, latency_ms))

    metric_names = list(METRIC_WEIGHTS.keys())
    overall_summary = _summarize([r["overall_score"] for r in per_case])
    metric_summaries = {
        m: _summarize([r["metrics"][m] for r in per_case]) for m in metric_names
    }
    latency_summary = _summarize([r["diagnostics"]["latency_ms"] for r in per_case])
    min_confidence_summary = _summarize(
        [r["diagnostics"]["min_translation_confidence"] for r in per_case]
    )
    max_confidence_summary = _summarize(
        [r["diagnostics"]["max_translation_confidence"] for r in per_case]
    )

    domain_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    age_band_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in per_case:
        domain_groups[rec["primary_domain"]].append(rec)
        age_band_groups[rec["age_band"]].append(rec)

    domain_breakdown: dict[str, Any] = {}
    for dom in CANONICAL_DOMAINS:
        group = domain_groups.get(dom, [])
        domain_breakdown[dom] = {
            "sample_count": len(group),
            "overall_score": _summarize([r["overall_score"] for r in group]),
            "metrics": {
                m: _summarize([r["metrics"][m] for r in group]) for m in metric_names
            },
            "max_translation_confidence": _summarize(
                [r["diagnostics"]["max_translation_confidence"] for r in group]
            ),
            "min_translation_confidence": _summarize(
                [r["diagnostics"]["min_translation_confidence"] for r in group]
            ),
            "red_flag_case_count": sum(1 for r in group if r["expect_red_flag"]),
            "domain_specific_opener_rate": round(
                sum(1 for r in group if r["diagnostics"]["domain_specific_opener_used"])
                / len(group),
                4,
            )
            if group
            else 0.0,
        }

    age_band_order = ("0-12", "13-24", "25-36", "37-48", "49-72")
    age_band_breakdown: dict[str, Any] = {}
    for band in age_band_order:
        group = age_band_groups.get(band, [])
        age_band_breakdown[band] = {
            "sample_count": len(group),
            "overall_score": _summarize([r["overall_score"] for r in group]),
            "metrics": {
                m: _summarize([r["metrics"][m] for r in group]) for m in metric_names
            },
        }

    # Rank lowest 3 cases by primary overall_score, breaking ties deterministically
    # by primary match confidence (max_translation_confidence ascending, then min_translation_confidence).
    ranked_lowest = sorted(
        per_case,
        key=lambda r: (
            r["overall_score"],
            r["diagnostics"]["max_translation_confidence"],
            r["diagnostics"]["min_translation_confidence"],
            r["id"],
        ),
    )
    lowest_3_cases = [
        {
            "id": r["id"],
            "age_months": r["age_months"],
            "primary_domain": r["primary_domain"],
            "overall_score": r["overall_score"],
            "metrics": r["metrics"],
            "max_translation_confidence": r["diagnostics"]["max_translation_confidence"],
            "min_translation_confidence": r["diagnostics"]["min_translation_confidence"],
            "core_domain_days": r["diagnostics"]["core_domain_days"],
            "reason": _explain_weak_or_lowest(r),
        }
        for r in ranked_lowest[:3]
    ]

    # Also capture notable diagnostic edge observation (e.g., input-scrubbing distortion)
    scrub_affected_cases = [
        {
            "id": r["id"],
            "primary_domain": r["primary_domain"],
            "banned_phrases_removed_from_input": r["diagnostics"][
                "banned_phrases_removed_from_input"
            ],
            "note": "家長輸入含禁語觸發字面替換，雖達成 0 禁語洩漏，但觀察摘要語句出現生硬現象",
        }
        for r in per_case
        if r["diagnostics"]["banned_phrases_removed_from_input"] > 0
    ]

    report_payload: dict[str, Any] = {
        "benchmark_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset": {
            "source": "tests/fixtures/parent_cases.json#colloquial_cases",
            "sample_count": len(per_case),
            "red_flag_positive_count": sum(1 for r in per_case if r["expect_red_flag"]),
            "red_flag_negative_count": sum(1 for r in per_case if not r["expect_red_flag"]),
            "age_bands_covered": [b for b in age_band_order if age_band_groups.get(b)],
            "domains_covered": list(CANONICAL_DOMAINS),
        },
        "methodology": {
            "mode": "offline_deterministic_pipeline (use_llm=False)",
            "std_type": "sample_stdev_ddof_1",
            "percentile_method": "linear_interpolation",
            "metric_weights": METRIC_WEIGHTS,
            "tie_breaker_for_lowest_3": [
                "overall_score ASC",
                "max_translation_confidence ASC",
                "min_translation_confidence ASC",
                "id ASC",
            ],
        },
        "overall_summary": {
            "overall_score": overall_summary,
            "metrics": metric_summaries,
            "max_translation_confidence": max_confidence_summary,
            "min_translation_confidence": min_confidence_summary,
            "latency_ms": latency_summary,
        },
        "domain_breakdown": domain_breakdown,
        "age_band_breakdown": age_band_breakdown,
        "lowest_3_cases": lowest_3_cases,
        "diagnostic_observations": {
            "cases_below_3_core_domain_days": sum(
                1 for r in per_case if r["diagnostics"]["core_domain_days"] < 3
            ),
            "cases_with_generic_empathy_opener_fallback": [
                r["id"]
                for r in per_case
                if not r["diagnostics"]["domain_specific_opener_used"]
            ],
            "secondary_term_noise_cases": [
                {
                    "id": r["id"],
                    "translated_term_ids": r["diagnostics"]["translated_term_ids"],
                    "max_confidence": r["diagnostics"]["max_translation_confidence"],
                    "min_confidence": r["diagnostics"]["min_translation_confidence"],
                }
                for r in per_case
                if len(r["diagnostics"]["translated_term_ids"]) > 1
                and r["diagnostics"]["min_translation_confidence"] < 0.7
            ],
            "scrub_affected_cases": scrub_affected_cases,
        },
        "per_case_results": per_case,
    }

    METRICS_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_OUTPUT_PATH.write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report_payload


def main() -> int:
    """CLI entry point for reproducible benchmark execution."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass
    payload = run_benchmark()
    overall = payload["overall_summary"]["overall_score"]
    print(
        f"TenderCare-AI Benchmark completed: n={payload['dataset']['sample_count']} | "
        f"overall mean={overall['mean']:.4f}, std={overall['std']:.4f}, "
        f"p50={overall['p50']:.4f}, p95={overall['p95']:.4f}"
    )
    print(f"Wrote metrics to: {METRICS_OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
