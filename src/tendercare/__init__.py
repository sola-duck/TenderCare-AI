"""TenderCare-AI core early-intervention assistance package."""

from __future__ import annotations

from typing import Any

from .plan_generator import generate_five_day_plan
from .report_parser import analyze_report, parse_report, sanitize_pii
from .safety_guard import apply_safety_guard, enhance_with_local_llm, load_empathy_rules
from .symptom_translator import load_medical_terms_map, translate_symptoms

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "analyze_report",
    "apply_safety_guard",
    "enhance_with_local_llm",
    "generate_five_day_plan",
    "load_empathy_rules",
    "load_medical_terms_map",
    "parse_report",
    "run_pipeline",
    "sanitize_pii",
    "translate_symptoms",
]


def __getattr__(name: str) -> Any:
    """Lazily expose run_pipeline without pre-importing cli during ``python -m``."""
    if name == "run_pipeline":
        from .cli import run_pipeline

        return run_pipeline
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
