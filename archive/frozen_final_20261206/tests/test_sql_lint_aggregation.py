"""
Isolated test for the DOC-AGGREGATION and MONTH-WITHOUT-YEAR checks of
qa/agents/sql_lint.py (no LLM, no DB). Cases come from the P4 v2 run (24/10) and
the SOCIAL_run1 of the P2 evaluation; false-positive guard on all gold SQL.

Run:  PYTHONPATH=. python3proj tests/test_sql_lint_aggregation.py
"""
import json

from qa.indexing.doc_loader import load_documentation
from qa.agents.sql_lint import lint_sql

S = load_documentation("generated_docs/social_db_documentation.json")
A = load_documentation("generated_docs/schema_1_documentation.json")
passed = failed = 0


def new(issues):
    return [i for i in issues if i.startswith(("DOC-AGGREGATION", "MONTH-WITHOUT-YEAR", "SEMI-ADDITIVE OVER TIME"))]


def expect(name, question, sql, doc, fire):
    global passed, failed
    r = new(lint_sql(sql, question, doc.columns, doc.relationships))
    ok = bool(r) == fire
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   {r}"))
    passed += ok
    failed += not ok


# DOC-AGGREGATION
expect("AVG of daily average (S1, SOCIAL Q6)", "average sentiment score per brand",
       "SELECT b.brand_name, AVG(f.avg_sentiment_score) FROM fact_sentiment_daily f JOIN dim_brand b ON f.brand_key=b.brand_key GROUP BY b.brand_name", S, True)
expect("AVG of daily percentage (S1 ranking)", "ranking of brands by negative share",
       "SELECT b.brand_name, AVG(fact_sentiment_daily.negative_pct) FROM fact_sentiment_daily JOIN dim_brand b ON fact_sentiment_daily.brand_key=b.brand_key GROUP BY b.brand_name", S, True)
expect("AVG of daily average, no join (SOCIAL Q3)", "What is the average sentiment score of all posts?",
       "SELECT AVG(avg_sentiment_score) AS average_sentiment_score FROM fact_sentiment_daily", S, True)
expect("weighted average is fine", "trend of sentiment per month",
       "SELECT YEAR(date_key) y, MONTH(date_key) m, SUM(avg_sentiment_score*post_count)/SUM(post_count) FROM fact_sentiment_daily GROUP BY YEAR(date_key), MONTH(date_key)", S, False)
expect("AVG of post-level score is fine", "avg sentiment per brand",
       "SELECT b.brand_name, AVG(p.sentiment_score) FROM fact_post p JOIN dim_brand b ON p.brand_key=b.brand_key GROUP BY b.brand_name", S, False)

# MONTH-WITHOUT-YEAR
expect("trend grouped by month_name only (C2)", "What is the Transaction Amount (total) per Channel Name per month?",
       "SELECT c.channel_name, d.month_name, SUM(t.amount) FROM fact_transaction t JOIN dim_channel c ON c.channel_key=t.channel_key JOIN dim_date d ON t.date_key=d.date_key GROUP BY c.channel_name, d.month_name", A, True)
expect("trend grouped by MONTH() only", "How has the number changed per month?",
       "SELECT MONTH(t.transaction_timestamp) m, COUNT(*) FROM fact_transaction t GROUP BY MONTH(t.transaction_timestamp)", A, True)
expect("year + month_name is fine (C1)", "What is the trend of Payment Amount (total) per month?",
       "SELECT d.year, d.month_name, SUM(f.payment_amount) FROM fact_loan_payment f JOIN dim_date d ON f.date_key=d.date_key GROUP BY d.year, d.month_name", A, False)
expect("seasonality question is fine", "Which month of the year has most transactions?",
       "SELECT d.month_name, COUNT(*) FROM fact_transaction t JOIN dim_date d ON t.date_key=d.date_key GROUP BY d.month_name", A, False)
expect("DATE_FORMAT %Y-%m aliased as month (SOCIAL Q11)", "How many posts were published each month?",
       "SELECT DATE_FORMAT(posted_at, '%Y-%m') AS month, COUNT(post_key) AS post_count FROM fact_post GROUP BY month ORDER BY month", S, False)
expect("MONTHNAME aliased as month", "How many posts were published each month?",
       "SELECT MONTHNAME(posted_at) AS month, COUNT(*) FROM fact_post GROUP BY month", S, True)

gold = json.load(open("evaluation/qa_gold_crm_dw.json", encoding="utf-8"))
fired = [g["id"] for g in gold if g.get("gold_sql") and new(lint_sql(g["gold_sql"], g["question"], A.columns, A.relationships))]
ok = not fired
print(f"{'PASS' if ok else 'FAIL'}  gold SQL crm_dw: new checks fire on {len(fired)} {fired}")
passed += ok
failed += not ok

# SEMI-ADDITIVE OVER TIME (22/11, Phase 7 H-C1: 4,018M summed over every payment instead of 252M)
expect("SUM of outstanding balance over all payments", "What is the total outstanding balance for loans?",
       "SELECT SUM(outstanding_balance) FROM fact_loan_payment", A, True)
expect("…per segment, still over time", "Total outstanding balance by customer segment",
       "SELECT s.segment_name, SUM(f.outstanding_balance) FROM fact_loan_payment f JOIN dim_customer c ON f.customer_key = c.customer_key "
       "JOIN dim_customer_segment s ON c.segment_key = s.segment_key GROUP BY s.segment_name", A, True)
expect("latest balance per account → ok", "What is the total outstanding balance for loans?",
       "SELECT SUM(f.outstanding_balance) FROM fact_loan_payment f JOIN (SELECT account_key, MAX(payment_number) m "
       "FROM fact_loan_payment GROUP BY account_key) x ON x.account_key = f.account_key AND x.m = f.payment_number", A, False)
expect("balance per month → ok", "Total closing balance per month",
       "SELECT d.year, d.month_number, SUM(b.closing_balance) FROM fact_account_balance b JOIN dim_date d ON b.date_key = d.date_key "
       "GROUP BY d.year, d.month_number", A, False)

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
