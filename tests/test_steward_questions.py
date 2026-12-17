"""
Best-practice questions for the data steward (core/steward_questions.py). The CONFLICT rule is tested with a
fake connection that returns the real cross-tab of is_resolved x interaction_outcome. No DB, no LLM.

Run:  PYTHONPATH=. python3proj tests/test_steward_questions.py
"""
import sys

from core.steward_questions import generate

col = lambda n, name, dt: {"column_name": n, "inferred_business_name": name, "data_type": dt}
doc = {"tables": [
    {"table_name": "fact_customer_interaction", "inferred_business_entity": "Customer Interaction",
     "columns": [col("date_key", "Date Key", "INT"), col("interaction_timestamp", "Interaction Timestamp", "DATETIME"),
                 col("is_resolved", "Is Resolved", "TINYINT(1)"), col("interaction_outcome", "Interaction Outcome", "VARCHAR(80)")]},
    {"table_name": "fact_loan_payment", "inferred_business_entity": "Loan Payment",
     "columns": [col("outstanding_balance", "Outstanding Balance", "DECIMAL(18,2)"), col("payment_amount", "Payment Amount", "DECIMAL(18,2)"),
                 col("currency_key", "Currency Key", "INT")]},
    {"table_name": "dim_account", "inferred_business_entity": "Account",
     "columns": [col("credit_limit", "Credit Limit", "DECIMAL(18,2)"), col("is_active", "Is Active", "TINYINT(1)")]},
    {"table_name": "dim_date", "inferred_business_entity": "Date", "columns": [col("fiscal_year", "Fiscal Year", "SMALLINT")]},
]}


class FakeConn:                      # outcome, SUM(is_resolved = 1), COUNT(*)  (crm_dw, rounded)
    def execute(self, q):
        class R:
            def all(self_):
                if "interaction_outcome" in str(q):
                    return [("Resolved", 650, 1000), ("Pending", 866, 1300), ("Escalated", 700, 1100), ("Closed", 2600, 2600)]
                return []
        return R()


passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


qs = generate(doc, FakeConn())
rules = {(q["rule"], q["table"]) for q in qs}
check("several dates on a fact -> DATES question", ("DATES", "fact_customer_interaction") in rules)
check("outstanding balance on a fact -> SNAPSHOT", ("SNAPSHOT", "fact_loan_payment") in rules)
check("credit limit of a dimension is not asked as SNAPSHOT", ("SNAPSHOT", "dim_account") not in rules)
check("is_active -> ACTIVE", ("ACTIVE", "dim_account") in rules)
check("amounts next to a currency -> CURRENCY", ("CURRENCY", "fact_loan_payment") in rules)
check("fiscal columns -> FISCAL", ("FISCAL", "dim_date") in rules)
conf = [q for q in qs if q["rule"] == "CONFLICT"]
check("is_resolved vs outcome disagreement found (with an example)", conf and "Pending" in conf[0]["question"], conf)
check("no CONFLICT without a connection", not any(q["rule"] == "CONFLICT" for q in generate(doc)))

# 10/12: agents sometimes answer in snake_case ('is_active'); anonymised column names (column_14)
snake = {"tables": [
    {"table_name": "dim_customer_2", "inferred_business_entity": "Customer",
     "columns": [col("column_27", "is_active", "TINYINT(1)")]},
    {"table_name": "fact_loan_payment_2", "inferred_business_entity": "Loan Payment",
     "columns": [col("column_9", "outstanding_balance", "DECIMAL(18,2)"), col("column_3", "payment_date", "DATE"),
                 col("column_4", "due_date", "DATE")]},
    {"table_name": "fact_customer_interaction_2", "inferred_business_entity": "Customer Interaction",
     "columns": [col("column_14", "is_resolved", "TINYINT(1)"), col("column_11", "interaction_outcome", "VARCHAR(80)")]},
]}


class FakeConnB2:
    def execute(self, q):
        class R:
            def all(self_):
                if "column_11" in str(q):
                    return [("Resolved", 650, 1000), ("Pending", 866, 1300), ("Closed", 2600, 2600)]
                return []
        return R()


sr = {(q["rule"], q["table"]) for q in generate(snake, FakeConnB2())}
check("snake_case business name 'is_active' -> ACTIVE", ("ACTIVE", "dim_customer_2") in sr, sr)
check("snake_case 'outstanding_balance' on a fact -> SNAPSHOT", ("SNAPSHOT", "fact_loan_payment_2") in sr, sr)
check("snake_case dates on a fact -> DATES", ("DATES", "fact_loan_payment_2") in sr, sr)
check("CONFLICT found with anonymised column names (word from the business name)",
      ("CONFLICT", "fact_customer_interaction_2") in sr, sr)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
