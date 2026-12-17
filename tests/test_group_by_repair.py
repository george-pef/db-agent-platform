"""
Deterministic repair of MySQL 1055 / ONLY_FULL_GROUP_BY (qa/agents/sql_repair.py + refiner, 07/12): held-out 2
dashboards lost charts as 'No answer produced' when every candidate selected YEAR(date) but grouped by the month only
and the LLM fixer failed twice. The missing non-aggregated expressions are added to the GROUP BY; aggregates, window
functions, literals, output names and expressions of grouped columns are left alone. No LLM, no DB (the refiner's
executor and fixer are replaced by fakes).

Run:  PYTHONPATH=. python3proj tests/test_group_by_repair.py
"""
import sys
from types import SimpleNamespace as NS

import qa.agents.refiner as R
from qa.agents.sql_executor import ExecutionResult
from qa.agents.sql_repair import add_missing_group_by, is_group_by_error

passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


g = add_missing_group_by
q1 = ("SELECT dd.month_number, YEAR(dd.date_key) AS year, AVG(lp.outstanding_balance) AS avg_bal FROM fact_loan_payment AS lp "
      "JOIN dim_date AS dd ON lp.date_key = dd.date_key GROUP BY dd.month_number ORDER BY year, dd.month_number")
r1 = g(q1) or ""
check("held-out 2 G-C4: YEAR(dd.date_key) added to the GROUP BY", "GROUP BY dd.month_number, YEAR(dd.date_key)" in r1, r1)
check("ORDER BY the output name 'year' is not added", "ORDER BY year, dd.month_number" in r1 and r1.count("YEAR(") == 2, r1)
r2 = g("SELECT dd.year, dd.month_number, dd.month_name, COUNT(*) AS n FROM t JOIN dim_date dd ON t.d = dd.date_key "
       "GROUP BY dd.year, dd.month_number") or ""
check("month name added", r2.endswith("GROUP BY dd.year, dd.month_number, dd.month_name"), r2)
check("already complete -> None", g("SELECT dd.year, COUNT(*) FROM t JOIN dim_date dd ON t.d = dd.date_key GROUP BY dd.year") is None)
check("GROUP BY an output name counts as grouped",
      g("SELECT YEAR(d.date_key) AS yr, SUM(x) FROM t d GROUP BY yr") is None)
check("expression of grouped columns only -> None",
      g("SELECT YEAR(d.date_key) AS yr, SUM(x) FROM t d GROUP BY d.date_key") is None)
check("aggregates, window functions and literals are never added", g(
    "SELECT c.segment, 'x' AS tag, COUNT(*) AS n, SUM(COUNT(*)) OVER () AS total FROM c GROUP BY c.segment") is None)
r3 = g("SELECT s.name, s.city, AVG(v) FROM (SELECT b.name, b.city, a.v FROM a JOIN b ON a.k = b.k) s GROUP BY s.name") or ""
check("outer query of a sub-query repaired", r3.endswith("GROUP BY s.name, s.city"), r3)
r4 = g("SELECT b.name, COUNT(*) AS n FROM a JOIN b ON a.k = b.k GROUP BY b.name ORDER BY b.city") or ""
check("ORDER BY a non-grouped column added", r4.startswith("SELECT b.name, COUNT(*) AS n FROM a JOIN b ON a.k = b.k GROUP BY b.name, b.city"), r4)
check("no GROUP BY -> None", g("SELECT name FROM b") is None)
check("unparseable -> None", g("SELEC broken ((") is None)
check("1055 error recognised", is_group_by_error("(pymysql.err.OperationalError) (1055, \"Expression #2 of SELECT list ...\")")
      and is_group_by_error("... incompatible with sql_mode=only_full_group_by") and not is_group_by_error("(1054, unknown column)"))

# refiner: a 1055 error is repaired without spending an LLM attempt
ran, fixer_calls = [], []


def fake_execute(sql):
    ran.append(sql)
    if "YEAR(dd.date_key)" in sql and "GROUP BY dd.month_number, YEAR(dd.date_key)" not in sql:
        return ExecutionResult(success=False, columns=[], rows=[], row_count=0, error="(pymysql.err.OperationalError) (1055, \"Expression #2 of SELECT "
                                                    "list is not in GROUP BY clause\")")
    return ExecutionResult(success=True, columns=["m", "y", "v"], rows=[(7, 2024, 1.0)], row_count=1)


R.execute_sql = fake_execute
R._fix_sql = lambda *a, **kw: fixer_calls.append(a) or NS(sql=q1)
R._schema_metadata = lambda linked: ([], [])
R.lint_sql = lambda *a, **kw: []                # only the executor path is under test
out = R.refine_candidate("What is the trend of Outstanding Balance per month?", NS(), NS(sql=q1, strategy="direct"))
check("refiner: query repaired and executed", out.result.success and "GROUP BY dd.month_number, YEAR(dd.date_key)" in out.sql, out.sql)
check("refiner: no LLM fixer call", not fixer_calls, len(fixer_calls))
check("refiner: repair recorded in the history", any("1055" in h for h in out.fix_history), out.fix_history)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
