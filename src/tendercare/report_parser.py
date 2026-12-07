"""Report parser and irreversible PII redaction module for TenderCare-AI.

Implements deterministic privacy redaction (Taiwan National ID, phone numbers,
explicitly labeled names, medical record numbers, and addresses) as well as
clinical assessment report parsing using Python standard library only.
"""

from __future__ import annotations

import re
from typing import Any

CANONICAL_DOMAINS: tuple[str, ...] = (
    "語言溝通",
    "粗大動作",
    "精細動作",
    "認知學習",
    "社會情緒與互動",
)

# Ordered from most specific labeled fields to general numeric/ID patterns
# so MRNs or labeled items are not misclassified as phone numbers.
_NAME_PATTERN = re.compile(
    r"(個案姓名|兒童姓名|幼兒姓名|孩子姓名|學生姓名|家長姓名|病患姓名|姓名)"
    r"(\s*[：:]\s*)"
    r"((?:(?!(?:病歷|身分證|電話|住址|地址|評估|報告|日期|性別|年齡|出生))[^\s\\，,。；;、\n（()）：:]){1,10})"
)
_MRN_PATTERN = re.compile(
    r"(病歷號碼|病歷編號|病歷號)(\s*[：:]\s*)([A-Za-z0-9\-]{4,20})"
)
_ADDRESS_PATTERN = re.compile(
    r"(通訊地址|戶籍地址|聯絡地址|住址|地址)(\s*[：:]\s*)([^\n；;。]{4,60})"
)
_TAIWAN_ID_PATTERN = re.compile(r"(?<![A-Za-z0-9])[A-Za-z][12]\d{8}(?!\d)")
_MOBILE_PHONE_PATTERN = re.compile(r"(?<!\d)09\d{2}-?\d{3}-?\d{3}(?!\d)")
_LANDLINE_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\(?0[2-9]\)?-?\d{3,4}-?\d{4}|0\d-?\d{7,8})(?!\d)"
)

_DATE_WITH_CONTEXT_PATTERN = re.compile(
    r"(?:評估日期|報告日期|檢查日期|看診日期|就診日期|日期)\s*[：:]?\s*"
    r"(?:(?:民國|中華民國)\s*)?(\d{2,4})\s*[年/\-\.]\s*(\d{1,2})\s*[月/\-\.]\s*(\d{1,2})\s*日?"
)
_ROC_DATE_PATTERN = re.compile(
    r"(?:(?:民國|中華民國)\s*)?(\d{2,3})\s*[年/\-\.]\s*(\d{1,2})\s*[月/\-\.]\s*(\d{1,2})\s*日?"
)
_GREGORIAN_DATE_PATTERN = re.compile(
    r"(?<!\d)((?:19|20)\d{2})\s*[年/\-\.]\s*(\d{1,2})\s*[月/\-\.]\s*(\d{1,2})\s*日?(?!\d)"
)

_DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "語言溝通": (
        "語言",
        "構音",
        "語暢",
        "口語",
        "表達性語言",
        "理解性語言",
        "語言表達",
        "語言理解",
        "溝通",
        "仿說",
        "口吃",
        "口腔動作",
        "語言治療",
        "ST",
    ),
    "粗大動作": (
        "粗大動作",
        "粗動作",
        "大肌肉",
        "姿勢控制",
        "肌肉張力",
        "低張",
        "高張",
        "平衡",
        "步態",
        "行走",
        "跑跳",
        "物理治療",
        "PT",
    ),
    "精細動作": (
        "精細動作",
        "細動作",
        "小肌肉",
        "手眼協調",
        "抓握",
        "對捏",
        "運筆",
        "握筆",
        "剪刀",
        "生活自理",
        "雙側協調",
        "職能治療",
        "OT",
    ),
    "認知學習": (
        "認知",
        "注意力",
        "專注力",
        "過動",
        "衝動",
        "工作記憶",
        "執行功能",
        "數概念",
        "視知覺",
        "空間概念",
        "推理",
        "發展商數",
        "智力",
        "學習",
    ),
    "社會情緒與互動": (
        "社會情緒",
        "社交互動",
        "人際互動",
        "社會性",
        "情緒調節",
        "共同注意力",
        "眼神接觸",
        "自閉",
        "類群",
        "感覺統合",
        "感官調節",
        "觸覺防禦",
        "固執",
        "退縮",
        "分離焦慮",
    ),
}

