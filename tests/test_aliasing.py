"""
Semantic aliasing (qa/agents/aliasing.py, 06/12): names, translation in both directions and the aliased prompt
context. The translation must never change a query: every gold SQL goes physical -> alias -> physical and comes
back identical (sqlglot formatting). No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_aliasing.py
"""
import json
import sys

import sqlglot
from sqlglot import exp

from qa.agents.aliasing import AliasMap
from qa.agents.schema_linker import LinkedSchema, QuestionUnderstanding
from qa.indexing.doc_loader import load_documentation

C = AliasMap.from_path("generated_docs/eval_v2/crm_dw_cryptic_documentation.json")
A = AliasMap.from_path("generated_docs/eval_v2/schema_1_documentation.json")
passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"\n     {info}" if info and not cond else ""))


def same(a, b):
    n = lambda q: sqlglot.parse_one(q, read="mysql").sql(dialect="mysql")
    return n(a) == n(b)


# ---- names
check("cryptic table -> entity", C.table("T_TRX") == "transaction" and C.table("M_CAL") == "calendar")
check("cryptic column -> business name", C.column("T_TRX", "AMT") == "transaction_amount")
check("year stays 'year' (allowed name)", C.column("M_CAL", "YR") == "year")
check("readable schema barely changes", A.column("fact_transaction", "amount") in ("amount", "transaction_amount")
      and A.column("dim_date", "year") == "year")
doc = {"tables": [
    {"table_name": "T1", "inferred_business_entity": "Order", "columns": [
        {"column_name": "C1", "inferred_business_name": "Amount"},
        {"column_name": "C2", "inferred_business_name": "Amount"},
        {"column_name": "C3", "inferred_business_name": "c1"},
        {"column_name": "C4", "inferred_business_name": "(unresolved)"},
        {"column_name": "C5", "inferred_business_name": "Key"}]},
    {"table_name": "T2", "inferred_business_entity": "Unknown", "columns": []}]}
M = AliasMap(doc)
check("reserved table word gets a suffix", M.table("T1") == "order_table", M.table("T1"))
check("duplicate business names made unique", {M.column("T1", "C1"), M.column("T1", "C2")} == {"amount", "amount_2"})
check("alias never equals another physical column", M.column("T1", "C3") != "c1", M.column("T1", "C3"))
check("unresolved column keeps its physical name", M.column("T1", "C4") == "c4")
check("reserved column word gets a suffix", M.column("T1", "C5") == "key_value", M.column("T1", "C5"))
check("unknown entity keeps the physical table name", M.table("T2") == "t2")

# ---- alias -> physical (what the generator writes)
q = ("SELECT b.branch_name, SUM(t.transaction_amount) AS total FROM transaction AS t JOIN branch AS b "
     "ON t.branch_number = b.branch_number JOIN calendar AS c ON t.date_number = c.date_number "
     "WHERE c.year = 2025 GROUP BY b.branch_name ORDER BY total DESC LIMIT 5")
p = C.to_physical(q)
check("qualified columns through SQL aliases", same(p, "SELECT b.BRNCH_NM AS branch_name, SUM(t.AMT) AS total FROM T_TRX AS t JOIN M_BRNCH AS b "
      "ON t.BRNCH_NO = b.BRNCH_NO JOIN M_CAL AS c ON t.DT_NO = c.DT_NO WHERE c.YR = 2025 GROUP BY b.BRNCH_NM "
      "ORDER BY total DESC LIMIT 5"), p)
p = C.to_physical("SELECT transaction.transaction_amount FROM transaction WHERE transaction.fee_amount > 0")
check("qualified by the alias table name -> qualifier renamed", same(p, "SELECT T_TRX.AMT AS transaction_amount FROM T_TRX WHERE T_TRX.FEE_AMT > 0"), p)
p = C.to_physical("SELECT fee_amount, COUNT(*) FROM transaction GROUP BY fee_amount")
check("unqualified column of the only table", same(p, "SELECT FEE_AMT AS fee_amount, COUNT(*) FROM T_TRX GROUP BY FEE_AMT"), p)
p = C.to_physical("SELECT branch_name AS branch_name, SUM(transaction_amount) AS transaction_amount FROM transaction "
                  "JOIN branch ON transaction.branch_number = branch.branch_number GROUP BY branch_name "
                  "ORDER BY transaction_amount DESC")
check("output name = alias: column in SELECT/GROUP BY, output in ORDER BY", same(p,
      "SELECT BRNCH_NM AS branch_name, SUM(AMT) AS transaction_amount FROM T_TRX JOIN M_BRNCH "
      "ON T_TRX.BRNCH_NO = M_BRNCH.BRNCH_NO GROUP BY BRNCH_NM ORDER BY transaction_amount DESC"), p)
