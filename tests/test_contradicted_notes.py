"""
'Not available' notes contradicted by the data (dashboard/pipeline.drop_contradicted_notes, 07/12): a note claiming
that the data do not cover a year the facts cover is dropped (held-out 2 G-C2: 'Transactions specifically in 2025
cannot be filtered if the data does not extend to 2025', transactions 2024-07..2026-06). Notes about missing
measures stay, also when they name a year. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_contradicted_notes.py
"""
import sys
from datetime import date

from dashboard.pipeline import drop_contradicted_notes

passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


R = [(date(2024, 7, 1), date(2026, 6, 21)), (date(2018, 1, 1), date(2022, 3, 27))]
g_c2 = "Transactions specifically in 2025 cannot be filtered if the data does not extend to 2025."
check("G-C2 note (2025 is covered) dropped", drop_contradicted_notes([g_c2], R) == [])
check("year outside the data kept", drop_contradicted_notes(["The data does not cover 2027."], R) == ["The data does not cover 2027."])
churn = "Customer churn in 2025 is not available as there is no measure for churn."
check("missing measure naming a year kept", drop_contradicted_notes([churn], R) == [churn])
check("no year kept", drop_contradicted_notes(["Replies are not collected (no data)."], R) == ["Replies are not collected (no data)."])
check("'no data for 2019' (covered by another fact) dropped", drop_contradicted_notes(["There is no data for 2019."], R) == [])
check("no ranges known -> nothing dropped", drop_contradicted_notes([g_c2], []) == [g_c2])
check("order and other notes kept", drop_contradicted_notes([churn, g_c2, "Lifetime value is not available."], R)
      == [churn, "Lifetime value is not available."])

rerun = "Data for 2025 may not be available as the training data is up to October 2023."
check("held-out 2 rerun: note about the model's training data dropped", drop_contradicted_notes([rerun], R) == [])
check("...also when no date ranges are known", drop_contradicted_notes([rerun], []) == [])
check("'may not be available' for a covered year dropped", drop_contradicted_notes(["Data for 2025 may not be available."], R) == [])
check("'is not available' for a missing measure in 2025 kept", drop_contradicted_notes([churn], R) == [churn])

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
