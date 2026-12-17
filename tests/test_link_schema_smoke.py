"""
End-to-end smoke test of qa.agents.schema_linker.link_schema (06/12): the 05/12 change to the answerability note
removed a variable that later stages still used, and no test called link_schema as a whole. Here the two LLM /
embedding steps are replaced by fakes (answerable, fixed retrieval) and everything else runs on the cached index of
the cryptic documentation: value linking, join paths, categorical values, the lookup filter and the aliased context.

Run:  PYTHONPATH=. python3proj tests/test_link_schema_smoke.py
"""
import sys

import qa.agents.schema_linker as L
from qa.agents.aliasing import AliasMap
from qa.indexing.index_cache import build_or_load_index

DOC = "generated_docs/eval_v2/crm_dw_cryptic_documentation.json"
passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"\n     {info}" if info and not cond else ""))


bundle = build_or_load_index(DOC)
seen_summary = {}


def fake_assess(question, tables, summary=""):
    seen_summary["text"] = summary
    return L.QuestionUnderstanding(is_answerable=True, complexity="multi_hop", is_ambiguous=False)


L._assess_question = fake_assess
wanted = {("T_TRX", "AMT"), ("M_CHNL", "CHNL_NM"), ("M_CHNL", "CHNL_CD"), ("T_TRX", "CHNL_NO")}
bundle.catalog.search = lambda q, top_k=15: [e.column for e in bundle.catalog.entries
                                             if (e.column.table_name, e.column.column_name) in wanted]

q = "How many ATM withdrawals per channel?"
try:
    linked = L.link_schema(q, bundle.catalog, bundle.value_index, bundle.join_graph,
                           relationships=bundle.doc.relationships, row_counts=bundle.table_stats,
                           alias_doc=DOC)
    ok = True
except Exception as e:                                     # the 05/12 regression raised NameError here
    ok, linked = False, None
    print("   ", type(e).__name__, e)
check("link_schema runs end to end", ok)
if linked:
    check("value 'ATM' linked for the query", any(m.matched_value == "ATM" for m in linked.value_matches),
          [m.matched_value for m in linked.value_matches])
    check("…but not shown to the answerability judgement (6-row lookup table)", "'ATM'" not in seen_summary["text"],
          seen_summary["text"][-300:])
    check("join path found between the two tables", bool(linked.join_steps))
    ctx = linked.to_prompt_context()
    check("aliased context", "Table: transaction" in ctx and "channel_name" in ctx and "T_TRX" not in ctx, ctx[:300])

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
