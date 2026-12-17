"""
The subject of a dashboard request stays in every item (live 29/11, D1): 'Dashboard of customer complaints by
region and channel' was planned on ALL interactions in one run (6,000 instead of 983). planner.keep_request_values
adds the filter to items that dropped it. No LLM, no DB (cached index bundles).

Run:  PYTHONPATH=. python3proj tests/test_keep_request_values.py
"""
import pickle
import sys

from dashboard.planner import DashboardPlan, PlanItem, keep_request_values
from dashboard.semantic_model import build_semantic_model
from qa.indexing.index_cache import _cache_path

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   ({detail})" if detail and not cond else ""))


def model(doc):
    b = pickle.load(open(_cache_path(doc), "rb"))
    return build_semantic_model(b.doc, b.value_index.values_by_column(), b.table_stats)


crm, social = model("generated_docs/schema_1_updated_documentation.json"), model("generated_docs/social_db_documentation.json")
item = lambda q, d=(), p="comparison": PlanItem(question=q, purpose=p, measure="m", dimensions=list(d), rationale="r")


def d1():
    return DashboardPlan(title="t", kpis=[item("What is the total number of customer interactions?", p="kpi")],
                         charts=[item("What is the number of customer interactions per Region and Channel Name?", ["Region", "Channel Name"]),
                                 item("What is the number of complaints per month?", p="trend"),
                                 item("What is the share of interactions per Interaction Type?", ["Interaction Type"], "composition")])


p = d1()
applied = keep_request_values(p, "Give me a dashboard of customer complaints by region and channel", crm)
check("'complaints' -> Interaction Type = 'Complaint'", applied == ["Interaction Type = 'Complaint'"], applied)
check("KPI that dropped the subject gets the filter", "Interaction Type is 'Complaint'" in p.kpis[0].question, p.kpis[0].question)
check("chart that dropped the subject gets the filter", "'Complaint'" in p.charts[0].question, p.charts[0].question)
check("item that already says 'complaints' is untouched", p.charts[1].question == "What is the number of complaints per month?")
check("breakdown BY that field is untouched", "Only rows" not in p.charts[2].question)
p = d1()
check("two values of the same field (complaints vs inquiries) = breakdown, no filter",
      keep_request_values(p, "Dashboard of complaints versus inquiries by region", crm) == [])
p = DashboardPlan(title="t", kpis=[], charts=[item("Share of negative posts per Brand Name", ["Brand Name"])])
check("entity names (Company 2 versus the other brands) are not filters",
      keep_request_values(p, "Dashboard of Company 2 versus the other brands: share of negative posts", social) == [])
p = DashboardPlan(title="t", kpis=[], charts=[item("Number of processes per Action Category", ["Action Category"])])
check("no plural value in the request -> nothing",
      keep_request_values(p, "Give me a dashboard of legal processes by action category: number of processes, cost", crm) == [])
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