_THERAPY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "語言治療 (ST)": (
        "語言治療",
        "語言訓練",
        "構音訓練",
        "語暢訓練",
        "吞嚥訓練",
        "語言治療師",
        "ST",
    ),
    "職能治療 (OT)": (
        "職能治療",
        "感覺統合",
        "感統訓練",
        "精細動作訓練",
        "生活自理訓練",
        "職能治療師",
        "OT",
    ),
    "物理治療 (PT)": (
        "物理治療",
        "粗大動作訓練",
        "肌耐力訓練",
        "平衡訓練",
        "步態訓練",
        "物理治療師",
        "PT",
    ),
    "心理/行為治療": (
        "心理治療",
        "行為治療",
        "臨床心理",
        "遊戲治療",
        "親職諮詢",
        "人際互動團體",
        "早療特教",
        "社工",
    ),
}

_FINDING_INDICATORS: tuple[str, ...] = (
    "遲緩",
    "落後",
    "邊緣",
    "不足",
    "困難",
    "偏弱",
    "異常",
    "建議",
    "評估",
    "轉介",
    "聯合評估",
    "治療",
    "退化",
    "退步",
    "警訊",
    "注意",
    "張力",
    "構音",
    "互動",
    "感統",
    "顯著",
    "需加強",
    "追蹤",
    "正常範圍",
    "未達",
    "低於",
)

_ADMIN_PREFIXES: tuple[str, ...] = (
    "姓名",
    "個案姓名",
    "兒童姓名",
    "病歷號",
    "身分證",
    "聯絡電話",
    "電話",
    "住址",
    "地址",
    "評估日期",
    "報告日期",
)

_REPORT_RED_FLAG_TERMS: tuple[tuple[str, str, list[str]], ...] = (
    ("技能退化", "已習得發展技能退化警訊 (Developmental Regression)", ["小兒神經科", "兒童心智科"]),
    ("退步", "發展技能明顯退步警訊 (Skill Regression)", ["小兒神經科", "復健科"]),
    ("喚名無反應", "共同注意力缺損與喚名無反應", ["兒童心智科", "小兒神經科"]),
    ("無眼神接觸", "眼神接觸迴避與社交互動警訊", ["兒童心智科", "小兒神經科"]),
    ("自傷", "情緒調節困難與自傷風險警訊", ["兒童心智科", "小兒神經科"]),
    ("肌肉張力異常", "肌肉張力異常 (低張或高張痙攣)", ["小兒神經科", "復健科", "物理治療師 (PT)"]),
    ("極度低張", "肌肉低張力與動作控制警訊", ["小兒神經科", "復健科", "物理治療師 (PT)"]),
    ("痙攣", "神經肌肉張力異常警訊", ["小兒神經科", "復健科"]),
    ("失神發作", "疑似失神發作或意識中斷警訊", ["小兒神經科"]),
    ("全面性發展遲緩", "全面性發展遲緩優先轉介評估", ["復健科", "小兒神經科", "兒童心智科"]),
)


def sanitize_pii(text: str | None) -> tuple[str, int]:
    """Irreversibly redact Taiwan PII from text and return (sanitized_text, count).

    Redacts:
    - Explicit name labels -> ``姓名：[NAME_REDACTED]``
    - Medical record numbers -> ``病歷號：[MRN_REDACTED]``
    - Explicit address labels -> ``住址：[ADDRESS_REDACTED]``
    - Taiwan National IDs (``[A-Z][12]\\d{8}``) -> ``[ID_REDACTED]``
    - Mobile/landline phone numbers -> ``[PHONE_REDACTED]``
    """
    if not text:
        return "", 0
    if not isinstance(text, str):
        text = str(text)

    total_redacted = 0
    sanitized = text

    sanitized, n = _NAME_PATTERN.subn(
        lambda m: f"{'姓名' if m.group(1) == '姓名' else m.group(1)}{m.group(2)}[NAME_REDACTED]",
        sanitized,
    )
    total_redacted += n

    sanitized, n = _MRN_PATTERN.subn(
        lambda m: f"{m.group(1)}{m.group(2)}[MRN_REDACTED]",
        sanitized,
    )
    total_redacted += n

    sanitized, n = _ADDRESS_PATTERN.subn(
        lambda m: f"{m.group(1)}{m.group(2)}[ADDRESS_REDACTED]",
        sanitized,
    )
    total_redacted += n

    sanitized, n = _TAIWAN_ID_PATTERN.subn("[ID_REDACTED]", sanitized)
    total_redacted += n

    sanitized, n = _MOBILE_PHONE_PATTERN.subn("[PHONE_REDACTED]", sanitized)
    total_redacted += n

    sanitized, n = _LANDLINE_PHONE_PATTERN.subn("[PHONE_REDACTED]", sanitized)
    total_redacted += n

    return sanitized, total_redacted


