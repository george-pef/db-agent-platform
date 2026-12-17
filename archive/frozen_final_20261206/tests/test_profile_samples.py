"""
Profiler samples/statistics are carried into the documentation deterministically (agents/doc_merger.
_ensure_profile_samples, 05/12). Reproduces the Condition C run of 05/12, where the LLM left 73 of 244 columns
without samples (e.g. the 0/1 response flag lost '[Integer Stats: Min=0, Max=1]'). Empty columns are filled from
the profile, samples the LLM wrote are kept, columns without a profile stay empty.

Run:  PYTHONPATH=. python3proj tests/test_profile_samples.py
"""
import sys

from agents.doc_merger import _ensure_profile_samples
from models.schemas import ColumnAnalysis, DocumentationOutput, TableDocumentation

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + cond, fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def col(name, samples):
    return ColumnAnalysis(column_name=name, inferred_business_name=name, data_type="SMALLINT",
                          sample_values=samples, business_description="", needs_human_feedback=False)


doc = DocumentationOutput(
    tables=[TableDocumentation(table_name="T_CMRSP", inferred_business_entity="Campaign Response", table_description="",
                               columns=[col("RESP", []), col("RESP_TP", ["Clicked"]), col("CMPGN_NO", []), col("NEW", [])])],
    overall_summary="", requires_human_feedback=False, relationships=[])
profile = {"T_CMRSP": {"RESP": [1, 0, "[Integer Stats: Min=0, Max=1, Distinct=2]"],
                       "RESP_TP": ["Clicked", "Sent", "Opened"],
                       "CMPGN_NO": ["[FK → M_CMPGN.CMPGN_NO]"]},
           "error_table": "not a dict"}

res, filled = _ensure_profile_samples(doc, profile)
c = {x.column_name: x for x in res.tables[0].columns}
check("empty flag column filled with profile values as text",
      c["RESP"].sample_values == ["1", "0", "[Integer Stats: Min=0, Max=1, Distinct=2]"])
check("FK hint copied", c["CMPGN_NO"].sample_values == ["[FK → M_CMPGN.CMPGN_NO]"])
check("samples written by the LLM kept", c["RESP_TP"].sample_values == ["Clicked"])
check("column without a profile stays empty", c["NEW"].sample_values == [])
check("report lists the filled columns", sorted(filled) == ["T_CMRSP.CMPGN_NO", "T_CMRSP.RESP"])
_, again = _ensure_profile_samples(res, profile)
check("idempotent", again == [])

print(f"\n{ok}/{ok + fail} passed")
sys.exit(1 if fail else 0)
