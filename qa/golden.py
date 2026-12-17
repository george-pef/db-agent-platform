"""
Golden examples: user feedback on answers (feedback of the work supervisor, 25/11; Objective 3 of the proposal,
continuous improvement).

A user marks an answer as CORRECT (verified) or WRONG with a reason. Verified question -> SQL pairs are used to
  1. answer the same question again with the verified SQL (cache: removes run-to-run variation),
  2. give similar questions few-shot examples (reduces variation and errors),
  3. form a regression set that is re-run after every change of documentation or code (tools/regression.py).
A WRONG answer with its reason becomes a suggestion for a documentation override (tools/steward.py suggestions).

Store: qa_feedback/<documentation name>_golden.json, one store per semantic layer.
"""
import hashlib
import json
import os
import re
import threading
from datetime import date
from typing import Dict, List, Optional

DIR = "qa_feedback"
SIMILARITY = 0.80          # cosine similarity for a few-shot example
MAX_EXAMPLES = 2
_lock = threading.Lock()


def _store(doc_path: str) -> str:
    name = os.path.splitext(os.path.basename(doc_path or "default"))[0]
    return os.path.join(DIR, f"{name}_golden.json")


def normalize(question: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s%]", " ", (question or "").lower())).strip()


def load(doc_path: str) -> List[Dict]:
    p = _store(doc_path)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def _save(doc_path: str, items: List[Dict]) -> None:
    os.makedirs(DIR, exist_ok=True)
    json.dump(items, open(_store(doc_path), "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def signature(columns, rows) -> str:
    """Order-independent fingerprint of a result (values rounded to 4 decimals)."""
    def cell(v):
        try:
            return f"{float(v):.4f}"
        except (TypeError, ValueError):
            return str(v)
    body = sorted("|".join(cell(v) for v in r) for r in (rows or []))
    return hashlib.sha1(json.dumps([len(columns or []), body]).encode()).hexdigest()[:16]


def add(doc_path: str, question: str, sql: str, verdict: str, reason: str = "", result_sig: str = "",
        answer: str = "") -> Dict:
    """verdict: 'correct' or 'wrong'. A new verdict on the same question replaces the old one."""
    assert verdict in ("correct", "wrong")
    entry = {"question": question, "key": normalize(question), "sql": sql, "verdict": verdict, "reason": reason,
             "signature": result_sig, "answer": answer[:500], "date": date.today().isoformat()}
    with _lock:
        items = [e for e in load(doc_path) if e["key"] != entry["key"]]
        items.append(entry)
        _save(doc_path, items)
    return entry


def disabled() -> bool:
    """Evaluation runs set QA_NO_GOLDEN=1: verified answers must not leak into a measurement."""
    return os.environ.get("QA_NO_GOLDEN", "") not in ("", "0")


def verified(doc_path: str) -> List[Dict]:
    if disabled():
        return []
    return [e for e in load(doc_path) if e["verdict"] == "correct" and e.get("sql")]


def exact_match(doc_path: str, question: str) -> Optional[Dict]:
    key = normalize(question)
    return next((e for e in verified(doc_path) if e["key"] == key), None)


def similar_examples(doc_path: str, question: str, k: int = MAX_EXAMPLES) -> List[Dict]:
    """Verified pairs whose question is semantically close (embeddings). Empty store -> no API call."""
    items = [e for e in verified(doc_path) if e["key"] != normalize(question)]
    if not items:
        return []
    try:
        import numpy as np
        from core.embeddings import get_embeddings_batch
        vecs = get_embeddings_batch([question] + [e["question"] for e in items])
        q = np.asarray(vecs[0])
        scored = []
        for e, v in zip(items, vecs[1:]):
            v = np.asarray(v)
            scored.append((float(q @ v / (np.linalg.norm(q) * np.linalg.norm(v) + 1e-9)), e))
        return [e for s, e in sorted(scored, key=lambda x: -x[0]) if s >= SIMILARITY][:k]
    except Exception as ex:                       # few-shot is an aid, never a reason to fail
        print(f"  [golden] examples skipped: {ex}")
        return []


def format_examples(examples: List[Dict]) -> str:
    if not examples:
        return ""
    lines = ["VERIFIED EXAMPLES (questions on this database whose answers a user confirmed as correct; reuse their "
             "tables, joins and filters when they fit the new question, do not copy them blindly):"]
    for e in examples:
        lines += [f"Q: {e['question']}", f"SQL: {e['sql']}"]
    return "\n".join(lines)


def suggestions(doc_path: str) -> List[Dict]:
    """Wrong answers with the reason and the tables.columns their SQL used: material for steward overrides."""
    out = []
    for e in load(doc_path):
        if e["verdict"] != "wrong":
            continue
        cols = sorted(set(re.findall(r"\b([A-Za-z_][\w]*\.[A-Za-z_][\w]*)\b", e.get("sql") or "")))
        out.append({"question": e["question"], "reason": e.get("reason", ""), "columns": cols, "date": e["date"]})
    return out
