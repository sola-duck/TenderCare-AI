#!/usr/bin/env python3
"""Local zero-dependency SQLite RAG indexer & retriever for TenderCare-AI.

Supports Traditional Chinese CJK bigram/trigram + alphanumeric tokenization
with BM25-like scoring over SQLite so 12-pediatrician-bot can query all
early-intervention clinical maps, empathy rules, parent guides, and handoff
templates offline in milliseconds.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

def _detect_project_root() -> Path:
    env_root = os.environ.get("TENDERCARE_PROJECT_ROOT")
    if env_root:
        return Path(env_root)
    cand = Path(__file__).resolve().parents[3]
    if (cand / "artifacts").exists():
        return cand
    return Path.cwd()

DEFAULT_PROJECT_ROOT = _detect_project_root()
DEFAULT_KB_DIR = Path(
    os.environ.get("TENDERCARE_KB_DIR", str(DEFAULT_PROJECT_ROOT / "knowledge"))
)
DEFAULT_DB_PATH = Path(
    os.environ.get("TENDERCARE_RAG_DB", str(DEFAULT_KB_DIR / "rag_index.db"))
)

CJK_RE = re.compile(r"[\u4e00-\u9fff]+")
ALNUM_RE = re.compile(r"[a-zA-Z0-9_-]{2,}")


def tokenize_zh_en(text: str) -> list[str]:
    """Extract CJK bigrams/trigrams + full short CJK runs + English/code tokens."""
    tokens: list[str] = []
    lowered = text.lower()
    for word in ALNUM_RE.findall(lowered):
        tokens.append(word)
    for run in CJK_RE.findall(text):
        n = len(run)
        if n == 1:
            tokens.append(run)
        else:
            for i in range(n - 1):
                tokens.append(run[i : i + 2])
            for i in range(n - 2):
                tokens.append(run[i : i + 3])
    return tokens


def chunk_markdown(path: Path, max_chars: int = 750) -> list[dict[str, str]]:
    """Split Markdown by headings and paragraph blocks with section titles."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    chunks: list[dict[str, str]] = []
    current_section = path.stem
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if not body:
            return
        if len(body) <= max_chars:
            chunks.append({"source": path.name, "section": current_section, "content": body})
        else:
            start = 0
            part = 1
            while start < len(body):
                end = min(len(body), start + max_chars)
                piece = body[start:end].strip()
                if piece:
                    chunks.append(
                        {
                            "source": path.name,
                            "section": f"{current_section} (part {part})",
                            "content": piece,
                        }
                    )
                start += max_chars - 120
                part += 1

    for line in lines:
        if re.match(r"^#{1,4}\s+", line):
            flush()
            buf = [line]
            current_section = re.sub(r"^#{1,4}\s+", "", line).strip()
        else:
            buf.append(line)
            if sum(len(x) + 1 for x in buf) >= max_chars:
                flush()
                buf = []
    flush()
    return chunks


def chunk_medical_terms_json(path: Path) -> list[dict[str, str]]:
    """Turn each clinical term entry into a dedicated high-precision RAG chunk."""
    data = json.loads(path.read_text(encoding="utf-8"))
    chunks: list[dict[str, str]] = []
    for entry in data.get("entries", []):
        age = entry.get("age_range_months", [])
        age_str = f"{age[0]}–{age[1]}個月" if len(age) == 2 else "0–72個月"
        examples = "；".join(entry.get("parent_colloquial_examples", []))
        keywords = "、".join(entry.get("keywords", []))
        specialists = "、".join(entry.get("recommended_specialist", []))
        red_flag_str = "是（高風險紅旗警訊，建議優先安排專業評估）" if entry.get("red_flag") else "否"
        content = (
            f"條目編號：{entry.get('id')}｜領域：{entry.get('domain')}｜適用月齡：{age_str}\n"
            f"臨床參考術語：{entry.get('clinical_term')}\n"
            f"臨床說明：{entry.get('clinical_description')}\n"
            f"家長常見口語：{examples}\n"
            f"關鍵詞：{keywords}\n"
            f"是否為紅旗警訊：{red_flag_str}\n"
            f"建議諮詢科別／治療師：{specialists}"
        )
        chunks.append(
            {
                "source": path.name,
                "section": f"{entry.get('id')} {entry.get('domain')} - {entry.get('clinical_term')}",
                "content": content,
            }
        )
    return chunks


