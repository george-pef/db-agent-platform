"""
Safety check of the SQL executor (qa/agents/sql_executor._is_safe_select, 06/12): read-only single SELECT/WITH
statements only, but OFFSET and the REPLACE() string function are legitimate. Reproduces BIRD gold B138
('LIMIT 1 OFFSET 1' was refused because 'SET ' matched inside 'OFFSET'). No DB.

Run:  PYTHONPATH=. python3proj tests/test_executor_safety.py
"""
import sys

from qa.agents.sql_executor import _escape_colons, _is_safe_select

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


safe = lambda q: _is_safe_select(q) is None
check("OFFSET allowed (BIRD B138)", safe("SELECT A15 FROM district ORDER BY A15 DESC LIMIT 1 OFFSET 1"), _is_safe_select("SELECT 1 LIMIT 1 OFFSET 1"))
check("REPLACE() function allowed", safe("SELECT REPLACE(name, 'a', 'b') FROM t"))
check("column named offset_days allowed", safe("SELECT offset_days FROM t"))
check("INSERT refused", not safe("INSERT INTO t VALUES (1)"))
check("stacked statement refused", not safe("SELECT 1; DROP TABLE t"))
check("SET inside a SELECT refused (whole word)", not safe("SELECT 1 FROM t WHERE x IN (SET @a = 1)"))
check("UPDATE inside a CTE refused", not safe("WITH a AS (SELECT 1) UPDATE t SET x = 1"))
check("INTO OUTFILE refused", not safe("SELECT * FROM t INTO OUTFILE '/tmp/x'"))
check("plain SELECT allowed", safe("SELECT COUNT(*) FROM fact_transaction"))

check("colon in a LIKE pattern escaped (BIRD B990)", _escape_colons("WHERE t LIKE '_:%:__.___'") == "WHERE t LIKE '_:%\\:__.___'",
      _escape_colons("WHERE t LIKE '_:%:__.___'"))
check("times after a digit untouched", _escape_colons("WHERE t = '1:27' AND d = '2015-01-01 00:00:00'") ==
      "WHERE t = '1:27' AND d = '2015-01-01 00:00:00'")

print(f"\n{ok}/{ok + fail} passed")
sys.exit(1 if fail else 0)
