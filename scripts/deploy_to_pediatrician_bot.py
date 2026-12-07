#!/usr/bin/env python3
"""Deploy tendercare-bot skill and build offline RAG knowledge base for 12-pediatrician-bot."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def _default_profile_root() -> Path:
    env_path = os.environ.get("HERMES_PROFILE_ROOT")
    if env_path:
        return Path(env_path)
    if sys.platform == "win32":
        return Path.home() / "AppData" / "Local" / "hermes" / "profiles" / "12-pediatrician-bot"
    return Path.home() / ".hermes" / "profiles" / "12-pediatrician-bot"

PROFILE_ROOT = _default_profile_root()
KB_DIR = PROFILE_ROOT / "knowledge"
SKILL_DST = PROFILE_ROOT / "skills" / "tendercare-bot"
SKILL_SRC = PROJECT_ROOT / "skill" / "tendercare-bot"

KNOWLEDGE_SOURCES = [
    PROJECT_ROOT / "artifacts" / "medical_terms_map.json",
    PROJECT_ROOT / "artifacts" / "medical_terms_map.md",
    PROJECT_ROOT / "artifacts" / "tone_and_safety_guidelines.md",
    PROJECT_ROOT / "artifacts" / "architecture_blueprint.md",
    PROJECT_ROOT / "src" / "tendercare" / "prompts" / "empathy_rules.json",
    PROJECT_ROOT / "docs" / "parent_user_guide.md",
    PROJECT_ROOT / "docs" / "teacher_therapist_handoff_template.md",
    PROJECT_ROOT / "reports" / "clinical_benchmark_report.md",
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    KB_DIR.mkdir(parents=True, exist_ok=True)
    copied_kb: list[str] = []
    for src in KNOWLEDGE_SOURCES:
        if not src.exists():
            raise FileNotFoundError(f"Missing knowledge source: {src}")
        dst = KB_DIR / src.name
        shutil.copy2(src, dst)
        copied_kb.append(str(dst))

    if SKILL_DST.exists():
        shutil.rmtree(SKILL_DST)
    shutil.copytree(SKILL_SRC, SKILL_DST)

    sys.path.insert(0, str(SKILL_DST / "scripts"))
    import rag_retriever  # type: ignore

    index_info = rag_retriever.build_index(KB_DIR, KB_DIR / "rag_index.db")
    result = {
        "status": "DEPLOYED",
        "profile_root": str(PROFILE_ROOT),
        "skill_installed_at": str(SKILL_DST),
        "knowledge_files_copied": len(copied_kb),
        "rag_index": index_info,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
