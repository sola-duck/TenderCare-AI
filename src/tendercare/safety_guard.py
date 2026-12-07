"""Empathy framing, banned-phrase safety scrubber, and optional local LLM polish.

Loads ``src/tendercare/prompts/empathy_rules.json`` using Python stdlib only.
Guarantees zero banned-phrase leakage across all output fields and safe
automatic fallback when the optional local Ollama endpoint is unavailable.
"""

from __future__ import annotations

import copy
import json
import os
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path
from typing import Any

_RULES_PATH = Path(__file__).resolve().parent / "prompts" / "empathy_rules.json"
DEFAULT_OLLAMA_URL = os.environ.get("TENDERCARE_OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
DEFAULT_OLLAMA_MODEL = os.environ.get("TENDERCARE_OLLAMA_MODEL", "gemma4:26b")


@lru_cache(maxsize=1)
def load_empathy_rules() -> dict[str, Any]:
    """Load and cache ``src/tendercare/prompts/empathy_rules.json``."""
    with _RULES_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _select_empathy_opener(payload: dict[str, Any], rules: dict[str, Any]) -> str:
    """Select an empathetic opening message matching the observation context."""
    openers: list[str] = list(rules.get("empathy_openers", []))
    if not openers:
        return "謝謝您細心記錄孩子的日常表現，我們一起把觀察化作溫和具體的陪伴步驟。"

    parsed_report = payload.get("parsed_report") or {}
    translated_terms = payload.get("translated_terms") or []

    if parsed_report.get("has_report") and len(openers) > 4:
        return openers[4]

    if translated_terms:
        top_domain = translated_terms[0].get("domain", "")
        if top_domain == "語言溝通" and len(openers) > 1:
            return openers[1]
        if top_domain in ("粗大動作", "精細動作") and len(openers) > 2:
            return openers[2]
        if top_domain == "社會情緒與互動" and len(openers) > 3:
            return openers[3]

    return openers[0]


def _build_red_flag_alert(payload: dict[str, Any], rules: dict[str, Any]) -> str:
    """Build either the urgent referral template or normal encouragement text."""
    red_flags: list[dict[str, Any]] = list(payload.get("red_flags") or [])
    if not red_flags:
        return str(
            rules.get(
                "normal_encouragement_text",
                "【日常陪伴與持續觀察建議】目前未出現高風險發展警訊，建議持續居家親子陪伴並觀察變化。",
            )
        )

    terms: list[str] = []
    specialists: list[str] = []
    for rf in red_flags:
        term = str(rf.get("clinical_term", "")).strip()
        if term and term not in terms:
            terms.append(term)
        for spec in rf.get("recommended_specialist", []):
            spec_str = str(spec).strip()
            if spec_str and spec_str not in specialists:
                specialists.append(spec_str)

    if not specialists:
        specialists = ["小兒神經科", "復健科", "兒童心智科"]

    template = str(
        rules.get(
            "red_flag_referral_template",
            "【優先就醫評估提醒】觀察中出現需優先關注的發展訊號（{red_flag_terms}），建議儘早預約「{specialists}」進行專業評估。",
        )
    )
    return template.format(
        red_flag_terms="、".join(terms) if terms else "優先關注發展訊號",
        specialists="、".join(specialists),
    )


def _scrub_text(
    text: str,
    sorted_banned: list[str],
    replacement_map: dict[str, str],
) -> tuple[str, int]:
    """Replace all banned phrases in a string and return (clean_text, replacements)."""
    if not text:
        return text, 0

    cleaned = text
    total_removed = 0
    for phrase in sorted_banned:
        if phrase in cleaned:
            count = cleaned.count(phrase)
            replacement = replacement_map.get(phrase, "建議由專業團隊進一步評估")
            cleaned = cleaned.replace(phrase, replacement)
            total_removed += count
    return cleaned, total_removed


def _scrub_recursive(
    node: Any,
    sorted_banned: list[str],
    replacement_map: dict[str, str],
) -> tuple[Any, int]:
    """Recursively scan dicts/lists/strings and scrub any banned phrases."""
    if isinstance(node, str):
        return _scrub_text(node, sorted_banned, replacement_map)
    if isinstance(node, list):
        total = 0
        cleaned_list = []
        for item in node:
            cleaned_item, count = _scrub_recursive(item, sorted_banned, replacement_map)
            cleaned_list.append(cleaned_item)
            total += count
        return cleaned_list, total
    if isinstance(node, dict):
        total = 0
        cleaned_dict: dict[str, Any] = {}
        for key, val in node.items():
            cleaned_val, count = _scrub_recursive(val, sorted_banned, replacement_map)
            cleaned_dict[key] = cleaned_val
            total += count
        return cleaned_dict, total
    return node, 0


def enhance_with_local_llm(
    payload: dict[str, Any],
    base_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_OLLAMA_MODEL,
) -> tuple[dict[str, Any], bool]:
    """Optionally polish empathetic narrative fields via local Ollama.

    Uses ``urllib.request`` with a 15s timeout and silently falls back to the
    deterministic payload (``llm_enhanced=False``) on any connection or parse error.
    """
    updated = copy.deepcopy(payload)
    summary_obj = updated.get("teacher_handoff_summary") or {}
    current_opening = str(updated.get("empathy_opening", ""))
    current_obs_summary = str(summary_obj.get("parent_observation_summary", ""))

    prompt = (
        "你是台灣早期療育親子溝通輔助員。請在不改變任何醫學事實、不做醫療診斷、"
        "不使用「確診、自閉症確診、一定是遲緩、太晚了、沒救了、處方」等禁語的前提下，"
        "用溫暖、支持性的繁體中文微調以下兩段文字，並只輸出合法 JSON 物件：\n"
        f'{{"empathy_opening": {json.dumps(current_opening, ensure_ascii=False)}, '
        f'"parent_observation_summary": {json.dumps(current_obs_summary, ensure_ascii=False)}}}'
    )

    body = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        },
        ensure_ascii=False,
    ).encode("utf-8")

    req = urllib.request.Request(
        base_url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
        outer = json.loads(raw)
        response_text = outer.get("response", "")
        if not isinstance(response_text, str) or not response_text.strip():
            return payload, False
        polished = json.loads(response_text)
        if not isinstance(polished, dict):
            return payload, False

        new_opening = polished.get("empathy_opening")
        new_summary = polished.get("parent_observation_summary")
        if isinstance(new_opening, str) and new_opening.strip():
            updated["empathy_opening"] = new_opening.strip()
        if isinstance(new_summary, str) and new_summary.strip() and isinstance(summary_obj, dict):
            summary_obj["parent_observation_summary"] = new_summary.strip()
            updated["teacher_handoff_summary"] = summary_obj
        return updated, True
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
        return payload, False


def apply_safety_guard(
    payload: dict[str, Any],
    use_llm: bool = False,
    base_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_OLLAMA_MODEL,
) -> dict[str, Any]:
    """Assemble empathy opening, red-flag alert, disclaimer, and scrub all banned phrases."""
    rules = load_empathy_rules()
    working = copy.deepcopy(payload)

    if not working.get("empathy_opening"):
        working["empathy_opening"] = _select_empathy_opener(working, rules)

    working["red_flag_alert"] = _build_red_flag_alert(working, rules)
    working["disclaimer"] = str(rules.get("disclaimer_text", ""))

    llm_enhanced = False
    if use_llm:
        working, llm_enhanced = enhance_with_local_llm(working, base_url=base_url, model=model)

    banned_phrases: list[str] = [str(p) for p in rules.get("banned_phrases", []) if p]
    # Replace longer banned phrases first so compound phrases take precedence.
    sorted_banned = sorted(banned_phrases, key=len, reverse=True)
    replacement_map: dict[str, str] = {
        str(k): str(v) for k, v in (rules.get("replacement_map") or {}).items()
    }

    cleaned, removed_count = _scrub_recursive(working, sorted_banned, replacement_map)
    cleaned["safety_audit"] = {
        "banned_phrases_removed": removed_count,
        "llm_enhanced": llm_enhanced,
    }
    return cleaned
