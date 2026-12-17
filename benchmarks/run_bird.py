"""
Runs the Q&A module on the BIRD mini-dev subset (benchmarks/bird_subset.json) and scores execution accuracy the way
BIRD does (the set of result rows equals the set of gold rows).

Prerequisite (once, by the user, with MySQL root; see benchmarks/README_BIRD.md): database BIRD loaded from
MINIDEV_mysql/BIRD_dev.sql and SELECT granted to the application user.

  PYTHONPATH=. python3proj benchmarks/run_bird.py                  # questions only
  PYTHONPATH=. python3proj benchmarks/run_bird.py --evidence       # question + BIRD's external-knowledge evidence
  ... --ids B1476,B1490 / --limit 20                                # partial runs
  ... --db financial [--doc generated_docs/bird_financial_documentation.json] --label P1doc
                                    # every mini-dev question of one database, optionally with another documentation

Output: benchmarks/bird_results_<label>_<timestamp>.xlsx (per question + summary by difficulty and database).
"""
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

load_dotenv()
os.environ["DB_NAME"] = "BIRD"
os.environ["QA_NO_GOLDEN"] = "1"


def canon(rows):
    """
    Result rows as a set, numbers rounded to 4 decimals (06/12): MySQL divides DECIMALs to 4 decimals while BIRD's
    gold SQL often casts to DOUBLE, so 76.8325 and 76.83250123 are the same answer (BIRD compares in SQLite, where
    both are doubles).
    """
    from decimal import Decimal

    def cell(v):
        if isinstance(v, (float, Decimal)):
            return round(float(v), 4)
        return v
    return {tuple(cell(v) for v in r) for r in rows}


def match(pred_rows, gold_rows):
    """(strict, lenient): strict = BIRD's metric (same set of rows); lenient also accepts extra columns, as in the
    crm_dw evaluation (every gold row's values appear in one predicted row, same number of rows)."""
    p, g = canon(pred_rows), canon(gold_rows)
    strict = p == g
    lenient = strict or (len(p) == len(g) and
                         all(any(set(map(str, gr)) <= set(map(str, pr)) for pr in p) for gr in g))
    return strict, lenient


def main(args):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from qa.agents.sql_executor import execute_sql
    from qa.graph.qa_workflow import qa_graph, set_index_bundle
    from qa.indexing.index_cache import build_or_load_index
    from qa.runner import ask
    qs = json.load(open("benchmarks/bird_subset.json", encoding="utf-8"))
    if "--db" in args:                       # every mini-dev question of one database (06/12)
        db = args[args.index("--db") + 1]
        mini = json.load(open("benchmarks/bird_download/extracted/minidev/MINIDEV/mini_dev_mysql.json", encoding="utf-8"))
        qs = [{"id": f"B{q['question_id']}", "category": q["difficulty"], "db_id": q["db_id"], "question": q["question"],
               "evidence": q.get("evidence", ""), "gold_sql": q["SQL"], "expected_behavior": "answer"}
              for q in mini if q["db_id"] == db]
    doc_override = args[args.index("--doc") + 1] if "--doc" in args else None   # e.g. the documentation of Project 1
    if "--ids" in args:
        want = set(args[args.index("--ids") + 1].split(","))
        qs = [q for q in qs if q["id"] in want]
    if "--limit" in args:
        qs = qs[: int(args[args.index("--limit") + 1])]
    evidence = "--evidence" in args
    label = (args[args.index("--label") + 1] + "_" if "--label" in args else "") + ("evidence" if evidence else "noevidence")
    out = f"benchmarks/bird_results_{label}_{datetime.now():%Y%m%d_%H%M}.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Per question"
    ws.append(["id", "db", "difficulty", "question", "evidence used", "status", "correct", "pred SQL", "gold SQL", "seconds", "error",
               "correct (extra columns allowed)"])
    bundles, stats, lenient_stats = {}, defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for i, q in enumerate(qs, 1):
        doc = doc_override or f"benchmarks/bird_docs/{q['db_id']}_documentation.json"
        if doc not in bundles:
            bundles[doc] = build_or_load_index(doc)
        set_index_bundle(bundles[doc])
        text = q["question"] + (f"\n(Hint: {q['evidence']})" if evidence and q.get("evidence") else "")
        t0 = time.time()
        err, ok, ok_len, pred = "", False, False, ""
        try:
            res = ask(qa_graph, text, doc, on_clarify=lambda c: None, use_golden=False)
            pred = res.get("sql") or ""
            r = getattr(res.get("final"), "result", None)
            gold = execute_sql(q["gold_sql"], row_limit=100000)
            if r is not None and r.success and gold.success:
                ok, ok_len = match(r.rows, gold.rows)
            elif not gold.success:
                err = f"gold failed: {gold.error}"
            status = res.get("status")
        except Exception as e:
            status, err = "error", f"{type(e).__name__}: {e}"
        for k in ("all", q["category"], q["db_id"]):
            stats[k][0] += ok
            stats[k][1] += 1
            lenient_stats[k][0] += ok_len
            lenient_stats[k][1] += 1
        ws.append([q["id"], q["db_id"], q["category"], q["question"], evidence, status, "yes" if ok else "no", pred,
                   q["gold_sql"], round(time.time() - t0, 1), err, "yes" if ok_len else "no"])
        wb.save(out)
        print(f"[{i}/{len(qs)}] {q['id']} {q['category']:<11} {'OK ' if ok else '-- '} {status}")
    s = wb.create_sheet("Summary", 0)
    s.append(["BIRD mini-dev (MySQL)", "evidence" if evidence else "no evidence", f"documentation: {doc_override or 'BIRD human descriptions'}"])
    for k in ["all", "simple", "moderate", "challenging"] + sorted(x for x in stats if x not in ("all", "simple", "moderate", "challenging")):
        if k in stats:
            c, n = stats[k]
            cl = lenient_stats[k][0]
            s.append([k, f"{c}/{n} = {100 * c / n:.1f}%", f"extra columns allowed: {cl}/{n} = {100 * cl / n:.1f}%"])
    s["A1"].font = Font(bold=True)
    wb.save(out)
    c, n = stats["all"]
    print(f"\nExecution accuracy: {c}/{n} = {100 * c / n:.1f}%  -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
