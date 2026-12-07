#!/usr/bin/env python3
"""Deterministic full-project deliverable verification for TenderCare-AI."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "HERMES_LONG_RUN_BUILD_PLAN.md",
    "pipeline_status.json",
    "artifacts/architecture_blueprint.md",
    "artifacts/medical_terms_map.md",
    "artifacts/medical_terms_map.json",
    "artifacts/tone_and_safety_guidelines.md",
    "src/tendercare/__init__.py",
    "src/tendercare/prompts/empathy_rules.json",
    "src/tendercare/symptom_translator.py",
    "src/tendercare/report_parser.py",
    "src/tendercare/plan_generator.py",
    "src/tendercare/safety_guard.py",
    "src/tendercare/cli.py",
    "tests/fixtures/parent_cases.json",
    "tests/test_tendercare_engine.py",
    "tests/test_hermes_skill_e2e.py",
    "skill/tendercare-bot/SKILL.md",
    "skill/tendercare-bot/scripts/run_tendercare.py",
    "benchmarks/evaluate_plans.py",
    "docs/parent_user_guide.md",
    "docs/teacher_therapist_handoff_template.md",
    "docs/market_positioning.md",
    "docs/demo_video_storyboard.md",
    "docs/growth_strategy.md",
    "reports/test_verification_report.json",
    "reports/test_verification_summary.md",
    "reports/skill_integration_report.md",
    "reports/e2e_samples/case1_language_redflag.json",
    "reports/e2e_samples/case1_language_redflag.md",
    "reports/e2e_samples/case2_fine_motor_report.json",
    "reports/e2e_samples/case2_fine_motor_report.md",
    "reports/e2e_samples/case3_anxious_parent_normal.json",
    "reports/e2e_samples/case3_anxious_parent_normal.md",
    "reports/benchmark_metrics.json",
    "reports/clinical_benchmark_report.md",
]

BANNED_SCAN_FILES = [
    "docs/parent_user_guide.md",
    "docs/teacher_therapist_handoff_template.md",
    "docs/market_positioning.md",
    "docs/demo_video_storyboard.md",
    "docs/growth_strategy.md",
    "reports/e2e_samples/case1_language_redflag.md",
    "reports/e2e_samples/case2_fine_motor_report.md",
    "reports/e2e_samples/case3_anxious_parent_normal.md",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def run_cmd(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        args,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    return proc.returncode, out.strip()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    errors: list[str] = []
    file_hashes: dict[str, dict[str, object]] = {}

    # 1. File existence & non-empty check
    for rel in REQUIRED_FILES:
        p = ROOT / rel
        if not p.exists():
            errors.append(f"MISSING_FILE: {rel}")
            continue
        size = p.stat().st_size
        if size == 0:
            errors.append(f"EMPTY_FILE: {rel}")
            continue
        file_hashes[rel] = {"bytes": size, "sha256_16": sha256_file(p)}

    # 2. JSON validity & key invariants
    try:
        terms = json.loads((ROOT / "artifacts/medical_terms_map.json").read_text(encoding="utf-8"))
        if len(terms.get("entries", [])) < 40:
            errors.append(f"TERMS_COUNT_LOW: {len(terms.get('entries', []))}")
        red_flags = [e for e in terms.get("entries", []) if e.get("red_flag")]
        if len(red_flags) < 8:
            errors.append(f"RED_FLAG_COUNT_LOW: {len(red_flags)}")
    except Exception as exc:
        errors.append(f"INVALID_MEDICAL_TERMS_JSON: {exc}")

    try:
        rules = json.loads((ROOT / "src/tendercare/prompts/empathy_rules.json").read_text(encoding="utf-8"))
        banned_phrases = rules.get("banned_phrases", [])
        if len(banned_phrases) < 15:
            errors.append(f"BANNED_PHRASES_LOW: {len(banned_phrases)}")
    except Exception as exc:
        banned_phrases = []
        errors.append(f"INVALID_EMPATHY_RULES_JSON: {exc}")

    # 3. YAML frontmatter check on SKILL.md
    skill_md = (ROOT / "skill/tendercare-bot/SKILL.md").read_text(encoding="utf-8")
    if not (skill_md.startswith("---") and "name:" in skill_md[:300] and "description:" in skill_md[:500]):
        errors.append("SKILL_MD_FRONTMATTER_INVALID")

    # 4. Zero banned phrase leak check across all user-facing docs & E2E outputs
    banned_scan_results: dict[str, list[str]] = {}
    for rel in BANNED_SCAN_FILES:
        p = ROOT / rel
        if p.exists():
            content = p.read_text(encoding="utf-8")
            hits = [b for b in banned_phrases if b in content]
            banned_scan_results[rel] = hits
            if hits:
                errors.append(f"BANNED_LEAK in {rel}: {hits}")

    # 5. Re-run unittest suite
    rc_test, out_test = run_cmd([sys.executable, "-m", "unittest", "discover", "-s", "tests"])
    if rc_test != 0:
        errors.append(f"UNITTEST_FAILED (rc={rc_test})")

    # 6. Re-run clinical benchmark
    rc_bench, out_bench = run_cmd([sys.executable, "benchmarks/evaluate_plans.py"])
    if rc_bench != 0:
        errors.append(f"BENCHMARK_FAILED (rc={rc_bench})")

    # 7. Check malformed residual file stays removed
    malformed = ROOT / "pipeline_status.json && hermes -p 00-pi-architect chat --yolo -q 設計"
    if malformed.exists():
        errors.append("MALFORMED_RESIDUAL_FILE_STILL_EXISTS")

    summary = {
        "verified_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "PASS" if not errors else "FAIL",
        "required_files_checked": len(REQUIRED_FILES),
        "required_files_present": len(file_hashes),
        "banned_scan_files_checked": len(banned_scan_results),
        "total_banned_leaks": sum(len(v) for v in banned_scan_results.values()),
        "unittest_exit_code": rc_test,
        "unittest_summary": out_test.splitlines()[-3:] if out_test else [],
        "benchmark_exit_code": rc_bench,
        "errors": errors,
        "file_hashes": file_hashes,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
