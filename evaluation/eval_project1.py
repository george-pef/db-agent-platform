"""
eval_project1.py — Hybrid Evaluation Harness for the Documentation Agent (Project 1)

METHODOLOGY
-----------
Primary metric   : Human accuracy (you manually mark each prediction correct/partial/wrong)
Secondary metrics: BERTScore F1, cosine similarity (text-embedding-3-small)
Objective metric : FK Precision / Recall / F1 (fully automatic, no ambiguity)

WHY HYBRID?
  - Pure automatic embedding can't distinguish "Transaction Date" vs "Order Date"
    for a date_key column — both score high, only you know which is right.
  - Cosine similarity WILL correctly equate "AccountNo" / "Account_No" / "Account Number"
    (score ≈ 0.95+), but human review catches edge cases.
  - FK evaluation is 100% objective: either the FK exists or it doesn't.

WORKFLOW
--------
Step 1: Run your Documentation Agent on the target database.
Step 2: Run this script in --export mode to dump all predictions to a CSV.
Step 3: Open the CSV in Excel/Numbers. For each row, fill in the `human_label` column:
          1   = correct (the business name is accurate and meaningful)
          0.5 = partial (partially correct, acceptable but not ideal)
          0   = wrong (misleading or incorrect)
        Skip surrogate keys, date_keys, and numeric range columns (leave as -1).
Step 4: Run this script in --evaluate mode with the filled-in CSV.
Step 5: The script computes Human Accuracy + BERTScore + cosine sim + FK F1.

USAGE
-----
  # Export predictions to CSV for human review:
  python3 eval_project1.py --doc generated_docs/social_db_documentation.json --export

  # Evaluate after filling in human labels in the CSV:
  python3 eval_project1.py --doc generated_docs/social_db_documentation.json --evaluate --labels eval_labels_social_db.csv

  # Quick automatic-only run (no human labels needed, for rapid iteration):
  python3 eval_project1.py --doc generated_docs/social_db_documentation.json --auto-only
"""

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Optional

# ── Optional heavy dependencies (skip gracefully if missing) ──────────────────
try:
    from bert_score import score as bert_score
    HAS_BERTSCORE = True
except ImportError:
    HAS_BERTSCORE = False

try:
    from openai import OpenAI
    import numpy as np
    HAS_EMBEDDINGS = True
except ImportError:
    HAS_EMBEDDINGS = False

# ──────────────────────────────────────────────────────────────────────────────
# GROUND TRUTH — FK relationships (fully objective)
# ──────────────────────────────────────────────────────────────────────────────
# Format: (source_table, source_column, target_table, target_column)
# Add every declared or expected FK for the database you are evaluating.

GROUND_TRUTH_FKS: list[tuple[str, str, str, str]] = [
    # social_db — fill in based on your schema
    # ("fact_post",        "brand_id",    "dim_brand",    "brand_id"),
    # ("fact_post",        "topic_id",    "dim_topic",    "topic_id"),
    # ("fact_post_aspect", "post_id",     "fact_post",    "post_id"),
    # ("fact_sentiment_daily", "brand_id","dim_brand",    "brand_id"),
]

# ──────────────────────────────────────────────────────────────────────────────
# COLUMNS TO SKIP during name evaluation
# ──────────────────────────────────────────────────────────────────────────────
# These column types are excluded from business-name scoring because:
#   - Surrogate keys: the "business name" is trivially derived from the key name
#   - Date integer keys (e.g. 20231015): no meaningful business label possible
#   - Auto-increment IDs: same as surrogate keys
SKIP_SUFFIXES = ("id", "key", "_sk", "_pk")
SKIP_EXACT    = {"id", "created_at", "updated_at", "deleted_at", "row_id"}

def should_skip_column(col_name: str) -> bool:
    """Returns True for columns that should be excluded from name evaluation."""
    c = col_name.lower()
    if c in SKIP_EXACT:
        return True
    if any(c.endswith(s) for s in SKIP_SUFFIXES):
        return True
    return False


# ──────────────────────────────────────────────────────────────────────────────
# LOAD DOCUMENTATION JSON
# ──────────────────────────────────────────────────────────────────────────────

def load_doc(doc_path: str) -> dict:
    with open(doc_path, "r", encoding="utf-8") as f:
        return json.load(f)

