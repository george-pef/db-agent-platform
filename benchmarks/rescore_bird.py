"""
Re-scores a BIRD results workbook without the LLM (06/12): executes the stored predicted SQL and the gold SQL again
and applies run_bird.match (numbers to 4 decimals; strict BIRD metric and extra-columns-allowed). Used for the runs
made before the executor accepted OFFSET and before the numeric tolerance.

  PYTHONPATH=. python3proj benchmarks/rescore_bird.py benchmarks/bird_results_<...>.xlsx
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

load_dotenv()
os.environ["DB_NAME"] = "BIRD"


def main(path):
    import openpyxl
    from benchmarks.run_bird import match
    from qa.agents.sql_executor import execute_sql
    wb = openpyxl.load_workbook(path)
    ws = wb["Per question"]
    if ws.cell(1, 12).value is None:
        ws.cell(1, 12, "correct (extra columns allowed)")
    stats, lenient = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for row in ws.iter_rows(min_row=2):
        qid, db, cat, pred, gold_sql = row[0].value, row[1].value, row[2].value, row[7].value, row[8].value
        ok = ok_len = False
        err = ""
        gold = execute_sql(gold_sql, row_limit=100000)
        if not gold.success:
            err = f"gold failed: {gold.error}"
        elif pred:
            r = execute_sql(pred)
            if r.success:
                ok, ok_len = match(r.rows, gold.rows)
        row[6].value, row[10].value = ("yes" if ok else "no"), err
        ws.cell(row[0].row, 12, "yes" if ok_len else "no")
        for k in ("all", cat, db):
            stats[k][0] += ok; stats[k][1] += 1
            lenient[k][0] += ok_len; lenient[k][1] += 1
    s = wb["Summary"]
    for r in range(s.max_row, 1, -1):
        s.delete_rows(r)
    for k in ["all", "simple", "moderate", "challenging"] + sorted(x for x in stats if x not in ("all", "simple", "moderate", "challenging")):
        if k in stats:
            c, n = stats[k]
            s.append([k, f"{c}/{n} = {100 * c / n:.1f}%", f"extra columns allowed: {lenient[k][0]}/{n} = {100 * lenient[k][0] / n:.1f}%"])
    wb.save(path)
    c, n = stats["all"]
    print(f"{path}: strict {c}/{n} = {100 * c / n:.1f}%, extra columns allowed {lenient['all'][0]}/{n}")


if __name__ == "__main__":
    main(sys.argv[1])
