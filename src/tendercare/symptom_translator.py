"""Parent colloquial symptom translator for TenderCare-AI.

Maps everyday Taiwanese parent descriptions into structured clinical reference
terms using ``artifacts/medical_terms_map.json`` with Python standard library only.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

_MAX_INPUT_CHARS = 10000
_TERMS_MAP_PATH = Path(__file__).resolve().parents[2] / "artifacts" / "medical_terms_map.json"

# Flexible Taiwanese parent colloquial patterns (exact phrases or token co-occurrences)
# mapped by entry ID to boost recall beyond literal keyword substrings.
_SYNONYM_PHRASES: dict[str, tuple[str, ...]] = {
    "LANG-001": (
        "不會說話",
        "不太講話",
        "都不講話",
        "都不說話",
        "講不出話",
        "沒辦法講話",
        "很少開口",
        "不會喊爸爸媽媽",
        "只會發單音",
        "詞很少",
    ),
    "LANG-002": (
        "聽不懂我們說",
        "好像聽不見",
        "叫他都不動",
        "聽指令困難",
        "完全聽不懂",
    ),
    "LANG-003": (
        "不會指東西",
        "不會比手勢",
        "不會掰掰",
        "不發出聲音",
        "沒有想要溝通",
    ),
    "LANG-004": (
        "不會造句",
        "講不成句",
        "不會講長一點",
        "只會兩個字",
        "不會連成句子",
    ),
    "LANG-005": (
        "學大人講話",
        "像鸚鵡",
        "重複別人說的話",
        "背電視台詞",
    ),
    "LANG-006": (
        "臭拎呆",
        "講話不清楚",
        "發音怪怪的",
        "聽不懂他在講什麼",
        "口齒不清",
    ),
    "LANG-007": (
        "講話結結巴巴",
        "說話一直重複",
        "話卡在嘴巴",
    ),
    "LANG-008": (
        "不會講學校的事",
        "講話沒有邏輯",
        "各說各話",
    ),
    "LANG-009": (
        "突然不會講話",
        "本來會說現在不會",
        "講話變少了",
        "語言能力倒退",
    ),
    "LANG-010": (
        "流口水不停",
        "不愛咬東西",
        "吃東西一直含著",
        "討厭硬的食物",
    ),
    "GROSS-001": (
        "頭還抬不穩",
        "脖子沒力",
        "不會坐起來",
        "趴著抬不起頭",
    ),
    "GROSS-002": (
        "全身軟綿綿",
        "腳很硬打不開",
        "肌肉張力異常",
        "身體緊繃僵硬",
    ),
    "GROSS-003": (
        "只用一邊手腳",
        "左右力氣不同",
        "一邊不太會動",
    ),
    "GROSS-004": (
        "還不會走路",
        "不敢自己走",
        "不會獨立走路",
        "走路要扶著",
    ),
    "GROSS-005": (
        "墊著腳走路",
        "腳跟不落地",
        "一直踮腳",
    ),
    "GROSS-006": (
        "不會跳躍",
        "跑步常跌倒",
        "爬樓梯很慢",
        "常平地跌倒",
    ),
    "GROSS-007": (
        "容易跌倒撞到",
        "單腳站不住",
        "平衡不好",
    ),
    "GROSS-008": (
        "丟接球不會",
        "肢體動作不協調",
        "動作很慢卡住",
    ),
    "GROSS-009": (
        "突然不會走路",
        "走路明顯退步",
        "原本會走現在沒力",
    ),
    "FINE-001": (
        "不伸手抓東西",
        "拳頭一直握著",
        "不會換手拿東西",
    ),
    "FINE-002": (
        "不會兩指捏",
        "抓不起小東西",
        "捏不起來",
    ),
    "FINE-003": (
        "積木疊不高",
        "不會一頁一頁翻書",
        "積木常倒掉",
    ),
    "FINE-004": (
        "拿湯匙一直掉",
        "吃飯掉滿地",
        "不會開瓶蓋",
        "自己穿褲子不會",
    ),
    "FINE-005": (
        "不會握筆",
        "不會畫圓圈",
        "拿筆姿勢不對",
    ),
    "FINE-006": (
        "不會剪紙",
        "安全剪刀不會用",
        "扣子扣不好",
    ),
    "FINE-007": (
        "不會用筷子",
        "寫字很快就累",
        "運筆不穩",
    ),
    "FINE-008": (
        "怕黏土",
        "不敢碰沙子",
        "手弄髒就哭",
    ),
    "FINE-009": (
        "手抖不停",
        "原本會拿現在掉地上",
        "手部動作倒退",
    ),
    "COG-001": (
        "玩具蓋住不會找",
        "不知道東西還在",
    ),
    "COG-002": (
        "不會玩假裝遊戲",
        "只會丟玩具",
        "不會推車車玩",
    ),
    "COG-003": (
        "分不出顏色",
        "大小分不清楚",
        "形狀不會配對",
    ),
    "COG-004": (
        "沒辦法坐著",
        "注意力不集中",
        "玩一下就跑掉",
        "像裝馬達",
        "一直動來動去",
    ),
    "COG-005": (
        "數數數錯",
        "不會拼簡單拼圖",
        "方向搞不清楚",
    ),
    "COG-006": (
        "馬上忘記指令",
        "交代兩件事就忘",
        "記憶力很差",
    ),
    "COG-007": (
        "一點改變就哭",
        "太固執沒辦法換",
        "遇到問題只會哭",
    ),
    "COG-008": (
        "學不會認字",
        "聽不懂因果",
        "注音記不住",
    ),
    "COG-009": (
        "突然眼神放空",
        "叫都叫不醒",
        "認知明顯退步",
    ),
    "SOC-001": (
        "叫名字不理",
        "叫他都不回頭",
        "叫名字沒反應",
        "不看我指的方向",
        "好像沒在聽人叫",
    ),
    "SOC-002": (
        "不看大人眼睛",
        "眼神閃避",
        "很少看人",
        "不會看人眼神",
        "不太對視",
    ),
    "SOC-003": (
        "一直轉車輪",
        "喜歡轉輪子",
        "東西排整排",
        "愛排成一排",
        "原地轉圈",
        "一直拍手",
    ),
    "SOC-004": (
        "不跟其他小孩玩",
        "躲在角落自己玩",
        "不會跟同學互動",
    ),
    "SOC-005": (
        "動不動就崩潰",
        "一直尖叫哭鬧",
        "生氣撞頭",
    ),
    "SOC-006": (
        "離不開媽媽大哭",
        "上學天天哭",
        "一定要走同一條路",
    ),
    "SOC-007": (
        "聽到聲音摀耳朵",
        "對聲音很敏感",
        "特別愛撞牆",
    ),
    "SOC-008": (
        "動手打人",
        "會搶別人玩具",
        "生氣就咬人",
    ),
    "SOC-009": (
        "看不懂臉色",
        "別人哭他沒反應",
        "不懂別人情緒",
    ),
    "SOC-010": (
        "突然變孤僻",
        "不再對人笑",
        "自傷咬自己",
    ),
}

# Token pairs (a, b): if both tokens appear within the same clause/sentence, treat as a hit.
_COOCCURRENCE_PATTERNS: dict[str, tuple[tuple[str, str], ...]] = {
    "LANG-001": (("不會", "講話"), ("不太會", "說話"), ("不會", "說話"), ("叫", "爸爸媽媽")),
    "LANG-002": (("聽不懂", "指令"), ("沒聽到", "一樣"), ("叫", "沒聽到")),
    "LANG-004": (("只會", "單字"), ("不會", "短句"), ("講", "完整句子")),
    "LANG-005": (("學", "講話"), ("重複", "我的話")),
    "GROSS-004": (("不會", "走路"), ("扶著", "走")),
    "GROSS-005": (("踮", "腳尖"), ("腳跟", "著地")),
    "FINE-004": (("拿", "湯匙"), ("轉", "瓶蓋")),
    "COG-004": (("坐", "不住"), ("專注", "差"), ("聽故事", "跑")),
    "SOC-001": (("叫", "沒反應"), ("叫名字", "不理"), ("指", "不看")),
    "SOC-002": (("不看", "眼睛"), ("眼神", "躲"), ("眼神", "對不到")),
    "SOC-003": (("轉", "輪子"), ("排", "一排"), ("轉", "圈圈")),
}

_CJK_RE = re.compile(r"[\u4e00-\u9fff]+")


@lru_cache(maxsize=1)
def load_medical_terms_map() -> dict[str, Any]:
    """Load and cache ``artifacts/medical_terms_map.json``."""
    with _TERMS_MAP_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _normalize_text(text: str) -> str:
    """Normalize whitespace and common Traditional Chinese variants safely."""
    clipped = text[:_MAX_INPUT_CHARS].strip()
    collapsed = re.sub(r"\s+", " ", clipped)
    # Normalize common Taiwanese variants for matching
    return (
        collapsed.replace("說話", "講話")
        .replace("墊腳", "踮腳")
        .replace("沒在看", "不看")
        .lower()
    )


def _extract_cjk_bigrams(text: str) -> set[str]:
    """Extract CJK character bigrams for conservative colloquial similarity checks."""
    chunks = _CJK_RE.findall(text)
    bigrams: set[str] = set()
    for chunk in chunks:
        if len(chunk) < 2:
            continue
        for idx in range(len(chunk) - 1):
            bigrams.add(chunk[idx : idx + 2])
    return bigrams


def _age_adjustment(age_months: int | None, age_range: list[int] | tuple[int, int]) -> float:
    """Compute confidence weighting based on whether child age fits clinical range."""
    if age_months is None or not isinstance(age_months, int) or isinstance(age_months, bool):
        return 0.0
    if age_months < 0 or age_months > 120:
        return 0.0

    low, high = int(age_range[0]), int(age_range[1])
    if low <= age_months <= high:
        return 0.18
    distance = low - age_months if age_months < low else age_months - high
    if distance <= 6:
        return 0.06
    if distance <= 12:
        return -0.04
    return -0.10


def _score_entry(
    entry: dict[str, Any],
    raw_lower: str,
    normalized: str,
    clauses: list[str],
    input_bigrams: set[str],
    age_months: int | None,
) -> dict[str, Any] | None:
    """Evaluate a single clinical entry against parent input text."""
    entry_id = str(entry["id"])
    matched_keywords: list[str] = []
    exact_hits = 0
    synonym_hits = 0

    for kw in entry.get("keywords", []):
        kw_norm = _normalize_text(kw)
        if kw.lower() in raw_lower or kw_norm in normalized:
            if kw not in matched_keywords:
                matched_keywords.append(kw)
            exact_hits += 1

    for syn in _SYNONYM_PHRASES.get(entry_id, ()):
        syn_norm = _normalize_text(syn)
        if syn.lower() in raw_lower or syn_norm in normalized:
            if syn not in matched_keywords:
                matched_keywords.append(syn)
            synonym_hits += 1

    for tok_a, tok_b in _COOCCURRENCE_PATTERNS.get(entry_id, ()):
        a_norm = _normalize_text(tok_a)
        b_norm = _normalize_text(tok_b)
        for clause in clauses:
            if a_norm in clause and b_norm in clause:
                label = f"{tok_a}…{tok_b}"
                if label not in matched_keywords:
                    matched_keywords.append(label)
                synonym_hits += 1
                break

    example_overlap_score = 0.0
    if exact_hits == 0 and synonym_hits == 0 and len(input_bigrams) >= 4:
        for ex in entry.get("parent_colloquial_examples", []):
            ex_bigrams = _extract_cjk_bigrams(_normalize_text(ex))
            if len(ex_bigrams) < 4:
                continue
            overlap = len(input_bigrams & ex_bigrams)
            coverage = overlap / len(ex_bigrams)
            if overlap >= 4 and coverage >= 0.45:
                example_overlap_score = max(example_overlap_score, 0.42 + 0.15 * min(coverage, 1.0))
                if ex not in matched_keywords:
                    matched_keywords.append(ex[:24])

    if exact_hits == 0 and synonym_hits == 0 and example_overlap_score == 0.0:
        return None

    if exact_hits > 0:
        base_score = 0.62 + 0.10 * min(exact_hits - 1, 3) + 0.05 * min(synonym_hits, 2)
    elif synonym_hits > 0:
        base_score = 0.54 + 0.08 * min(synonym_hits - 1, 3)
    else:
        base_score = example_overlap_score

    base_score = min(base_score, 0.85)
    confidence = base_score + _age_adjustment(age_months, entry.get("age_range_months", [0, 72]))
    confidence = round(max(0.25, min(0.99, confidence)), 2)

    return {
        "id": entry_id,
        "domain": entry["domain"],
        "clinical_term": entry["clinical_term"],
        "matched_keywords": matched_keywords,
        "confidence": confidence,
        "red_flag": bool(entry.get("red_flag", False)),
        "recommended_specialist": list(entry.get("recommended_specialist", [])),
    }


def translate_symptoms(text: str | None, age_months: int | None = None) -> list[dict[str, Any]]:
    """Translate parent colloquial observation text into ranked clinical reference terms.

    Safely handles empty strings, None, excessive gibberish, or invalid age values.
    """
    if not text or not isinstance(text, str):
        return []
    stripped = text.strip()
    if not stripped:
        return []

    clipped = stripped[:_MAX_INPUT_CHARS]
    raw_lower = clipped.lower()
    normalized = _normalize_text(clipped)
    if not normalized or not re.search(r"[\u4e00-\u9fffA-Za-z]", normalized):
        return []

    clauses = [c.strip() for c in re.split(r"[，,。；;！!？?\n]+", normalized) if c.strip()]
    if not clauses:
        clauses = [normalized]
    input_bigrams = _extract_cjk_bigrams(normalized)

    terms_data = load_medical_terms_map()
    results: list[dict[str, Any]] = []
    for entry in terms_data.get("entries", []):
        scored = _score_entry(entry, raw_lower, normalized, clauses, input_bigrams, age_months)
        if scored is not None:
            results.append(scored)

    results.sort(key=lambda item: (item["red_flag"], item["confidence"], item["id"]), reverse=True)
    return results