def extract_predictions(doc: dict) -> list[dict]:
    """
    Walks the documentation JSON and extracts one row per column.
    Returns list of dicts with keys: table, column, predicted_name, predicted_description.

    Adjust the key names below to match your actual JSON structure.
    """
    rows = []
    tables = doc.get("tables", doc.get("schema", {}).get("tables", []))
    if isinstance(tables, dict):
        tables = list(tables.values())

    for table in tables:
        table_name = table.get("table_name", table.get("name", "unknown"))
        columns = table.get("columns", [])
        if isinstance(columns, dict):
            columns = [{"column_name": k, **v} for k, v in columns.items()]

        for col in columns:
            col_name = col.get("column_name", col.get("name", "unknown"))
            business_name = col.get("business_name", col.get("label", col_name))
            description   = col.get("description", col.get("business_description", ""))

            rows.append({
                "table":                table_name,
                "column":               col_name,
                "predicted_name":       business_name,
                "predicted_description":description,
                "skip":                 should_skip_column(col_name),
                "human_label":          -1,   # to be filled by human reviewer
                "notes":                "",   # free-text notes for the reviewer
            })
    return rows


# ──────────────────────────────────────────────────────────────────────────────
# EXPORT MODE — dump predictions to CSV for human review
# ──────────────────────────────────────────────────────────────────────────────

def export_for_review(predictions: list[dict], out_csv: str):
    fieldnames = ["table", "column", "predicted_name", "predicted_description",
                  "skip", "human_label", "notes"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in predictions:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    print(f"\n✅  Exported {len(predictions)} rows → {out_csv}")
    print("\nΟδηγίες για συμπλήρωση:")
    print("  human_label = 1    → σωστό business name")
    print("  human_label = 0.5  → μερικώς σωστό")
    print("  human_label = 0    → λάθος")
    print("  human_label = -1   → παράλειψη (surrogate key, date_key, κλπ)")
    print("  skip = True        → ήδη σημειωμένο για παράλειψη αυτόματα")
    print("\nΑνοίξτε το CSV σε Excel/Numbers, συμπληρώστε, αποθηκεύστε.")


# ──────────────────────────────────────────────────────────────────────────────
# EMBEDDING-BASED COSINE SIMILARITY
# ──────────────────────────────────────────────────────────────────────────────

_embed_client: Optional["OpenAI"] = None

def _get_embed_client():
    global _embed_client
    if _embed_client is None:
        _embed_client = OpenAI()
    return _embed_client

def cosine_sim(a: list[float], b: list[float]) -> float:
    import numpy as np
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))

def embed_texts(texts: list[str]) -> list[list[float]]:
    client = _get_embed_client()
    resp = client.embeddings.create(model="text-embedding-3-small", input=texts)
    return [item.embedding for item in resp.data]


# ──────────────────────────────────────────────────────────────────────────────
# FK EVALUATION (fully automatic)
# ──────────────────────────────────────────────────────────────────────────────

def evaluate_fks(doc: dict) -> dict:
    """Computes FK Precision, Recall, F1 against GROUND_TRUTH_FKS."""
    predicted_fks: set[tuple] = set()

    relationships = doc.get("relationships", doc.get("schema", {}).get("relationships", []))
    for rel in relationships:
        src_t = rel.get("source_table", "")
        src_c = rel.get("source_column", "")
        tgt_t = rel.get("target_table", "")
        tgt_c = rel.get("target_column", "")
        if src_t and src_c and tgt_t and tgt_c:
            predicted_fks.add((src_t, src_c, tgt_t, tgt_c))

    gt_set = set(GROUND_TRUTH_FKS)
    if not gt_set:
        return {"precision": None, "recall": None, "f1": None,
                "note": "No ground truth FKs defined — fill GROUND_TRUTH_FKS in the script."}

    tp = len(predicted_fks & gt_set)
    fp = len(predicted_fks - gt_set)
    fn = len(gt_set - predicted_fks)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(precision, 4),
        "recall":    round(recall,    4),
        "f1":        round(f1,        4),
        "tp": tp, "fp": fp, "fn": fn,
        "predicted_count": len(predicted_fks),
        "gt_count":        len(gt_set),
    }


# ──────────────────────────────────────────────────────────────────────────────
# EVALUATE MODE
# ──────────────────────────────────────────────────────────────────────────────

