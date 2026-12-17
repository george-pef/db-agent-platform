"""
FLAG-COUNT (05/12): COUNT of a 0/1 column counts every row with a value, the 0s included (development error of
Condition C, also seen in A_run3 and B2_run3: 'conversion rate per campaign type' = COUNT(converted) / COUNT(*) = 1).
Works from the documentation only (type or profile 0/1), so it covers the readable and the cryptic schema; every
gold SQL must stay silent. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_flagcount.py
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
    return any(i.startswith("FLAG-COUNT") for i in lint_sql(sql, q, D.columns, D.relationships))


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


q = "What is the conversion rate for each campaign type?"
check("C dev Q23 (cryptic): COUNT(T_CMRSP.CONV) -> fires", fires(
    "SELECT M_CMPGN.CMPGN_TP, COUNT(T_CMRSP.CONV) / COUNT(T_CMRSP.CMPGN_NO) AS rate FROM M_CMPGN JOIN T_CMRSP "
    "ON M_CMPGN.CMPGN_NO = T_CMRSP.CMPGN_NO GROUP BY M_CMPGN.CMPGN_TP", q, C))
check("readable schema with alias: COUNT(r.converted) -> fires", fires(
    "SELECT cp.campaign_type, COUNT(r.converted) / COUNT(*) FROM fact_campaign_response r JOIN dim_campaign cp "
    "ON r.campaign_key = cp.campaign_key GROUP BY cp.campaign_type", q))
check("boolean type (is_late) -> fires", fires(
    "SELECT COUNT(lp.is_late) FROM fact_loan_payment lp", "How many loan payments were late?"))
check("AVG(flag) -> silent", not fires(
    "SELECT cp.campaign_type, AVG(r.converted) FROM fact_campaign_response r JOIN dim_campaign cp "
    "ON r.campaign_key = cp.campaign_key GROUP BY cp.campaign_type", q))
check("SUM(flag) -> silent", not fires("SELECT SUM(is_late) FROM fact_loan_payment", "How many loan payments were late?"))
check("COUNT(flag) with flag = 1 filter -> silent", not fires(
    "SELECT COUNT(is_late) FROM fact_loan_payment WHERE is_late = 1", "How many loan payments were late?"))
check("COUNT(DISTINCT ...) -> silent", not fires(
    "SELECT COUNT(DISTINCT customer_key) FROM fact_campaign_response WHERE responded = 1",
    "How many customers responded to at least one campaign?"))
check("COUNT of a non-flag integer -> silent", not fires(
    "SELECT COUNT(days_late) FROM fact_loan_payment", "How many loan payments are there?"))

gold, n = [], 0
for f, D in (("qa_gold_crm_dw", A), ("qa_heldout_crm_dw", A), ("qa_heldout2_crm_dw", A), ("qa_gold_social_db", S)):
    for g in json.load(open(f"evaluation/{f}.json", encoding="utf-8")):
        if g.get("gold_sql"):
            n += 1
            if fires(g["gold_sql"], g["question"], D):
                gold.append(g["id"])
check(f"no false positive on {n} gold SQL", not gold, gold)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
