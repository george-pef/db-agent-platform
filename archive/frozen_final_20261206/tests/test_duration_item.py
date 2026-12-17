"""
Deterministic duration item (UI test T2, 29/11): "... and how long they take to complete" was dropped by the LLM
planner (only a line in Notes). planner.add_duration_items adds 'average number of days from <start> to <end>
per <dimension>' when a fact has a start and an end date. No LLM, no DB (cached index bundles of qa_cache/).

Run:  PYTHONPATH=. python3proj tests/test_duration_item.py
"""
import pickle
import sys

from dashboard.planner import DashboardPlan, PlanItem, add_duration_items
from dashboard.semantic_model import build_semantic_model
from qa.indexing.index_cache import _cache_path

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   ({detail})" if detail and not cond else ""))


def model(doc_path):
    b = pickle.load(open(_cache_path(doc_path), "rb"))
    return build_semantic_model(b.doc, b.value_index.values_by_column(), b.table_stats)


crm, social = model("generated_docs/schema_1_updated_documentation.json"), model("generated_docs/social_db_documentation.json")
item = lambda q, d=(), p="comparison": PlanItem(question=q, purpose=p, measure="m", dimensions=list(d), rationale="r")
T2 = ("Give me a dashboard of legal processes by action category: number of processes, cost, outcomes and how long "
      "they take to complete")


def t2_plan():
    return DashboardPlan(title="Legal", kpis=[item("How many legal processes?", p="kpi")],
                         charts=[item("Number of processes per Action Category?", ["Action Category"]),
                                 item("Legal cost per Action Category?", ["Action Category"]),
                                 item("Outcomes per Action Category?", ["Action Category"], "composition")],
                         not_available=["how long they take to complete: not covered by this dashboard."])


p = t2_plan()
added = add_duration_items(p, T2, crm)
check("T2: a duration chart is added", added is not None and added in p.charts, p.charts[-1].question)
q = added.question if added else ""
check("T2: from the initiation date to the completion date", "Initiat" in q and "Complet" in q, q)
check("T2: per Action Category (the request's grouping)", added is not None and added.dimensions == ["Action Category"],
      added.dimensions if added else "")
check("T2: the 'not covered' note is removed", not p.not_available, p.not_available)

p = t2_plan()
p.charts.append(item("What is the average number of days from initiation to completion per Action Category?",
                     ["Action Category"]))
check("already covered -> nothing added", add_duration_items(p, T2, crm) is None)
p = t2_plan()
check("no duration in the request -> nothing added",
      add_duration_items(p, "Dashboard of legal processes by action category: number of processes and cost", crm) is None)
p = DashboardPlan(title="x", kpis=[], charts=[item(f"c{i}", ["Action Category"]) for i in range(6)])
add_duration_items(p, "Legal processes per law firm: how long do they take to complete?", crm)
check("full plan -> last chart replaced, still 6 charts", len(p.charts) == 6 and "days" in p.charts[-1].question,
      p.charts[-1].question)
check("dimension from 'per law firm'", p.charts[-1].dimensions and "Firm" in p.charts[-1].dimensions[0], p.charts[-1].dimensions)
p = DashboardPlan(title="x", kpis=[], charts=[item("Posts per brand", ["Brand Name"])])
check("social_db (no start/end dates) -> nothing added",
      add_duration_items(p, "How long does it take for posts to get replies per brand?", social) is None)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
