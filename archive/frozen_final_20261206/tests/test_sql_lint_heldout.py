"""
SQL checks added after the held-out Q&A evaluation (24/11): UNUSED-JOIN, UNLABELED-GROUPS, BREAKDOWN-MISSING,
KEY-AS-LABEL. Positive cases are the real wrong SQL of the held-out run; negative cases are their correct
versions, a deliberate self-join, and every gold SQL (45 development + 17 held-out): none may fire.
No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_heldout.py
"""
import json
import sys

from qa.agents.sql_lint import lint_sql
from qa.indexing.doc_loader import load_documentation

A = load_documentation("generated_docs/schema_1_documentation.json")
B2 = load_documentation("generated_docs/crm_dw_anonymized_2_documentation.json")
NEW = ("UNUSED-JOIN", "UNLABELED-GROUPS", "BREAKDOWN-MISSING", "KEY-AS-LABEL", "PROFILE-ATTRIBUTE")
passed = failed = 0


def rules(sql, q, doc=A):
    return {i.split(":")[0] for i in lint_sql(sql, q, doc.columns, doc.relationships) if i.startswith(NEW)}


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


# --- must fire (held-out run, Condition A)
q10 = "What share of transactions in 2025 were made through digital channels?"
sql10 = ("SELECT COUNT(*) AS total, SUM(CASE WHEN dim_channel.channel_category = 'Digital' THEN 1 ELSE 0 END) AS digital "
         "FROM fact_transaction JOIN dim_channel ON dim_channel.channel_key = fact_transaction.channel_key "
         "JOIN dim_branch ON fact_transaction.branch_key = dim_branch.branch_key "
         "JOIN dim_date ON fact_transaction.date_key = dim_date.date_key WHERE dim_date.year = 2025")
check("H10 unused join to branches (drops 60% of rows)", "UNUSED-JOIN" in rules(sql10, q10), rules(sql10, q10))
sql13 = ("SELECT COUNT(DISTINCT customer_key) AS customer_count FROM fact_customer_account_relationship WHERE is_active = 1 "
         "GROUP BY customer_key HAVING COUNT(account_key) > 1")
check("H13 count over groups (one unlabeled row per customer)", "UNLABELED-GROUPS" in rules(sql13, "How many customers hold more than one account?"))
check("H7 'in each region' without GROUP BY", "BREAKDOWN-MISSING" in rules(
    "SELECT COUNT(dim_customer.customer_key) AS customer_count FROM dim_customer", "How many customers do we have in each region?"))
q14 = "Which employee handled the most customer interactions in 2025, and what was their average satisfaction score?"
sql14 = ("SELECT dim_employee.employee_key, COUNT(fact_customer_interaction.interaction_key) AS n, AVG(fact_customer_interaction.satisfaction_score) "
         "FROM fact_customer_interaction JOIN dim_employee ON fact_customer_interaction.employee_key = dim_employee.employee_key "
         "WHERE YEAR(fact_customer_interaction.interaction_timestamp) = 2025 GROUP BY dim_employee.employee_key ORDER BY n DESC LIMIT 1")
check("H14 employee answered by key", "KEY-AS-LABEL" in rules(sql14, q14))
msg = [i for i in lint_sql(sql14, q14, A.columns, A.relationships) if i.startswith("KEY-AS-LABEL")]
check("H14 message names the name column (full_name)", msg and "full_name" in msg[0], msg)
sqlb2 = ("SELECT dim_employee_2.column_1 AS employee_id, AVG(fact_customer_interaction_2.column_13) FROM fact_customer_interaction_2 "
         "JOIN dim_employee_2 ON fact_customer_interaction_2.column_5 = dim_employee_2.column_1 GROUP BY dim_employee_2.column_1 LIMIT 1")
check("H14 also on the anonymised schema (B2)", "KEY-AS-LABEL" in rules(sqlb2, q14, B2), rules(sqlb2, q14, B2))

# PROFILE-ATTRIBUTE (25/11): the customer's preferred channel used for the channel of an event
pref = ("SELECT c.preferred_channel, COUNT(*) FROM fact_customer_interaction i JOIN dim_customer c ON i.customer_key = c.customer_key "
        "GROUP BY c.preferred_channel")
check("preferred channel used for 'interactions per channel'", "PROFILE-ATTRIBUTE" in rules(pref, "How many interactions per channel category?"))
b2pref = ("SELECT dim_customer_2.column_25, COUNT(fact_customer_interaction_2.column_1) FROM fact_customer_interaction_2 JOIN dim_customer_2 "
          "ON fact_customer_interaction_2.column_4 = dim_customer_2.column_1 GROUP BY dim_customer_2.column_25")
check("…also on B2 ('Channel of Registration')", "PROFILE-ATTRIBUTE" in rules(b2pref, "How many customer interactions took place through each channel category?", B2))

# --- must NOT fire
check("question that asks for the preferred channel", not rules("SELECT preferred_channel, COUNT(*) FROM dim_customer GROUP BY preferred_channel",
                                                                "How many customers per preferred channel?"))
check("H10 without the branch join", not rules(sql10.replace(
    "JOIN dim_branch ON fact_transaction.branch_key = dim_branch.branch_key ", ""), q10))
check("H13 counted in an outer query", not rules(f"SELECT COUNT(*) FROM ({sql13}) t", "How many customers hold more than one account?"))
check("grouped with its label", not rules("SELECT g.region, COUNT(*) FROM dim_customer c JOIN dim_geography g ON c.geography_key = g.geography_key GROUP BY g.region",
                                          "How many customers do we have in each region?"))
check("'average per customer' is a ratio, not a breakdown", not rules(
    "SELECT COUNT(*) / COUNT(DISTINCT customer_key) FROM dim_account", "What is the average number of accounts per customer?"))
check("H14 with the name", not rules(sql14.replace("SELECT dim_employee.employee_key,", "SELECT dim_employee.full_name,")
                                      .replace("GROUP BY dim_employee.employee_key", "GROUP BY dim_employee.employee_key, dim_employee.full_name"), q14))
check("self-join used as the filter (managers who manage someone)", not rules(
    "SELECT COUNT(DISTINCT m.employee_key) FROM dim_employee m JOIN dim_employee s ON m.employee_key = s.manager_employee_key",
    "How many employees manage other employees?"))
check("join to a fact on the MANY side (existence filter) is not flagged", not rules(
    "SELECT COUNT(DISTINCT c.customer_key) FROM dim_customer c JOIN fact_campaign_response r ON r.customer_key = c.customer_key",
    "How many customers received at least one campaign?"))
gold = json.load(open("evaluation/qa_gold_crm_dw.json", encoding="utf-8")) + json.load(open("evaluation/qa_heldout_crm_dw.json", encoding="utf-8"))
fp = [(g["id"], rules(g["gold_sql"], g["question"])) for g in gold if g.get("gold_sql") and rules(g["gold_sql"], g["question"])]
check(f"no false positive on {sum(1 for g in gold if g.get('gold_sql'))} gold SQL (development + held-out)", not fp, fp)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
