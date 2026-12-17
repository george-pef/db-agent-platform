"""
CONTRADICTING-FILTER (UI test T10, 29/11): the user asked "I want active and inactive branches" and the SQL kept
WHERE is_active = 1. The lint fires only when the question explicitly asks for inactive rows too; a plain question
("how many branches") is a business rule for the data steward, not for the lint. Every gold SQL must stay silent.
No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_active.py
"""
import json
import sys

from qa.agents.sql_lint import lint_sql
from qa.indexing.doc_loader import load_documentation

A = load_documentation("generated_docs/schema_1_documentation.json")
passed = failed = 0


def fires(sql, q):
    return any(i.startswith("CONTRADICTING-FILTER") for i in lint_sql(sql, q, A.columns, A.relationships))


def check(name, cond):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


sql = "SELECT COUNT(DISTINCT branch_key) AS n FROM dim_branch WHERE is_active = 1"
check("T10 'active and inactive branches' + is_active = 1", fires(sql, "I want active and inactive branches"))
check("'inactive' with alias b.is_active = 1",
      fires("SELECT b.city, COUNT(*) FROM dim_branch b WHERE b.is_active = 1 GROUP BY b.city",
            "How many branches per city, including inactive ones?"))
check("'regardless of status'", fires(sql, "How many branches do we have regardless of their status?"))
check("no filter -> silent", not fires("SELECT COUNT(*) FROM dim_branch", "I want active and inactive branches"))
check("is_active = 0 asked -> silent",
      not fires("SELECT COUNT(*) FROM dim_branch WHERE is_active = 0", "How many inactive branches are there?"))
check("plain question -> silent (steward decides)", not fires(sql, "How many branches does the bank have?"))
check("asks active -> silent", not fires(sql, "How many active branches do we have?"))
check("SCD current-version flag untouched",
      not fires("SELECT COUNT(*) FROM dim_customer WHERE scd_is_current = 1", "How many customers, active and inactive?"))
q10 = "How many branches do we have per city? — correction: want total, not per city"
per_city = ("SELECT dim_geography.city, COUNT(*) FROM dim_branch JOIN dim_geography ON dim_branch.geography_key = "
            "dim_geography.geography_key GROUP BY dim_geography.city")
rules = lambda sql, q: {i.split(":")[0] for i in lint_sql(sql, q, A.columns, A.relationships)}
check("T10 correction 'not per city' with GROUP BY city -> BREAKDOWN-UNWANTED", "BREAKDOWN-UNWANTED" in rules(per_city, q10))
check("the single total -> silent (no BREAKDOWN-MISSING either)",
      not rules("SELECT COUNT(*) FROM dim_branch", q10) & {"BREAKDOWN-UNWANTED", "BREAKDOWN-MISSING"})
gold = [q for f in ("evaluation/qa_gold_crm_dw.json", "evaluation/qa_heldout_crm_dw.json", "evaluation/qa_heldout2_crm_dw.json")
        for q in json.load(open(f, encoding="utf-8")) if q.get("gold_sql")]
fp = [q["id"] for q in gold if fires(q["gold_sql"], q["question"])]
check(f"{len(gold)} gold SQL -> no false positive {fp}", not fp)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