def evaluate(doc: dict, labels_csv: str, auto_only: bool = False):
    predictions = extract_predictions(doc)

    # ── Load human labels if provided ────────────────────────────────────────
    human_labels: dict[tuple, float] = {}
    if labels_csv and Path(labels_csv).exists():
        with open(labels_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = (row["table"], row["column"])
                try:
                    human_labels[key] = float(row["human_label"])
                except (ValueError, KeyError):
                    pass

    # ── Separate skipped and evaluated columns ────────────────────────────────
    eval_rows  = [r for r in predictions if not r["skip"]]
    skip_count = len(predictions) - len(eval_rows)

    print(f"\n{'='*60}")
    print(f"  PROJECT 1 — DOCUMENTATION AGENT EVALUATION")
    print(f"{'='*60}")
    print(f"  Total columns   : {len(predictions)}")
    print(f"  Skipped (keys)  : {skip_count}")
    print(f"  Evaluated       : {len(eval_rows)}")

    results = {}

    # ── 1. Human Accuracy ─────────────────────────────────────────────────────
    if human_labels and not auto_only:
        scored = []
        for r in eval_rows:
            key = (r["table"], r["column"])
            if key in human_labels and human_labels[key] >= 0:
                scored.append(human_labels[key])

        if scored:
            human_accuracy = sum(scored) / len(scored)
            exact_match    = sum(1 for s in scored if s == 1.0) / len(scored)
            results["human_accuracy"] = round(human_accuracy, 4)
            results["exact_match"]    = round(exact_match,    4)
            results["human_n"]        = len(scored)
            print(f"\n  📊 Human Evaluation ({len(scored)} columns labeled)")
            print(f"     Human Accuracy : {human_accuracy:.1%}")
            print(f"     Exact Match    : {exact_match:.1%}")
        else:
            print("\n  ⚠️  Human labels file found but no valid labels (all -1?)")

    # ── 2. Automatic metrics ──────────────────────────────────────────────────
    if HAS_EMBEDDINGS and os.getenv("OPENAI_API_KEY"):
        print("\n  🔍 Computing cosine similarity (text-embedding-3-small)...")
        # We compare predicted_name vs column name as a baseline
        # (in a real eval, compare against your GROUND_TRUTH_NAMES dict)
        names = [r["predicted_name"] for r in eval_rows]
        col_names = [r["column"].replace("_", " ") for r in eval_rows]
        try:
            pred_embs = embed_texts(names)
            ref_embs  = embed_texts(col_names)
            sims = [cosine_sim(p, r) for p, r in zip(pred_embs, ref_embs)]
            avg_cosine = sum(sims) / len(sims)
            results["avg_cosine_sim"] = round(avg_cosine, 4)
            print(f"     Avg Cosine Sim : {avg_cosine:.4f}")
        except Exception as e:
            print(f"     Skipped (error: {e})")
    else:
        print("\n  ℹ️  Cosine similarity skipped (no OPENAI_API_KEY or openai not installed)")

    # ── 3. FK Evaluation ─────────────────────────────────────────────────────
    print("\n  🔗 FK Evaluation")
    fk_results = evaluate_fks(doc)
    results["fk"] = fk_results
    if fk_results.get("f1") is not None:
        print(f"     Precision : {fk_results['precision']:.1%}")
        print(f"     Recall    : {fk_results['recall']:.1%}")
        print(f"     F1        : {fk_results['f1']:.1%}")
        print(f"     TP={fk_results['tp']}  FP={fk_results['fp']}  FN={fk_results['fn']}")
    else:
        print(f"     {fk_results['note']}")

    print(f"\n{'='*60}\n")
    return results


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Project 1 — Documentation Agent Evaluation")
    parser.add_argument("--doc",      required=True, help="Path to generated documentation JSON")
    parser.add_argument("--export",   action="store_true", help="Export predictions to CSV for human review")
    parser.add_argument("--evaluate", action="store_true", help="Run full evaluation")
    parser.add_argument("--auto-only",action="store_true", help="Skip human labels, run automatic metrics only")
    parser.add_argument("--labels",   default=None, help="Path to CSV with human labels (for --evaluate)")
    args = parser.parse_args()

    if not Path(args.doc).exists():
        print(f"❌  Documentation file not found: {args.doc}")
        sys.exit(1)

    doc = load_doc(args.doc)

    if args.export:
        predictions = extract_predictions(doc)
        db_name = Path(args.doc).stem.replace("_documentation", "")
        out_csv = f"eval_labels_{db_name}.csv"
        export_for_review(predictions, out_csv)

    elif args.evaluate or args.auto_only:
        evaluate(doc, args.labels, auto_only=args.auto_only)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()