p = C.to_physical("SELECT T_TRX.AMT, transaction.fee_amount FROM T_TRX")
check("physical names left as they are (mixed vocabulary)", same(p, "SELECT T_TRX.AMT, T_TRX.FEE_AMT AS fee_amount FROM T_TRX"), p)
p = C.to_physical("WITH m AS (SELECT c.month_number AS mon, SUM(t.transaction_amount) AS v FROM transaction t "
                  "JOIN calendar c ON t.date_number = c.date_number GROUP BY c.month_number) SELECT mon, v FROM m "
                  "ORDER BY v DESC LIMIT 1")
check("CTE: inside translated, CTE outputs untouched", same(p,
      "WITH m AS (SELECT c.MON_NUM AS mon, SUM(t.AMT) AS v FROM T_TRX AS t JOIN M_CAL AS c ON t.DT_NO = c.DT_NO "
      "GROUP BY c.MON_NUM) SELECT mon, v FROM m ORDER BY v DESC LIMIT 1"), p)
p = C.to_physical("SELECT transaction_amount, RANK() OVER (ORDER BY transaction_amount DESC) AS r FROM transaction")
check("window ORDER BY refers to the column", same(p, "SELECT AMT AS transaction_amount, RANK() OVER (ORDER BY AMT DESC) AS r FROM T_TRX"), p)
p = C.to_physical("SELECT m.month_number, m.v FROM (SELECT c.month_number, SUM(t.transaction_amount) AS v FROM "
                  "transaction t JOIN calendar c ON t.date_number = c.date_number GROUP BY c.month_number) m")
check("subquery output keeps its name for the outer query", same(p,
      "SELECT m.month_number, m.v FROM (SELECT c.MON_NUM AS month_number, SUM(t.AMT) AS v FROM T_TRX AS t JOIN M_CAL AS c "
      "ON t.DT_NO = c.DT_NO GROUP BY c.MON_NUM) AS m"), p)
phys = ("SELECT lp.YR, lp.n FROM (SELECT c.YR, COUNT(*) AS n FROM T_LNPMT t JOIN M_CAL c ON t.DT_NO = c.DT_NO "
        "GROUP BY c.YR) lp")
back = C.to_physical(C.to_alias(phys))
check("fixer path: outer query keeps reading the physical output name (C dev Q39)", same(back,
      "SELECT lp.YR, lp.n FROM (SELECT c.YR AS YR, COUNT(*) AS n FROM T_LNPMT AS t JOIN M_CAL AS c ON t.DT_NO = c.DT_NO "
      "GROUP BY c.YR) AS lp"), back)
check("NOT_ANSWERABLE untouched", C.to_physical("SELECT 'NOT_ANSWERABLE' AS reason") == "SELECT 'NOT_ANSWERABLE' AS reason")
check("unparsable SQL returned unchanged", C.to_physical("SELEC broken FROM") == "SELEC broken FROM")

# ---- physical -> alias (what the fixer sees) and messages
a = C.to_alias("SELECT COUNT(T_CMRSP.CONV) FROM T_CMRSP")
check("physical -> alias", same(a, "SELECT COUNT(customer_response.conversion_value) FROM customer_response"), a)
m = C.text_to_alias("FLAG-COUNT: COUNT(T_CMRSP.CONV) counts every row ... T_CMRSP.CONV [Conversion Value] is a 0/1 flag")
check("lint message translated", "customer_response.conversion_value" in m and "T_CMRSP" not in m, m)
m = C.text_to_alias("(1054, \"Unknown column 'T_TRX.FOO' in 'field list'\")")
check("unknown column in a DB error: table translated, column kept", "transaction.FOO" in m, m)

# ---- aliased prompt context
D = load_documentation("generated_docs/eval_v2/crm_dw_cryptic_documentation.json")
cols = [c for c in D.columns if c.table_name in ("T_TRX", "M_BRNCH")][:6]
ls = LinkedSchema(understanding=QuestionUnderstanding(is_answerable=True, complexity="simple", is_ambiguous=False),
                  relevant_columns=cols, all_relationships=D.relationships,
                  alias_doc="generated_docs/eval_v2/crm_dw_cryptic_documentation.json")
ctx = ls.to_prompt_context()
check("context uses aliases, no physical names", "Table: transaction" in ctx and "T_TRX" not in ctx and "AMT (" not in ctx, ctx[:400])
ls.alias_doc = ""
check("without aliasing the context is unchanged", "Table: T_TRX" in ls.to_prompt_context())

# ---- round trip of every gold SQL (readable schema)
gold = []
for f in ("qa_gold_crm_dw", "qa_heldout_crm_dw", "qa_heldout2_crm_dw"):
    gold += [g["gold_sql"] for g in json.load(open(f"evaluation/{f}.json", encoding="utf-8")) if g.get("gold_sql")]
def plain(q):        # output names added to bare columns do not change the rows
    t = sqlglot.parse_one(q, read="mysql")
    for a in list(t.find_all(exp.Alias)):
        if isinstance(a.this, exp.Column):
            a.replace(a.this.copy())
    return t.sql(dialect="mysql")


bad = [g for g in gold if plain(A.to_physical(A.to_alias(g))) != plain(g)]
check(f"round trip identical for all {len(gold)} gold SQL", not bad, bad[:2])

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
