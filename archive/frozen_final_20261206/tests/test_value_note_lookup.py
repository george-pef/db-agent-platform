"""
Answerability note of the schema linker (qa/agents/schema_linker.question_values_note, 05/12): values of the
question found in small lookup tables (< 50 rows, e.g. the six channels) are left out, values in larger tables stay.
Reproduces the regression of the 29/11 change: 'ATM is a value of the channel code' made 'How many ATMs does each
branch have?' answerable in every run after 29/11 (refused in every run before). Fakes only, no LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_value_note_lookup.py
"""
import sys
from types import SimpleNamespace as NS

from qa.agents.schema_linker import question_values_note

passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


class FakeIndex:
    def __init__(self, matches):
        self.matches = matches

    def link_values(self, question):
        return self.matches


catalog = NS(entries=[])
rows = {"dim_channel": 6, "fact_customer_interaction": 6000, "dim_customer": 10000, "dim_branch": 60}
atm = NS(matched_value="ATM", table_name="dim_channel", column_name="channel_code")
complaint = NS(matched_value="Complaint", table_name="fact_customer_interaction", column_name="interaction_type")
corporate = NS(matched_value="Corporate", table_name="dim_customer", column_name="customer_type")

note = question_values_note("How many ATMs does each branch have?", catalog, FakeIndex([atm]), rows)
check("value of a 6-row lookup table left out", note == "", note)
note = question_values_note("How many complaints per region?", catalog, FakeIndex([complaint]), rows)
check("value of the interactions fact kept (the 29/11 case)", "'Complaint' is a value of fact_customer_interaction" in note, note)
note = question_values_note("How many corporate customers?", catalog, FakeIndex([corporate, atm]), rows)
check("mixed: large table kept, lookup dropped", "Corporate" in note and "ATM" not in note, note)
note = question_values_note("How many ATMs does each branch have?", catalog, FakeIndex([atm]), None)
check("no row counts -> every value shown (other callers unchanged)", "'ATM' is a value of dim_channel" in note, note)
note = question_values_note("x", catalog, FakeIndex([NS(matched_value="Y", table_name="unknown_t", column_name="c")]), rows)
check("table without a count -> kept", "'Y' is a value of unknown_t" in note, note)
check("nothing found -> empty note", question_values_note("x", catalog, FakeIndex([]), rows) == "")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
