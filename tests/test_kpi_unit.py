"""
Unit of a duration KPI (dashboard/chart_spec.time_unit, 07/12): held-out 2 showed 'Average Duration of Legal
Processes 34.09' and 'Average Duration of Customer Interactions 23.27' with no unit. The unit comes from the column
name ('average_duration_days') or from 'in <unit>' in the question; 'per day' is a rate, not a unit. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_kpi_unit.py
"""
import sys

from dashboard.chart_spec import time_unit

passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


check("legal: column 'average_duration_days' -> days",
      time_unit("What is the average duration from Initiated Date to Completed Date?", "average_duration_days") == "days")
check("interactions: 'in minutes' in the question -> minutes",
      time_unit("What is the average duration in minutes of customer interactions?", "average_duration") == "minutes")
check("'transactions_per_day' is a rate -> no unit", time_unit("How many transactions per day?", "transactions_per_day") is None)
check("singular column token 'avg_hour' -> hours", time_unit("q", "avg_hour") == "hours")
check("count KPI -> no unit", time_unit("How many legal processes are there?", "total_processes") is None)
check("'month by month' is not a unit", time_unit("How did sentiment evolve month by month?", "avg_sentiment") is None)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