def chunk_empathy_rules_json(path: Path) -> list[dict[str, str]]:
    """Turn empathy rules and safety guardrails into structured RAG chunks."""
    data = json.loads(path.read_text(encoding="utf-8"))
    chunks: list[dict[str, str]] = []
    banned = "、".join(data.get("banned_phrases", []))
    chunks.append(
        {
            "source": path.name,
            "section": "安全護欄：禁止用語黑名單與替代話術",
            "content": (
                f"禁止用語黑名單（輸出絕不可出現）：{banned}\n"
                f"醫療免責聲明：{data.get('disclaimer_text', '')}\n"
                f"紅旗轉介模板：{data.get('red_flag_referral_template', '')}\n"
                f"正向鼓勵模板：{data.get('normal_encouragement_text', '')}"
            ),
        }
    )
    openers = "\n".join(f"- {o}" for o in data.get("empathy_openers", []))
    chunks.append(
        {
            "source": path.name,
            "section": "同理心開場白範本",
            "content": f"可用之早療家長同理心開場白：\n{openers}",
        }
    )
    return chunks


def build_index(kb_dir: Path, db_path: Path) -> dict[str, Any]:
    """Scan kb_dir (or auto-collect from project sources) and build SQLite RAG index."""
    all_chunks: list[dict[str, str]] = []
    indexed_files: list[str] = []

    source_files: list[Path] = []
    if kb_dir.exists():
        source_files = [p for p in sorted(kb_dir.glob("*")) if p.is_file()]

    if not source_files:
        root = DEFAULT_PROJECT_ROOT
        default_sources = [
            root / "artifacts" / "medical_terms_map.json",
            root / "artifacts" / "medical_terms_map.md",
            root / "artifacts" / "tone_and_safety_guidelines.md",
            root / "artifacts" / "architecture_blueprint.md",
            root / "src" / "tendercare" / "prompts" / "empathy_rules.json",
            root / "docs" / "parent_user_guide.md",
            root / "docs" / "teacher_therapist_handoff_template.md",
            root / "reports" / "clinical_benchmark_report.md",
        ]
        source_files = [p for p in default_sources if p.exists()]

    for path in source_files:
        if not path.is_file():
            continue
        if path.name == "medical_terms_map.json":
            all_chunks.extend(chunk_medical_terms_json(path))
            indexed_files.append(path.name)
        elif path.name == "empathy_rules.json":
            all_chunks.extend(chunk_empathy_rules_json(path))
            indexed_files.append(path.name)
        elif path.suffix.lower() == ".md":
            all_chunks.extend(chunk_markdown(path))
            indexed_files.append(path.name)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            section TEXT NOT NULL,
            content TEXT NOT NULL,
            token_count INTEGER NOT NULL
        );
        CREATE TABLE postings (
            token TEXT NOT NULL,
            chunk_id INTEGER NOT NULL,
            tf INTEGER NOT NULL
        );
        CREATE INDEX idx_postings_token ON postings(token);
        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )

    total_len = 0
    for chunk in all_chunks:
        full_text = f"{chunk['section']}\n{chunk['content']}"
        tokens = tokenize_zh_en(full_text)
        tf_map: dict[str, int] = {}
        for tok in tokens:
            tf_map[tok] = tf_map.get(tok, 0) + 1
        token_count = max(1, len(tokens))
        total_len += token_count
        cur.execute(
            "INSERT INTO chunks (source, section, content, token_count) VALUES (?, ?, ?, ?)",
            (chunk["source"], chunk["section"], chunk["content"], token_count),
        )
        cid = cur.lastrowid
        cur.executemany(
            "INSERT INTO postings (token, chunk_id, tf) VALUES (?, ?, ?)",
            [(tok, cid, tf) for tok, tf in tf_map.items()],
        )

    avgdl = total_len / max(1, len(all_chunks))
    cur.execute("INSERT INTO meta (key, value) VALUES ('doc_count', ?)", (str(len(all_chunks)),))
    cur.execute("INSERT INTO meta (key, value) VALUES ('avgdl', ?)", (f"{avgdl:.4f}",))
    cur.execute("INSERT INTO meta (key, value) VALUES ('indexed_files', ?)", (json.dumps(indexed_files, ensure_ascii=False),))
    conn.commit()
    conn.close()

    return {
        "status": "BUILT",
        "kb_dir": str(kb_dir),
        "db_path": str(db_path),
        "indexed_files": indexed_files,
        "total_chunks": len(all_chunks),
        "avg_tokens_per_chunk": round(avgdl, 2),
    }


