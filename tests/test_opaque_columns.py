"""
Opaque columns always go to the data steward (agents/doc_merger._flag_opaque_columns, 06/12). Reproduces the BIRD
financial run (A4..A16 numeric, named confidently and wrongly, none sent to the steward): opaque name + numeric or
date values + not a key -> flagged and marked unconfirmed; A2 with district names, abbreviations such as DY_WK and
keys are left alone; a steward answer clears flag and mark. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_opaque_columns.py
"""
import sys

from agents.doc_merger import UNCONFIRMED, _flag_opaque_columns, _is_opaque_name
from core import overrides
from models.schemas import ColumnAnalysis, DocumentationOutput, ForeignKeyRelationship, TableDocumentation

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


for n in ("A15", "column_7", "ATTR3", "UDF_01", "x1"):
    check(f"'{n}' is opaque", _is_opaque_name(n))
for n in ("DY_WK", "CUST_NO", "amount", "k_symbol", "TRX_AMT", "district_id"):
    check(f"'{n}' is not opaque", not _is_opaque_name(n))


def col(name, samples, bn="Guess"):
    return ColumnAnalysis(column_name=name, inferred_business_name=bn, data_type="INT", sample_values=samples,
                          business_description="A guess.", needs_human_feedback=False)


doc = DocumentationOutput(tables=[TableDocumentation(table_name="district", inferred_business_entity="District",
                                                     table_description="", columns=[
    col("district_id", ["[System/Surrogate Key - Samples Omitted]"]),
    col("A2", ["Hl.m. Praha", "Benesov", "Beroun"], "District Name"),
    col("A4", ["1204953", "88884", "75232"], "Postal Code"),
    col("A10", ["[Numeric Range: Min=33.9, Max=100.0]"], "Average Income"),
    col("A12", [], "Median House Price"),
    col("ref_7", ["12", "13"]),
    col("DY_WK", ["1", "2", "[Integer Stats: Min=1, Max=7, Distinct=7]"], "Day of Week")]),
    TableDocumentation(table_name="client", inferred_business_entity="Client", table_description="", columns=[
        col("column_3", ["[FK → district.district_id]"])])],
    overall_summary="", requires_human_feedback=False,
    relationships=[ForeignKeyRelationship(source_table="client", source_column="column_3", target_table="district",
                                          target_column="district_id", relationship_label="Client references District")])
res, flagged = _flag_opaque_columns(doc)
check("numeric opaque columns flagged (A4, A10, A12)", flagged == ["district.A4", "district.A10", "district.A12"], flagged)
c = {x.column_name: x for x in res.tables[0].columns}
check("flagged column asks the steward and keeps the guess",
      c["A4"].needs_human_feedback and "Postal Code" in c["A4"].feedback_question and c["A4"].inferred_business_name == "Postal Code")
check("flagged column marked unconfirmed", c["A4"].business_description.endswith(UNCONFIRMED))
check("A2 with district names left alone", not c["A2"].needs_human_feedback)
check("abbreviation DY_WK left alone", not c["DY_WK"].needs_human_feedback)
check("ref_7 has a word: left alone", not c["ref_7"].needs_human_feedback)
check("key / FK column left alone", not res.tables[1].columns[0].needs_human_feedback and not c["district_id"].needs_human_feedback)
check("document requires feedback", res.requires_human_feedback)
_, again = _flag_opaque_columns(res)
check("idempotent: mark not repeated", c["A4"].business_description.count("Unconfirmed") == 1)

d = res.model_dump()
applied = overrides.apply(d, [{"table": "district", "column": "A4", "business_name": "Number of inhabitants", "description": ""}])
a4 = next(x for x in d["tables"][0]["columns"] if x["column_name"] == "A4")
check("steward answer clears flag and mark", applied == ["district.A4"] and not a4["needs_human_feedback"]
      and "Unconfirmed" not in a4["business_description"] and a4["inferred_business_name"] == "Number of inhabitants", a4)

print(f"\n{ok}/{ok + fail} passed")
sys.exit(1 if fail else 0)
