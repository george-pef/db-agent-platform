"""
WRONG-JOIN-TARGET (live 29/11, schema_1_updated): "How many branches per city?" was answered with
dim_branch.geography_key = dim_law_firm.law_firm_key, because dim_law_firm also has a City column. A documented
foreign key may only be joined to the table it refers to. Every gold SQL (crm_dw, both documentations) and the
social_db gold must stay silent. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_jointarget.py
"""
import glob
import json
import sys

from qa.agents.sql_lint import lint_sql
from qa.indexing.doc_loader import load_documentation

A = load_documentation("generated_docs/schema_1_documentation.json")
U = load_documentation("generated_docs/schema_1_updated_documentation.json")
S = load_documentation("generated_docs/social_db_documentation.json")
passed = failed = 0


def fires(sql, doc=U, q="q"):
    return any(i.startswith("WRONG-JOIN-TARGET") for i in lint_sql(sql, q, doc.columns, doc.relationships))


def check(name, cond):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


check("live case: geography_key = law_firm_key",
      fires("SELECT dim_law_firm.city, COUNT(dim_branch.branch_key) FROM dim_branch JOIN dim_law_firm "
            "ON dim_branch.geography_key = dim_law_firm.law_firm_key GROUP BY dim_law_firm.city"))
check("reversed order and aliases",
      fires("SELECT f.city, COUNT(*) FROM dim_branch b JOIN dim_law_firm f ON f.law_firm_key = b.geography_key GROUP BY f.city"))
check("fixer's second attempt: two primary keys (geography_key = law_firm_key)",
      fires("SELECT f.city, COUNT(*) FROM dim_branch b JOIN dim_geography g ON b.geography_key = g.geography_key "
            "JOIN dim_law_firm f ON g.geography_key = f.law_firm_key GROUP BY f.city"))
check("documented join -> silent",
      not fires("SELECT g.city, COUNT(*) FROM dim_branch b JOIN dim_geography g ON b.geography_key = g.geography_key GROUP BY g.city"))
check("role-playing dates (several FKs to dim_date) -> silent",
      not fires("SELECT d.year, COUNT(*) FROM fact_process p JOIN dim_date d ON p.completed_date_key = d.date_key GROUP BY d.year"))
check("two facts on a shared key -> left to the chasm-trap check",
      not fires("SELECT COUNT(*) FROM fact_transaction t JOIN fact_account_balance b ON t.account_key = b.account_key", A))
check("subquery drill-across -> silent",
      not fires("SELECT x.k, x.n FROM (SELECT account_key AS k, COUNT(*) AS n FROM fact_transaction GROUP BY account_key) x"))
gold = [q for f in ("evaluation/qa_gold_crm_dw.json", "evaluation/qa_heldout_crm_dw.json", "evaluation/qa_heldout2_crm_dw.json")
        for q in json.load(open(f, encoding="utf-8")) if q.get("gold_sql")]
fp = [q["id"] for q in gold if fires(q["gold_sql"], A, q["question"]) or fires(q["gold_sql"], U, q["question"])]
check(f"{len(gold)} crm_dw gold SQL (schema_1 and schema_1_updated) -> no false positive {fp}", not fp)
social = [q for f in glob.glob("evaluation/qa_gold_social*.json") for q in json.load(open(f, encoding="utf-8")) if q.get("gold_sql")]
fp = [q["id"] for q in social if fires(q["gold_sql"], S, q["question"])]
check(f"{len(social)} social_db gold SQL -> no false positive {fp}", not fp)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