def query_index(db_path: Path, query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Retrieve Top-K relevant chunks using BM25 over SQLite postings."""
    if not db_path.exists():
        raise FileNotFoundError(f"RAG index not found: {db_path}")

    q_tokens = list(dict.fromkeys(tokenize_zh_en(query)))
    if not q_tokens:
        return []

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    meta = dict(cur.execute("SELECT key, value FROM meta").fetchall())
    doc_count = int(meta.get("doc_count", "1"))
    avgdl = float(meta.get("avgdl", "100.0"))

    k1 = 1.5
    b = 0.75
    scores: dict[int, float] = {}

    chunk_lens = dict(cur.execute("SELECT id, token_count FROM chunks").fetchall())

    for tok in q_tokens:
        rows = cur.execute("SELECT chunk_id, tf FROM postings WHERE token = ?", (tok,)).fetchall()
        if not rows:
            continue
        df = len(rows)
        idf = math.log(1.0 + (doc_count - df + 0.5) / (df + 0.5))
        weight = 1.35 if len(tok) >= 3 else 1.0
        for cid, tf in rows:
            dl = chunk_lens.get(cid, avgdl)
            denom = tf + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            scores[cid] = scores.get(cid, 0.0) + weight * idf * (tf * (k1 + 1.0) / max(1e-9, denom))

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    results: list[dict[str, Any]] = []
    for rank, (cid, score) in enumerate(ranked, start=1):
        row = cur.execute("SELECT source, section, content FROM chunks WHERE id = ?", (cid,)).fetchone()
        if row:
            results.append(
                {
                    "rank": rank,
                    "score": round(score, 4),
                    "source": row[0],
                    "section": row[1],
                    "content": row[2],
                }
            )
    conn.close()
    return results


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="TenderCare-AI Local SQLite RAG Retriever")
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Build SQLite RAG index from knowledge directory")
    p_build.add_argument("--kb-dir", type=Path, default=DEFAULT_KB_DIR)
    p_build.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)

    p_query = sub.add_parser("query", help="Query SQLite RAG index")
    p_query.add_argument("--query", "-q", required=True)
    p_query.add_argument("--top-k", type=int, default=5)
    p_query.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_query.add_argument("--format", choices=["json", "markdown"], default="markdown")

    args = parser.parse_args()
    if args.command == "build":
        info = build_index(args.kb_dir, args.db_path)
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    results = query_index(args.db_path, args.query, top_k=args.top_k)
    if args.format == "json":
        print(json.dumps({"query": args.query, "results": results}, ensure_ascii=False, indent=2))
        return 0

    if not results:
        print(f"查無與「{args.query}」直接相關之早療知識庫段落。")
        return 0

    lines = [f"## TenderCare-AI 早療知識庫 RAG 檢索結果（Top {len(results)}）", f"**查詢**：{args.query}", ""]
    for item in results:
        lines.append(f"### [{item['rank']}] {item['section']} (`{item['source']}` | score={item['score']})")
        lines.append(item["content"])
        lines.append("")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
