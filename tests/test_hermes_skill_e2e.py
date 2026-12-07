"""End-to-end tests for the TenderCare-AI Hermes Skill (``tendercare-bot``).

Compatible with both ``python -m unittest discover -s tests -v`` and direct
execution via ``python tests/test_hermes_skill_e2e.py``.
Actually executes ``skill/tendercare-bot/scripts/run_tendercare.py`` from outside
the repository root across 3 realistic parent/teacher scenarios and persists
evidence artifacts under ``reports/e2e_samples/``.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = PROJECT_ROOT / "skill" / "tendercare-bot"
SKILL_MD_PATH = SKILL_DIR / "SKILL.md"
WRAPPER_SCRIPT_PATH = SKILL_DIR / "scripts" / "run_tendercare.py"
RULES_PATH = PROJECT_ROOT / "src" / "tendercare" / "prompts" / "empathy_rules.json"
SAMPLES_DIR = PROJECT_ROOT / "reports" / "e2e_samples"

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

REQUIRED_HANDOFF_KEYS = {
    "child_age_months",
    "primary_domains",
    "parent_observation_summary",
    "clinical_terms_for_discussion",
    "red_flag_notice",
    "home_practice_focus",
}


def _parse_frontmatter_stdlib(markdown_text: str) -> dict[str, str]:
    """Parse minimal YAML frontmatter key/value pairs using Python stdlib only."""
    text = markdown_text.lstrip("\ufeff")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return {}
    result: dict[str, str] = {}
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        result[key.strip()] = value.strip().strip("\"'")
    return result


class TestHermesSkillE2E(unittest.TestCase):
    """End-to-end validation of Hermes Skill packaging and 3 real scenarios."""

    banned_phrases: list[str]

    @classmethod
    def setUpClass(cls) -> None:
        SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
        with RULES_PATH.open("r", encoding="utf-8") as fh:
            rules = json.load(fh)
        cls.banned_phrases = [str(p) for p in rules.get("banned_phrases", []) if p]

    def _run_skill_wrapper(
        self,
        *,
        age_months: int,
        text: str,
        report_text: str = "",
        output_format: str = "both",
        output_json: Path | None = None,
        output_md: Path | None = None,
        cwd: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        cmd: list[str] = [
            sys.executable,
            str(WRAPPER_SCRIPT_PATH),
            "--age-months",
            str(age_months),
            "--text",
            text,
            "--format",
            output_format,
        ]
        if report_text:
            cmd.extend(["--report-text", report_text])
        if output_json is not None:
            cmd.extend(["--output-json", str(output_json)])
        if output_md is not None:
            cmd.extend(["--output-md", str(output_md)])

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            cmd,
            cwd=cwd or tempfile.gettempdir(),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def _assert_zero_banned_phrases(self, content: str, label: str) -> None:
        leaked = [phrase for phrase in self.banned_phrases if phrase in content]
        self.assertEqual(
            leaked,
            [],
            f"Banned phrases leaked in {label}: {leaked}",
        )

    def _assert_common_json_and_md_contract(
        self,
        json_path: Path,
        md_path: Path,
        expected_age_months: int,
    ) -> tuple[dict[str, Any], str]:
        self.assertTrue(json_path.is_file(), f"Missing JSON output: {json_path}")
        self.assertTrue(md_path.is_file(), f"Missing Markdown output: {md_path}")

        json_raw = json_path.read_text(encoding="utf-8")
        md_raw = md_path.read_text(encoding="utf-8")

        payload = json.loads(json_raw)
        self.assertTrue(
            REQUIRED_CONTRACT_KEYS.issubset(payload.keys()),
            f"Missing keys: {REQUIRED_CONTRACT_KEYS - set(payload.keys())}",
        )
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["age_months"], expected_age_months)
        self.assertTrue(str(payload["empathy_opening"]).strip())
        self.assertTrue(str(payload["red_flag_alert"]).strip())
        self.assertTrue(str(payload["disclaimer"]).strip())

        plan = payload["five_day_plan"]
        self.assertIsInstance(plan, list)
        self.assertEqual(len(plan), 5)
        self.assertEqual([d["day"] for d in plan], [1, 2, 3, 4, 5])
        for day in plan:
            self.assertGreaterEqual(day["duration_minutes"], 15)
            self.assertLessEqual(day["duration_minutes"], 30)
            self.assertGreaterEqual(len(day["steps"]), 3)
            self.assertGreaterEqual(len(day["observation_checkpoints"]), 2)
            self.assertIn(f"Day {day['day']}", md_raw)
            self.assertIn(day["activity_title"], md_raw)

        handoff = payload["teacher_handoff_summary"]
        self.assertTrue(REQUIRED_HANDOFF_KEYS.issubset(handoff.keys()))
        self.assertEqual(handoff["child_age_months"], expected_age_months)
        self.assertEqual(len(handoff["home_practice_focus"]), 5)

        self.assertIn("溫暖開場與同理支持", md_raw)
        self.assertIn("五日居家親子互動計畫表", md_raw)
        self.assertIn("親師溝通摘要卡", md_raw)
        self.assertIn("【醫療免責聲明】", md_raw)

        self._assert_zero_banned_phrases(json_raw, str(json_path))
        self._assert_zero_banned_phrases(md_raw, str(md_path))
        return payload, md_raw

    def test_skill_markdown_frontmatter_and_structure(self) -> None:
        self.assertTrue(SKILL_MD_PATH.is_file(), f"SKILL.md not found at {SKILL_MD_PATH}")
        self.assertTrue(WRAPPER_SCRIPT_PATH.is_file(), f"Wrapper script not found at {WRAPPER_SCRIPT_PATH}")

        content = SKILL_MD_PATH.read_text(encoding="utf-8")
        frontmatter = _parse_frontmatter_stdlib(content)
        self.assertEqual(frontmatter.get("name"), "tendercare-bot")
        self.assertTrue(frontmatter.get("description"), "YAML frontmatter must include non-empty description")
        self.assertIn("觸發條件", content)
        self.assertIn("單行安全 CLI 呼叫規範", content)
        self.assertIn("親師溝通摘要卡", content)
        self.assertIn("醫療合規與隱私保護鐵則", content)

    def test_wrapper_stdout_modes_from_external_cwd(self) -> None:
        json_proc = self._run_skill_wrapper(
            age_months=24,
            text="孩子兩歲最近很愛指著繪本問這是什麼",
            output_format="json",
            cwd=tempfile.gettempdir(),
        )
        self.assertEqual(json_proc.returncode, 0, msg=json_proc.stderr)
        parsed = json.loads(json_proc.stdout)
        self.assertEqual(parsed["age_months"], 24)
        self.assertEqual(len(parsed["five_day_plan"]), 5)

        md_proc = self._run_skill_wrapper(
            age_months=24,
            text="孩子兩歲最近很愛指著繪本問這是什麼",
            output_format="markdown",
            cwd=tempfile.gettempdir(),
        )
        self.assertEqual(md_proc.returncode, 0, msg=md_proc.stderr)
        self.assertTrue(md_proc.stdout.startswith("# TenderCare-AI"))
        self._assert_zero_banned_phrases(md_proc.stdout, "stdout-markdown")

    def test_case1_language_delay_with_red_flags(self) -> None:
        json_out = SAMPLES_DIR / "case1_language_redflag.json"
        md_out = SAMPLES_DIR / "case1_language_redflag.md"
        parent_text = (
            "小孩兩歲半還不太會講話，叫他名字常常沒反應，只喜歡一直轉輪子，我很擔心他是不是太晚了"
        )

        proc = self._run_skill_wrapper(
            age_months=30,
            text=parent_text,
            output_format="both",
            output_json=json_out,
            output_md=md_out,
            cwd=tempfile.gettempdir(),
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        payload, md_raw = self._assert_common_json_and_md_contract(
            json_out, md_out, expected_age_months=30
        )
        self.assertGreaterEqual(len(payload["red_flags"]), 2)
        self.assertTrue(payload["teacher_handoff_summary"]["red_flag_notice"])
        self.assertIn("【優先就醫評估提醒】", payload["red_flag_alert"])
        self.assertIn("【優先就醫評估提醒】", md_raw)
        self.assertIn("就醫前準備三件事", md_raw)

        domains = {t["domain"] for t in payload["translated_terms"]}
        self.assertIn("語言溝通", domains)
        self.assertIn("社會情緒與互動", domains)
        self.assertGreaterEqual(payload["safety_audit"]["banned_phrases_removed"], 1)

    def test_case2_fine_motor_with_pii_report(self) -> None:
        json_out = SAMPLES_DIR / "case2_fine_motor_report.json"
        md_out = SAMPLES_DIR / "case2_fine_motor_report.md"
        parent_text = "孩子四歲拿湯匙一直掉，還不會握筆畫圈，擔心精細動作跟不上同儕"
        raw_pii_tokens = ["陳小宇", "TC20260412", "0912-345-678", "A123456789"]
        report_text = (
            "兒童發展聯合評估報告書\n"
            "個案姓名：陳小宇\n"
            "病歷號：TC20260412\n"
            "聯絡電話：0912-345-678\n"
            "身分證字號：A123456789\n"
            "評估日期：2026年11月18日\n"
            "評估摘要：精細動作手眼協調與握筆控制偏弱，表達性語言詞彙量待擴充，"
            "建議安排職能治療 (OT) 訓練手部小肌肉與生活自理，並持續語言治療 (ST) 追蹤。"
        )

        proc = self._run_skill_wrapper(
            age_months=48,
            text=parent_text,
            report_text=report_text,
            output_format="both",
            output_json=json_out,
            output_md=md_out,
            cwd=tempfile.gettempdir(),
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        payload, md_raw = self._assert_common_json_and_md_contract(
            json_out, md_out, expected_age_months=48
        )
        parsed_report = payload["parsed_report"]
        self.assertTrue(parsed_report["has_report"])
        self.assertEqual(parsed_report["assessment_date"], "2026-11-18")
        self.assertIn("精細動作", parsed_report["detected_domains"])
        self.assertIn("職能治療 (OT)", parsed_report["recommended_therapies"])
        self.assertIn("語言治療 (ST)", parsed_report["recommended_therapies"])
        self.assertGreaterEqual(payload["pii_redacted_count"], 4)

        json_raw = json_out.read_text(encoding="utf-8")
        for token in raw_pii_tokens:
            self.assertNotIn(token, json_raw, f"Raw PII token leaked in JSON: {token}")
            self.assertNotIn(token, md_raw, f"Raw PII token leaked in Markdown: {token}")

        self.assertIn("聯評／診斷報告重點摘要", md_raw)
        self.assertIn("2026-11-18", md_raw)
        self.assertIn("職能治療 (OT)", md_raw)
        self.assertIn("語言治療 (ST)", md_raw)

    def test_case3_anxious_parent_normal_interaction_no_red_flag(self) -> None:
        json_out = SAMPLES_DIR / "case3_anxious_parent_normal.json"
        md_out = SAMPLES_DIR / "case3_anxious_parent_normal.md"
        parent_text = (
            "寶寶兩歲最近很愛問為什麼，但有時候會跟別的小朋友搶玩具，這樣算不正常嗎？需要做什麼互動？"
        )

        proc = self._run_skill_wrapper(
            age_months=24,
            text=parent_text,
            output_format="both",
            output_json=json_out,
            output_md=md_out,
            cwd=tempfile.gettempdir(),
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        payload, md_raw = self._assert_common_json_and_md_contract(
            json_out, md_out, expected_age_months=24
        )
        self.assertEqual(payload["red_flags"], [])
        self.assertFalse(payload["teacher_handoff_summary"]["red_flag_notice"])
        self.assertIn("【日常陪伴與持續觀察建議】", payload["red_flag_alert"])
        self.assertIn("【日常陪伴與持續觀察建議】", md_raw)
        self.assertGreaterEqual(payload["safety_audit"]["banned_phrases_removed"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
