"""
FLAG-MISSING (05/12): the question uses the state recorded by a 0/1 flag of a table in the query ('customers who
responded', 'resolved interactions') but the query never uses the flag (development error of Condition C, Q33:
9,684 contacted customers instead of 7,040 who responded). Only participles trigger it, so nouns that name the
entity ('campaign responses', 'loan payments') stay silent; every gold SQL must stay silent. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_flagmissing.py
"""
import json
import sys

from qa.agents.sql_lint import lint_sql
from qa.indexing.doc_loader import load_documentation

A = load_documentation("generated_docs/schema_1_documentation.json")
C = load_documentation("generated_docs/crm_dw_cryptic_documentation.json")
S = load_documentation("generated_docs/social_db_documentation.json")
passed = failed = 0


def fires(sql, q, D=A):
    return any(i.startswith("FLAG-MISSING") for i in lint_sql(sql, q, D.columns, D.relationships))


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


q = "How many customers responded to at least one campaign?"
check("C dev Q33 (cryptic): no RESP filter -> fires",
      fires("SELECT COUNT(DISTINCT T_CMRSP.CUST_NO) FROM T_CMRSP", q, C))
check("readable: no responded filter -> fires",
      fires("SELECT COUNT(DISTINCT customer_key) FROM fact_campaign_response", q))
check("responded = 1 -> silent",
      not fires("SELECT COUNT(DISTINCT customer_key) FROM fact_campaign_response WHERE responded = 1", q))
check("'resolved' answered with the outcome text -> fires (flag rule)", fires(
    "SELECT AVG(satisfaction_score) FROM fact_customer_interaction WHERE interaction_outcome = 'Resolved'",
    "What is the average satisfaction score of resolved customer interactions?"))
check("noun 'campaign responses' -> silent", not fires(
    "SELECT p.product_name, SUM(r.revenue_generated) FROM fact_campaign_response r JOIN dim_product p "
    "ON r.product_key = p.product_key GROUP BY p.product_name",
    "How much revenue did campaign responses generate for each product?"))
check("noun 'loan payments' -> silent", not fires(
    "SELECT SUM(interest_amount) FROM fact_loan_payment", "How much interest have we collected from loan payments?"))
check("flag of a table not in the query -> silent", not fires(
    "SELECT COUNT(*) FROM dim_customer", "How many customers have converted?"))
check("NOT_ANSWERABLE -> silent", not fires("SELECT 'NOT_ANSWERABLE' AS reason", q))

n, fp = 0, []
for f, D in (("qa_gold_crm_dw", A), ("qa_heldout_crm_dw", A), ("qa_heldout2_crm_dw", A), ("qa_gold_social_db", S)):
    for g in json.load(open(f"evaluation/{f}.json", encoding="utf-8")):
        if g.get("gold_sql"):
            n += 1
            if fires(g["gold_sql"], g["question"], D):
                fp.append(g["id"])
check(f"no false positive on {n} gold SQL", not fp, fp)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
