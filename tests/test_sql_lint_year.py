"""
YEAR-MISSING (05/12): the question names a year but the query never restricts to it (development errors of
Condition C: 'top 5 branches in 2025' and 'fees in 2026' answered over all years). Any form of the year in the
query counts as a filter; every gold SQL (development, held-out, held-out 2, social) must stay silent. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_year.py
"""
import json
import sys

from qa.agents.sql_lint import lint_sql
from qa.indexing.doc_loader import load_documentation

A = load_documentation("generated_docs/schema_1_documentation.json")
passed = failed = 0


def fires(sql, q):
    return any(i.startswith("YEAR-MISSING") for i in lint_sql(sql, q, A.columns, A.relationships))


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


q = "Which 5 branches had the highest transaction volume in 2025?"
no_year = ("SELECT b.branch_name, SUM(t.amount) AS v FROM fact_transaction t JOIN dim_branch b "
           "ON t.branch_key = b.branch_key GROUP BY b.branch_name ORDER BY v DESC LIMIT 5")
check("C dev Q32: no 2025 filter -> fires", fires(no_year, q))
check("YEAR(d.year) = 2025 -> silent", not fires(
    "SELECT b.branch_name FROM fact_transaction t JOIN dim_branch b ON t.branch_key = b.branch_key JOIN dim_date d "
    "ON t.date_key = d.date_key WHERE d.year = 2025 GROUP BY b.branch_name ORDER BY SUM(t.amount) DESC LIMIT 5", q))
check("integer key range -> silent", not fires(no_year.replace("GROUP BY", "WHERE t.date_key BETWEEN 20250101 AND 20251231 GROUP BY"), q))
check("date literal -> silent", not fires(no_year.replace("GROUP BY", "WHERE t.transaction_timestamp >= '2025-01-01' GROUP BY"), q))
check("no year in the question -> silent", not fires(no_year, "Which 5 branches had the highest transaction volume?"))
check("two years, one missing -> fires", fires(no_year.replace("GROUP BY", "WHERE YEAR(t.transaction_timestamp) = 2024 GROUP BY"),
                                              "Compare branch volume in 2024 and 2025"))
check("NOT_ANSWERABLE -> silent", not fires("SELECT 'NOT_ANSWERABLE' AS reason", "Mobile app downloads in 2025?"))
check("message names the year", any("2025" in i for i in lint_sql(no_year, q, A.columns, A.relationships)
                                    if i.startswith("YEAR-MISSING")))

gold = []
for f in ("qa_gold_crm_dw", "qa_heldout_crm_dw", "qa_heldout2_crm_dw", "qa_gold_social_db"):
    gold += json.load(open(f"evaluation/{f}.json", encoding="utf-8"))
fp = [g["id"] for g in gold if g.get("gold_sql") and fires(g["gold_sql"], g["question"])]
check(f"no false positive on {sum(1 for g in gold if g.get('gold_sql'))} gold SQL", not fp, fp)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
