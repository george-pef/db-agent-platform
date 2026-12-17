"""
Persistent steward overrides (core/overrides.py): applied to a regenerated documentation, captured automatically
from human-feedback answers, table-level overrides. Uses a temporary overrides folder. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_overrides.py
"""
import sys
import tempfile

import core.overrides as ov

ov.DIR = tempfile.mkdtemp()
passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


def fresh_doc():                     # what a regeneration produces (the LLM got ATTR2 wrong again)
    return {"tables": [{"table_name": "M_CUST", "inferred_business_entity": "Customer", "table_description": "d",
                        "columns": [{"column_name": "ATTR2", "inferred_business_name": "Attribute 2", "business_description": "?",
                                     "needs_human_feedback": True, "feedback_question": "What is ATTR2?"},
                                    {"column_name": "GNDR", "inferred_business_name": "Gender", "business_description": "g",
                                     "needs_human_feedback": False, "feedback_question": None}]}],
            "requires_human_feedback": True, "relationships": []}


ov.upsert("x", "M_CUST", "ATTR2", "Customer Type", "Individual or Corporate.", reason="steward")
d = fresh_doc()
applied = ov.apply(d, ov.load("x"))
c = d["tables"][0]["columns"][0]
check("override survives a regeneration", applied == ["M_CUST.ATTR2"] and c["inferred_business_name"] == "Customer Type")
check("overridden column is no longer a question", c["needs_human_feedback"] is False and d["requires_human_feedback"] is False)
check("other columns untouched", d["tables"][0]["columns"][1]["inferred_business_name"] == "Gender")
ov.upsert("x", "M_CUST", "ATTR2", "Customer Kind", "")
check("upsert replaces, keeps one entry per column", len(ov.load("x")) == 1 and ov.load("x")[0]["business_name"] == "Customer Kind")
d = fresh_doc()
ov.apply(d, ov.load("x"))
check("empty description in an override keeps the generated one", d["tables"][0]["columns"][0]["business_description"] == "?")

# answers given in the human-feedback gate are captured as overrides
d = fresh_doc()
d["tables"][0]["columns"][1].update({"inferred_business_name": "Gender of the customer"})
d["tables"][0]["columns"][0].update({"needs_human_feedback": True})
qs = ["Table 'M_CUST', Column 'GNDR': What does GNDR represent?"]
saved = ov.capture_feedback("y", d, qs, "GNDR is the gender of the customer (M/F)")
check("feedback answer captured as override", saved == ["M_CUST.GNDR"] and ov.load("y")[0]["source"] == "human feedback")
check("nothing captured without an answer", ov.capture_feedback("z", d, qs, "") == [])

# table-level override
ov.upsert("t", "M_CUST", None, entity="Client Master", table_description="One row per client.")
d = fresh_doc()
ov.apply(d, ov.load("t"))
check("table override sets entity and description", d["tables"][0]["inferred_business_entity"] == "Client Master"
      and d["tables"][0]["table_description"] == "One row per client.")
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