def _normalize_date(year_str: str, month_str: str, day_str: str) -> str | None:
    """Convert Gregorian or ROC year/month/day strings to YYYY-MM-DD."""
    try:
        year = int(year_str)
        month = int(month_str)
        day = int(day_str)
    except ValueError:
        return None

    if 70 <= year <= 150:
        year += 1911
    if not (1980 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
        return None
    return f"{year:04d}-{month:02d}-{day:02d}"


def _extract_assessment_date(text: str) -> str | None:
    """Extract the most likely assessment date (Gregorian or ROC) as YYYY-MM-DD."""
    for pattern in (_DATE_WITH_CONTEXT_PATTERN, _GREGORIAN_DATE_PATTERN, _ROC_DATE_PATTERN):
        for match in pattern.finditer(text):
            normalized = _normalize_date(match.group(1), match.group(2), match.group(3))
            if normalized:
                return normalized
    return None


def _contains_token(text: str, token: str) -> bool:
    """Case-insensitive check with word boundaries for short ASCII codes like ST/OT/PT."""
    if token.isascii() and token.isalpha() and len(token) <= 3:
        return bool(re.search(rf"(?<![A-Za-z]){re.escape(token)}(?![A-Za-z])", text, re.IGNORECASE))
    return token in text


def _detect_domains(text: str) -> list[str]:
    """Identify canonical developmental domains mentioned in the report."""
    detected: list[str] = []
    for domain in CANONICAL_DOMAINS:
        keywords = _DOMAIN_KEYWORDS.get(domain, ())
        if any(_contains_token(text, kw) for kw in keywords):
            detected.append(domain)
    return detected


def _detect_therapies(text: str) -> list[str]:
    """Identify recommended early-intervention therapy types."""
    therapies: list[str] = []
    for therapy_label, keywords in _THERAPY_KEYWORDS.items():
        if any(_contains_token(text, kw) for kw in keywords):
            therapies.append(therapy_label)
    return therapies


def _extract_key_findings(sanitized_text: str) -> list[str]:
    """Extract concise, PII-free clinical finding statements from sanitized report text."""
    raw_clauses = re.split(r"[\n。；;]+", sanitized_text)
    findings: list[str] = []
    fallback_clauses: list[str] = []

    for raw in raw_clauses:
        clause = raw.strip(" \t\r-•*0123456789.、")
        if len(clause) < 4:
            continue
        if any(clause.startswith(prefix) for prefix in _ADMIN_PREFIXES) and len(clause) < 35:
            continue
        if clause in findings:
            continue

        if any(ind in clause for ind in _FINDING_INDICATORS):
            findings.append(clause[:180])
        elif "[NAME_REDACTED]" not in clause and "[ID_REDACTED]" not in clause and "[MRN_REDACTED]" not in clause:
            fallback_clauses.append(clause[:180])

        if len(findings) >= 6:
            break

    if not findings and fallback_clauses:
        findings = fallback_clauses[:3]

    return findings


def detect_report_red_flags(sanitized_text: str) -> list[dict[str, Any]]:
    """Detect high-priority clinical red flags mentioned inside a sanitized report."""
    if not sanitized_text:
        return []
    hits: list[dict[str, Any]] = []
    seen_terms: set[str] = set()
    for idx, (trigger, clinical_term, specialists) in enumerate(_REPORT_RED_FLAG_TERMS, start=1):
        if trigger in sanitized_text and clinical_term not in seen_terms:
            seen_terms.add(clinical_term)
            hits.append(
                {
                    "id": f"RPT-RF-{idx:03d}",
                    "clinical_term": clinical_term,
                    "recommended_specialist": list(specialists),
                }
            )
    return hits


def analyze_report(report_text: str | None) -> tuple[dict[str, Any], int, str, list[dict[str, Any]]]:
    """Sanitize and parse a clinical report, returning metadata for the full pipeline.

    Returns:
        (parsed_report_dict, pii_redacted_count, sanitized_report_text, report_red_flags)
    """
    if not report_text or not isinstance(report_text, str) or not report_text.strip():
        return (
            {
                "has_report": False,
                "assessment_date": None,
                "detected_domains": [],
                "recommended_therapies": [],
                "key_findings": [],
            },
            0,
            "",
            [],
        )

    sanitized, redacted_count = sanitize_pii(report_text)
    parsed = {
        "has_report": True,
        "assessment_date": _extract_assessment_date(sanitized),
        "detected_domains": _detect_domains(sanitized),
        "recommended_therapies": _detect_therapies(sanitized),
        "key_findings": _extract_key_findings(sanitized),
    }
    report_red_flags = detect_report_red_flags(sanitized)
    return parsed, redacted_count, sanitized, report_red_flags


def parse_report(report_text: str | None) -> dict[str, Any]:
    """Sanitize PII and parse a clinical/assessment report into the standard contract."""
    parsed, _, _, _ = analyze_report(report_text)
    return parsed
