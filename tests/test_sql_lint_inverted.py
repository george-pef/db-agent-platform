"""
RATIO-INVERTED (07/12): a share / rate computed as all rows / matching rows (held-out 2 dashboard 'share of overdue
closed processes per law firm' = COUNT(*) * 1.0 / SUM(CASE WHEN completed > deadline ...): 4.6 shown as 4.6% and the
ranking of the firms reversed). Every gold SQL must stay silent. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_inverted.py
"""
import json
import sys

from qa.agents.sql_lint import lint_sql
from qa.indexing.doc_loader import load_documentation

U = load_documentation("generated_docs/schema_1_updated_documentation.json")
A = load_documentation("generated_docs/schema_1_documentation.json")
C = load_documentation("generated_docs/crm_dw_cryptic_documentation.json")
S = load_documentation("generated_docs/social_db_documentation.json")
passed = failed = 0


def fires(sql, q, D=U):
    return any(i.startswith("RATIO-INVERTED") for i in lint_sql(sql, q, D.columns, D.relationships))


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


q = "What is the share of closed legal processes whose Completed Date is after their Deadline Date per Law Firm Name?"
check("held-out 2 C3: COUNT(*) * 1.0 / SUM(CASE ...) -> fires", fires(
    "SELECT dim_law_firm.firm_name AS law_firm_name, COUNT(*) * 1.0 / SUM(CASE WHEN fact_process.completed_date_key > "
    "fact_process.deadline_date_key THEN 1 ELSE 0 END) AS share FROM fact_process JOIN dim_law_firm ON "
    "fact_process.law_firm_key = dim_law_firm.law_firm_key WHERE fact_process.process_status = 'Closed' "
    "GROUP BY dim_law_firm.firm_name", q))
check("same, corrected (part / whole) -> silent", not fires(
    "SELECT dim_law_firm.firm_name, SUM(CASE WHEN p.completed_date_key > p.deadline_date_key THEN 1 ELSE 0 END) / "
    "COUNT(*) AS share FROM fact_process p JOIN dim_law_firm ON p.law_firm_key = dim_law_firm.law_firm_key "
    "WHERE p.process_status = 'Closed' GROUP BY dim_law_firm.firm_name", q))
check("100 * COUNT(*) / NULLIF(COUNT(CASE ...), 0) -> fires", fires(
    "SELECT 100 * COUNT(*) / NULLIF(COUNT(CASE WHEN is_late = 1 THEN 1 END), 0) FROM fact_loan_payment",
    "What percentage of loan payments were late?", A))
check("COUNT(*) / SUM(IF(...)) -> fires", fires(
    "SELECT COUNT(*) / SUM(IF(is_resolved = 1, 1, 0)) AS resolved_rate FROM fact_customer_interaction",
    "What is the resolution rate of customer interactions?", A))
check("COUNT(*) / SUM(0/1 flag) -> fires", fires(
    "SELECT COUNT(*) / SUM(lp.is_late) FROM fact_loan_payment lp", "What is the late payment rate?", A))
check("cryptic schema, flag by profile -> fires", fires(
    "SELECT M_CMPGN.CMPGN_TP, COUNT(*) / SUM(T_CMRSP.CONV) FROM M_CMPGN JOIN T_CMRSP ON M_CMPGN.CMPGN_NO = "
    "T_CMRSP.CMPGN_NO GROUP BY M_CMPGN.CMPGN_TP", "What is the conversion rate for each campaign type?", C))
check("COUNT(*) / SUM(amount) is not a flag -> silent", not fires(
    "SELECT COUNT(*) / SUM(amount) FROM fact_transaction", "What is the rate of transactions per euro?", A))
check("no share word: transactions per active customer -> silent", not fires(
    "SELECT COUNT(*) / SUM(CASE WHEN c.is_active = 1 THEN 1 ELSE 0 END) FROM fact_transaction t JOIN dim_customer c "
    "ON t.customer_key = c.customer_key", "How many transactions are there per active customer?", A))
check("AVG(flag) * 100 -> silent", not fires(
    "SELECT AVG(is_late) * 100 FROM fact_loan_payment", "What percentage of loan payments were late?", A))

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
