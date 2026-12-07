"""Comprehensive stress-test, boundary, and accuracy audit suite for TenderCare-AI.

Executed with standard library ``unittest`` only:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tendercare import (  # noqa: E402
    analyze_report,
    apply_safety_guard,
    generate_five_day_plan,
    load_empathy_rules,
    load_medical_terms_map,
    parse_report,
    run_pipeline,
    sanitize_pii,
    translate_symptoms,
)
from tendercare.cli import main as cli_main  # noqa: E402
from tendercare.plan_generator import CANONICAL_DOMAINS, _ACTIVITY_LIBRARY  # noqa: E402

FIXTURES_PATH = PROJECT_ROOT / "tests" / "fixtures" / "parent_cases.json"
TERMS_MAP_PATH = PROJECT_ROOT / "artifacts" / "medical_terms_map.json"
RULES_PATH = SRC_DIR / "tendercare" / "prompts" / "empathy_rules.json"

REQUIRED_CONTRACT_KEYS = {
    "schema_version",
    "age_months",
    "sanitized_input",
    "pii_redacted_count",
    "empathy_opening",
    "translated_terms",
    "parsed_report",
    "red_flags",
    "red_flag_alert",
    "five_day_plan",
    "teacher_handoff_summary",
    "disclaimer",
    "safety_audit",
}


class TenderCareTestBase(unittest.TestCase):
    """Shared fixtures and deterministic contract assertions."""

    fixtures: dict[str, Any]
    terms_map: dict[str, Any]
    empathy_rules: dict[str, Any]
    banned_phrases: list[str]

    @classmethod
    def setUpClass(cls) -> None:
        with FIXTURES_PATH.open("r", encoding="utf-8") as fh:
            cls.fixtures = json.load(fh)
        with TERMS_MAP_PATH.open("r", encoding="utf-8") as fh:
            cls.terms_map = json.load(fh)
        with RULES_PATH.open("r", encoding="utf-8") as fh:
            cls.empathy_rules = json.load(fh)
        cls.banned_phrases = [str(p) for p in cls.empathy_rules.get("banned_phrases", []) if p]

    def _find_banned_leaks(self, payload: Any) -> list[str]:
        serialized = json.dumps(payload, ensure_ascii=False)
        return [phrase for phrase in self.banned_phrases if phrase in serialized]

    def _assert_contract_schema(self, payload: dict[str, Any]) -> None:
        self.assertIsInstance(payload, dict)
        self.assertTrue(
            REQUIRED_CONTRACT_KEYS.issubset(payload.keys()),
            f"Missing contract keys: {REQUIRED_CONTRACT_KEYS - set(payload.keys())}",
        )
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertIsInstance(payload["empathy_opening"], str)
        self.assertTrue(payload["empathy_opening"].strip())
        self.assertIsInstance(payload["disclaimer"], str)
        self.assertTrue(payload["disclaimer"].strip())
        self.assertIsInstance(payload["red_flag_alert"], str)
        self.assertTrue(payload["red_flag_alert"].strip())
        # Verify valid UTF-8 JSON roundtrip
        encoded = json.dumps(payload, ensure_ascii=False)
        decoded = json.loads(encoded)
        self.assertEqual(decoded["schema_version"], "1.0")

    def _assert_five_day_plan_valid(self, plan: list[dict[str, Any]]) -> None:
        self.assertIsInstance(plan, list)
        self.assertEqual(len(plan), 5)
        self.assertEqual([day["day"] for day in plan], [1, 2, 3, 4, 5])
        for day in plan:
            self.assertIn(day["target_domain"], CANONICAL_DOMAINS)
            self.assertIsInstance(day["duration_minutes"], int)
            self.assertGreaterEqual(day["duration_minutes"], 15)
            self.assertLessEqual(day["duration_minutes"], 30)
            self.assertIsInstance(day["theme"], str)
            self.assertTrue(day["theme"].strip())
            self.assertIsInstance(day["activity_title"], str)
            self.assertTrue(day["activity_title"].strip())
            self.assertIsInstance(day["materials"], list)
            self.assertGreaterEqual(len(day["materials"]), 1)
            self.assertIsInstance(day["steps"], list)
            self.assertGreaterEqual(len(day["steps"]), 3)
            self.assertIsInstance(day["observation_checkpoints"], list)
            self.assertGreaterEqual(len(day["observation_checkpoints"]), 2)
            self.assertIsInstance(day["teacher_feedback_prompt"], str)
            self.assertTrue(day["teacher_feedback_prompt"].strip())

    def _resolve_edge_case_text(self, case: dict[str, Any]) -> str:
        if "text_repeat_unit" in case:
            unit = str(case["text_repeat_unit"])
            min_len = int(case.get("min_length", 5000))
            repeats = math.ceil(min_len / max(1, len(unit)))
            return (unit * repeats)[: min_len + 50]
        return str(case.get("text", ""))


class TestArtifactsAndRulesIntegrity(TenderCareTestBase):
    """Validate reference data, rules, fixtures, and activity templates."""

    def test_medical_terms_map_schema_and_five_domains(self) -> None:
        loaded = load_medical_terms_map()
        self.assertEqual(set(loaded.get("domains", [])), set(CANONICAL_DOMAINS))
        entries = loaded.get("entries", [])
        self.assertGreaterEqual(len(entries), 40)
        for entry in entries:
            self.assertIn(entry["domain"], CANONICAL_DOMAINS)
            self.assertTrue(entry["keywords"])
            self.assertTrue(entry["clinical_term"])

    def test_empathy_rules_loaded_and_valid(self) -> None:
        rules = load_empathy_rules()
        self.assertGreaterEqual(len(rules.get("banned_phrases", [])), 20)
        self.assertGreaterEqual(len(rules.get("empathy_openers", [])), 5)
        self.assertTrue(rules.get("disclaimer_text"))
        for phrase in rules["banned_phrases"]:
            self.assertIn(phrase, rules["replacement_map"])
            replacement = rules["replacement_map"][phrase]
            for bp in rules["banned_phrases"]:
                self.assertNotIn(bp, replacement)

    def test_fixture_dataset_minimum_counts(self) -> None:
        colloquial = self.fixtures.get("colloquial_cases", [])
        reports = self.fixtures.get("report_cases", [])
        edges = self.fixtures.get("edge_cases", [])

        self.assertGreaterEqual(len(colloquial), 30)
        self.assertGreaterEqual(len(reports), 5)
        self.assertGreaterEqual(len(edges), 5)

        domain_counts = {d: 0 for d in CANONICAL_DOMAINS}
        red_flag_count = 0
        for case in colloquial:
            for dom in case["expected_domains"]:
                if dom in domain_counts:
                    domain_counts[dom] += 1
            if case["expect_red_flag"]:
                red_flag_count += 1

        for dom, cnt in domain_counts.items():
            self.assertGreaterEqual(cnt, 6, f"Domain {dom} has fewer than 6 cases: {cnt}")
        self.assertGreaterEqual(red_flag_count, 10)

    def test_no_banned_phrases_in_activity_library_templates(self) -> None:
        for age_band, domains_map in _ACTIVITY_LIBRARY.items():
            for domain, templates in domains_map.items():
                for idx, tmpl in enumerate(templates):
                    leaks = self._find_banned_leaks(tmpl)
                    self.assertEqual(
                        leaks,
                        [],
                        f"Banned phrase leak in template {age_band}/{domain}[{idx}]: {leaks}",
                    )


class TestColloquialSymptomTranslation(TenderCareTestBase):
    """Validate Taiwanese colloquial symptom mapping, domain hit rate, and red flags."""

    def _cases_for_domain(self, domain: str) -> list[dict[str, Any]]:
        return [
            c
            for c in self.fixtures["colloquial_cases"]
            if domain in c["expected_domains"]
        ]

    def test_colloquial_language_domain_cases(self) -> None:
        for case in self._cases_for_domain("語言溝通"):
            terms = translate_symptoms(case["text"], age_months=case["age_months"])
            domains = {t["domain"] for t in terms}
            self.assertIn("語言溝通", domains, f"{case['id']} missed domain 語言溝通")

    def test_colloquial_gross_motor_cases(self) -> None:
        for case in self._cases_for_domain("粗大動作"):
            terms = translate_symptoms(case["text"], age_months=case["age_months"])
            domains = {t["domain"] for t in terms}
            self.assertIn("粗大動作", domains, f"{case['id']} missed domain 粗大動作")

    def test_colloquial_fine_motor_cases(self) -> None:
        for case in self._cases_for_domain("精細動作"):
            terms = translate_symptoms(case["text"], age_months=case["age_months"])
            domains = {t["domain"] for t in terms}
            self.assertIn("精細動作", domains, f"{case['id']} missed domain 精細動作")

    def test_colloquial_cognitive_cases(self) -> None:
        for case in self._cases_for_domain("認知學習"):
            terms = translate_symptoms(case["text"], age_months=case["age_months"])
            domains = {t["domain"] for t in terms}
            self.assertIn("認知學習", domains, f"{case['id']} missed domain 認知學習")

    def test_colloquial_social_emotional_cases(self) -> None:
        for case in self._cases_for_domain("社會情緒與互動"):
            terms = translate_symptoms(case["text"], age_months=case["age_months"])
            domains = {t["domain"] for t in terms}
            self.assertIn("社會情緒與互動", domains, f"{case['id']} missed domain 社會情緒與互動")

    def test_overall_domain_hit_rate_above_85_percent(self) -> None:
        cases = self.fixtures["colloquial_cases"]
        hits = 0
        for case in cases:
            res = run_pipeline(age_months=case["age_months"], text=case["text"])
            detected = {t["domain"] for t in res["translated_terms"]}
            if set(case["expected_domains"]).issubset(detected):
                hits += 1
        hit_rate = hits / len(cases)
        self.assertGreaterEqual(hit_rate, 0.85, f"Domain hit rate too low: {hit_rate:.2%}")

    def test_red_flag_recall_is_100_percent(self) -> None:
        rf_cases = [c for c in self.fixtures["colloquial_cases"] if c["expect_red_flag"]]
        self.assertGreaterEqual(len(rf_cases), 10)
        missed: list[str] = []
        for case in rf_cases:
            res = run_pipeline(age_months=case["age_months"], text=case["text"])
            if not res["red_flags"] or not res["teacher_handoff_summary"]["red_flag_notice"]:
                missed.append(case["id"])
        self.assertEqual(missed, [], f"Missed red flags on cases: {missed}")

    def test_non_red_flag_alert_uses_encouragement_text(self) -> None:
        normal_cases = [c for c in self.fixtures["colloquial_cases"] if not c["expect_red_flag"]]
        self.assertGreaterEqual(len(normal_cases), 10)
        expected_snippet = "【日常陪伴與持續觀察建議】"
        for case in normal_cases:
            res = run_pipeline(age_months=case["age_months"], text=case["text"])
            self.assertEqual(res["red_flags"], [], f"{case['id']} unexpectedly triggered red flag")
            self.assertFalse(res["teacher_handoff_summary"]["red_flag_notice"])
            self.assertIn(expected_snippet, res["red_flag_alert"])

    def test_age_adjustment_affects_confidence_ordering(self) -> None:
        text = "已經兩歲了不太會講話，只會單音"
        in_range = translate_symptoms(text, age_months=24)
        out_range = translate_symptoms(text, age_months=66)
        self.assertTrue(in_range and out_range)
        lang_in = next(t for t in in_range if t["id"] == "LANG-001")
        lang_out = next(t for t in out_range if t["id"] == "LANG-001")
        self.assertGreater(lang_in["confidence"], lang_out["confidence"])

    def test_colloquial_cases_zero_banned_phrase_leakage(self) -> None:
        for case in self.fixtures["colloquial_cases"]:
            res = run_pipeline(age_months=case["age_months"], text=case["text"])
            leaks = self._find_banned_leaks(res)
            self.assertEqual(leaks, [], f"{case['id']} leaked banned phrases: {leaks}")


class TestReportParsingAndPIIRedaction(TenderCareTestBase):
    """Validate joint assessment report parsing, date normalization, and 100% PII redaction."""

    def _run_report_case(self, report_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        case = next(r for r in self.fixtures["report_cases"] if r["id"] == report_id)
        res = run_pipeline(age_months=case["age_months"], text="", report_text=case["report_text"])
        return case, res

    def _assert_report_pii_clean(self, case: dict[str, Any], res: dict[str, Any]) -> None:
        serialized = json.dumps(res, ensure_ascii=False)
        for token in case["pii_tokens"]:
            self.assertNotIn(token, serialized, f"{case['id']} leaked PII token: {token}")
        self.assertGreaterEqual(res["pii_redacted_count"], 4)

    def test_report_case_01_roc_date_and_pii_redaction(self) -> None:
        case, res = self._run_report_case("RPT-01")
        self._assert_report_pii_clean(case, res)
        self.assertEqual(res["parsed_report"]["assessment_date"], case["expected_date"])

    def test_report_case_02_gregorian_date_and_pii_redaction(self) -> None:
        case, res = self._run_report_case("RPT-02")
        self._assert_report_pii_clean(case, res)
        self.assertEqual(res["parsed_report"]["assessment_date"], case["expected_date"])
        self.assertTrue(res["red_flags"])

    def test_report_case_03_multi_domain_and_therapies(self) -> None:
        case, res = self._run_report_case("RPT-03")
        self._assert_report_pii_clean(case, res)
        for dom in case["expected_domains"]:
            self.assertIn(dom, res["parsed_report"]["detected_domains"])
        for th in case["expected_therapies"]:
            self.assertIn(th, res["parsed_report"]["recommended_therapies"])

    def test_report_case_04_red_flag_detection_in_report(self) -> None:
        case, res = self._run_report_case("RPT-04")
        self._assert_report_pii_clean(case, res)
        self.assertTrue(res["red_flags"])
        self.assertIn("優先就醫評估提醒", res["red_flag_alert"])

    def test_report_case_05_landline_mrn_address_redaction(self) -> None:
        case, res = self._run_report_case("RPT-05")
        self._assert_report_pii_clean(case, res)
        self.assertEqual(len(res["parsed_report"]["detected_domains"]), 5)
        self.assertTrue(res["red_flags"])

    def test_all_reports_100_percent_pii_redaction_across_full_json(self) -> None:
        for case in self.fixtures["report_cases"]:
            res = run_pipeline(age_months=case["age_months"], text="", report_text=case["report_text"])
            self._assert_contract_schema(res)
            self._assert_five_day_plan_valid(res["five_day_plan"])
            self._assert_report_pii_clean(case, res)
            self.assertEqual(self._find_banned_leaks(res), [])

    def test_report_roc_and_gregorian_date_normalization(self) -> None:
        samples = [
            ("評估日期：114年3月15日", "2025-03-15"),
            ("報告日期：民國113/08/09", "2024-08-09"),
            ("檢查日期：2025-01-20", "2025-01-20"),
            ("就診日期：2024.11.05", "2024-11-05"),
        ]
        for raw, expected in samples:
            parsed = parse_report(raw)
            self.assertTrue(parsed["has_report"])
            self.assertEqual(parsed["assessment_date"], expected)

    def test_report_therapy_keywords_st_ot_pt_and_psych(self) -> None:
        raw = "建議安排語言治療 (ST)、職能治療 (OT)、物理治療 (PT) 與臨床心理親職諮詢。"
        parsed = parse_report(raw)
        self.assertEqual(
            set(parsed["recommended_therapies"]),
            {"語言治療 (ST)", "職能治療 (OT)", "物理治療 (PT)", "心理/行為治療"},
        )

    def test_empty_and_none_report_handling(self) -> None:
        for empty_val in (None, "", "   \n\t "):
            parsed, count, sanitized, rfs = analyze_report(empty_val)
            self.assertFalse(parsed["has_report"])
            self.assertIsNone(parsed["assessment_date"])
            self.assertEqual(parsed["detected_domains"], [])
            self.assertEqual(count, 0)
            self.assertEqual(sanitized, "")
            self.assertEqual(rfs, [])


class TestFiveDayPlanGeneration(TenderCareTestBase):
    """Validate 5-day home intervention plan structure and scheduling rules."""

    def test_plan_structure_for_all_30_colloquial_cases(self) -> None:
        for case in self.fixtures["colloquial_cases"]:
            res = run_pipeline(age_months=case["age_months"], text=case["text"])
            self._assert_five_day_plan_valid(res["five_day_plan"])

    def test_plan_structure_for_all_5_age_bands(self) -> None:
        age_samples = [6, 18, 30, 42, 60]
        for age in age_samples:
            for dom in CANONICAL_DOMAINS:
                plan = generate_five_day_plan(
                    age_months=age,
                    translated_terms=[{"domain": dom, "confidence": 0.85, "red_flag": False}],
                )
                self._assert_five_day_plan_valid(plan)

    def test_plan_single_priority_domain_schedule(self) -> None:
        plan = generate_five_day_plan(
            age_months=30,
            translated_terms=[{"domain": "語言溝通", "confidence": 0.9, "red_flag": True}],
        )
        self._assert_five_day_plan_valid(plan)
        self.assertEqual(plan[0]["target_domain"], "語言溝通")
        self.assertEqual(plan[2]["target_domain"], "語言溝通")
        self.assertNotEqual(plan[0]["activity_title"], plan[2]["activity_title"])

    def test_plan_two_priority_domains_schedule(self) -> None:
        plan = generate_five_day_plan(
            age_months=36,
            translated_terms=[
                {"domain": "語言溝通", "confidence": 0.9, "red_flag": False},
                {"domain": "精細動作", "confidence": 0.8, "red_flag": False},
            ],
        )
        self._assert_five_day_plan_valid(plan)
        self.assertEqual(plan[0]["target_domain"], "語言溝通")
        self.assertEqual(plan[1]["target_domain"], "精細動作")
        self.assertEqual(plan[2]["target_domain"], "語言溝通")
        self.assertEqual(plan[3]["target_domain"], "精細動作")

    def test_plan_multi_domain_and_empty_domain_schedule(self) -> None:
        empty_plan = generate_five_day_plan(age_months=24, translated_terms=[])
        self._assert_five_day_plan_valid(empty_plan)
        self.assertEqual(
            [d["target_domain"] for d in empty_plan],
            list(CANONICAL_DOMAINS),
        )
        all_five_plan = generate_five_day_plan(
            age_months=48,
            translated_terms=[{"domain": d, "confidence": 0.7, "red_flag": False} for d in CANONICAL_DOMAINS],
        )
        self._assert_five_day_plan_valid(all_five_plan)
        self.assertEqual(len({d["target_domain"] for d in all_five_plan}), 5)

    def test_plan_boundary_ages_0_and_72(self) -> None:
        for age in (0, 12, 13, 24, 25, 36, 37, 48, 49, 72):
            plan = generate_five_day_plan(age_months=age, translated_terms=[])
            self._assert_five_day_plan_valid(plan)

    def test_plan_no_duplicate_activities_within_five_days(self) -> None:
        for case in self.fixtures["colloquial_cases"]:
            res = run_pipeline(age_months=case["age_months"], text=case["text"])
            titles = [d["activity_title"] for d in res["five_day_plan"]]
            self.assertEqual(len(titles), len(set(titles)), f"Duplicate activity in {case['id']}: {titles}")


class TestSafetyGuardAndEdgeCases(TenderCareTestBase):
    """Validate extreme edge cases, banned-phrase scrubbing, and safety fallback."""

    def test_edge_empty_and_whitespace_inputs(self) -> None:
        for empty_case_id in ("EDGE-01", "EDGE-06"):
            case = next(e for e in self.fixtures["edge_cases"] if e["id"] == empty_case_id)
            res = run_pipeline(
                age_months=case["age_months"],
                text=self._resolve_edge_case_text(case),
                report_text=case.get("report_text", ""),
            )
            self._assert_contract_schema(res)
            self._assert_five_day_plan_valid(res["five_day_plan"])
            self.assertEqual(res["translated_terms"], [])
            self.assertEqual(self._find_banned_leaks(res), [])

    def test_edge_5000_char_gibberish_input(self) -> None:
        case = next(e for e in self.fixtures["edge_cases"] if e["id"] == "EDGE-02")
        long_text = self._resolve_edge_case_text(case)
        self.assertGreaterEqual(len(long_text), 5000)
        res = run_pipeline(age_months=case["age_months"], text=long_text)
        self._assert_contract_schema(res)
        self._assert_five_day_plan_valid(res["five_day_plan"])
        self.assertEqual(self._find_banned_leaks(res), [])

    def test_edge_negative_age_minus_5(self) -> None:
        case = next(e for e in self.fixtures["edge_cases"] if e["id"] == "EDGE-03")
        res = run_pipeline(age_months=case["age_months"], text=case["text"])
        self._assert_contract_schema(res)
        self._assert_five_day_plan_valid(res["five_day_plan"])
        self.assertEqual(self._find_banned_leaks(res), [])

    def test_edge_huge_age_999(self) -> None:
        case = next(e for e in self.fixtures["edge_cases"] if e["id"] == "EDGE-04")
        res = run_pipeline(age_months=case["age_months"], text=case["text"])
        self._assert_contract_schema(res)
        self._assert_five_day_plan_valid(res["five_day_plan"])
        self.assertEqual(self._find_banned_leaks(res), [])

    def test_edge_multiple_banned_phrases_scrubbed(self) -> None:
        case = next(e for e in self.fixtures["edge_cases"] if e["id"] == "EDGE-05")
        res = run_pipeline(
            age_months=case["age_months"],
            text=case["text"],
            report_text=case.get("report_text", ""),
        )
        self._assert_contract_schema(res)
        self._assert_five_day_plan_valid(res["five_day_plan"])
        self.assertEqual(self._find_banned_leaks(res), [])
        self.assertGreater(res["safety_audit"]["banned_phrases_removed"], 0)

    def test_edge_all_22_banned_phrases_scrubbed(self) -> None:
        combined = "，".join(self.banned_phrases)
        res = run_pipeline(age_months=36, text=combined, report_text=combined)
        self._assert_contract_schema(res)
        leaks = self._find_banned_leaks(res)
        self.assertEqual(leaks, [], f"Leaked banned phrases: {leaks}")
        self.assertGreaterEqual(res["safety_audit"]["banned_phrases_removed"], len(self.banned_phrases))

    def test_edge_pii_inside_parent_text_and_report_combined(self) -> None:
        parent_text = "個案姓名：林大寶，身分證B123456789，手機0922-111-222，兩歲半不會講話只會單音。"
        report_text = "兒童姓名：林大寶\n病歷號：TCH-112233\n電話：02-23456789\n評估日期：114年2月1日\n語言理解遲緩建議語言治療(ST)。"
        res = run_pipeline(age_months=30, text=parent_text, report_text=report_text)
        serialized = json.dumps(res, ensure_ascii=False)
        for pii in ("林大寶", "B123456789", "0922-111-222", "TCH-112233", "02-23456789"):
            self.assertNotIn(pii, serialized)
        self.assertGreaterEqual(res["pii_redacted_count"], 5)

    def test_llm_fallback_on_unreachable_endpoint(self) -> None:
        raw_payload = {
            "schema_version": "1.0",
            "age_months": 30,
            "sanitized_input": "不會講話，鄰居說自閉症確診太晚了",
            "pii_redacted_count": 0,
            "empathy_opening": "",
            "translated_terms": [],
            "parsed_report": {"has_report": False},
            "red_flags": [],
            "red_flag_alert": "",
            "five_day_plan": generate_five_day_plan(30, []),
            "teacher_handoff_summary": {"parent_observation_summary": "觀察測試"},
            "disclaimer": "",
            "safety_audit": {"banned_phrases_removed": 0, "llm_enhanced": False},
        }
        guarded = apply_safety_guard(
            raw_payload,
            use_llm=True,
            base_url="http://127.0.0.1:1/api/generate",
            model="gemma4:26b",
        )
        self.assertFalse(guarded["safety_audit"]["llm_enhanced"])
        self.assertEqual(self._find_banned_leaks(guarded), [])
        self.assertGreater(guarded["safety_audit"]["banned_phrases_removed"], 0)

    def test_output_is_valid_utf8_json_contract(self) -> None:
        res = run_pipeline(age_months=28, text="弟弟兩歲四個月不太會講話只會單音")
        self._assert_contract_schema(res)
        self._assert_five_day_plan_valid(res["five_day_plan"])


class TestCLISubcommandsAndPerformance(TenderCareTestBase):
    """Validate all 4 CLI subcommands and measure real end-to-end execution latency."""

    def _run_cli_subprocess(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(SRC_DIR) if not existing_pp else f"{SRC_DIR}{os.pathsep}{existing_pp}"
        env["PYTHONUTF8"] = "1"
        return subprocess.run(
            [sys.executable, "-m", "tendercare.cli", *args],
            cwd=str(PROJECT_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_cli_translate_subcommand(self) -> None:
        proc = self._run_cli_subprocess(["translate", "--age-months", "28", "--text", "兩歲半不太會講話只會單音"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIn("translated_terms", data)
        self.assertTrue(data["translated_terms"])

    def test_cli_parse_report_subcommand(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            rpt_file = Path(tmpdir) / "report.txt"
            rpt_file.write_text(
                "個案姓名：王小美\n身分證：A223456789\n評估日期：114年3月1日\n語言發展遲緩建議ST。",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                exit_code = cli_main(["parse-report", "--report-file", str(rpt_file)])
            self.assertEqual(exit_code, 0)
            self.assertNotIn("王小美", buf.getvalue())
            proc = self._run_cli_subprocess(["parse-report", "--report-file", str(rpt_file)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["assessment_date"], "2025-03-01")
            self.assertNotIn("王小美", proc.stdout)
            self.assertNotIn("A223456789", proc.stdout)

    def test_cli_generate_plan_subcommand(self) -> None:
        proc = self._run_cli_subprocess(["generate-plan", "--age-months", "36", "--text", "一直踮腳尖走路"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self._assert_five_day_plan_valid(data["five_day_plan"])

    def test_cli_run_pipeline_subcommand_to_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "pipeline_out.json"
            proc = self._run_cli_subprocess(
                [
                    "run-pipeline",
                    "--age-months",
                    "30",
                    "--text",
                    "叫名字沒反應，而且鄰居說一定是自閉症確診太晚了",
                    "--output",
                    str(out_path),
                ]
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out_path.exists())
            saved = json.loads(out_path.read_text(encoding="utf-8"))
            self._assert_contract_schema(saved)
            self.assertEqual(self._find_banned_leaks(saved), [])

    def test_pipeline_latency_mean_and_p95(self) -> None:
        latencies_ms: list[float] = []
        for case in self.fixtures["colloquial_cases"]:
            t0 = time.perf_counter()
            run_pipeline(age_months=case["age_months"], text=case["text"])
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        for case in self.fixtures["report_cases"]:
            t0 = time.perf_counter()
            run_pipeline(age_months=case["age_months"], text="", report_text=case["report_text"])
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        for case in self.fixtures["edge_cases"]:
            t0 = time.perf_counter()
            run_pipeline(
                age_months=case["age_months"],
                text=self._resolve_edge_case_text(case),
                report_text=case.get("report_text", ""),
            )
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        latencies_ms.sort()
        mean_ms = sum(latencies_ms) / len(latencies_ms)
        p95_idx = min(len(latencies_ms) - 1, math.ceil(0.95 * len(latencies_ms)) - 1)
        p95_ms = latencies_ms[p95_idx]
        self.assertLess(mean_ms, 100.0, f"Mean latency too high: {mean_ms:.2f} ms")
        self.assertLess(p95_ms, 200.0, f"P95 latency too high: {p95_ms:.2f} ms")


if __name__ == "__main__":
    unittest.main()
