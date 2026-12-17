"""
Richer dashboards (07/12, held-out 2 screenshots: 1-2 visible charts per dashboard): the planner asks for at least
MIN_CHARTS charts and retries a frugal plan; a reflection round tops a dashboard up when fewer than MIN_VISIBLE
charts are ready; derived KPIs read 'Highest <measure>'; 'volume' counts as covered by a number of rows.
Fake LLM / fake question pipeline, no API, no DB.

Run:  PYTHONPATH=. python3proj tests/test_dashboard_richness.py
"""
import sys
from types import SimpleNamespace as NS

from langchain_core.runnables import RunnableLambda

from dashboard import planner as P
from dashboard.chart_spec import build_chart_spec
from dashboard.pipeline import DashboardItem, derived_kpis, top_up_charts

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   ({detail})" if detail and not cond else ""))


def item(q, purpose="comparison", measure="Number of processes", dims=("Law Firm Name",), grain=None):
    return P.PlanItem(question=q, purpose=purpose, measure=measure, dimensions=list(dims), time_grain=grain, rationale="r")


class FakeLLM:
    """Returns the queued plans one by one and records the prompts."""
    def __init__(self, plans):
        self.plans, self.prompts = list(plans), []

    def with_structured_output(self, schema):
        def run(pv):
            self.prompts.append(pv.to_string())
            return self.plans.pop(0)
        return RunnableLambda(run)


from dashboard.pipeline import semantic_model_for  # noqa: E402
from qa.indexing.index_cache import build_or_load_index  # noqa: E402

SM = semantic_model_for(build_or_load_index("generated_docs/schema_1_updated_documentation.json"))


kpis = [item("How many processes?", "kpi", dims=()), item("Total cost?", "kpi", "Legal Cost (EUR)", ()),
        item("Average cost?", "kpi", "Legal Cost (EUR)", ())]
frugal = P.DashboardPlan(title="Legal", kpis=kpis, charts=[item("Processes per Law Firm Name?"),
                                                          item("Cost per Law Firm Name?", measure="Legal Cost (EUR)")])
rich = P.DashboardPlan(title="Legal", kpis=kpis, charts=[
    item("Processes per Law Firm Name?"), item("Cost per Law Firm Name?", measure="Legal Cost (EUR)"),
    item("Processes per month?", "trend", dims=(), grain="month"), item("Processes per Action Category?", "composition", dims=("Action Category",))])
llm = FakeLLM([frugal, rich])
try:
    plan = P.plan_dashboard("Dashboard of legal processes by law firm", "", SM, llm=llm)
    check("1 frugal plan (2 charts) retried; the richer plan is kept", len(plan.charts) >= P.MIN_CHARTS, len(plan.charts))
    check("2 the retry names the minimum", "at least 4" in llm.prompts[1], llm.prompts[1][-300:])
    check("3 prompt asks for 4..n charts", "Charts (4-" in llm.prompts[0])
except Exception as e:                       # the semantic-model stand-in may miss a helper used by later steps
    check("1-3 planner retry", False, f"{type(e).__name__}: {e}")
check("4 no-proxy rule 12g in the prompt", "12g." in P.SYSTEM and "lifetime value" in P.SYSTEM)

# coverage synonyms
p = P.DashboardPlan(title="t", kpis=[item("What is the total number of transactions in 2025?", "kpi", "number of transactions", ())],
                    charts=[item("What is the Transaction Amount per Channel Category?", measure="Transaction Amount", dims=("Channel Category",))])
miss = P.uncovered_parts("Dashboard of transactions in 2025: volume and amount by channel category", p)
check("5 'volume' covered by the number of transactions", not any("volume" in m for m in miss), miss)
p2 = P.DashboardPlan(title="t", kpis=[], charts=[item("What is the Transaction Amount per Channel Category?", measure="Transaction Amount",
                                                      dims=("Channel Category",))])
check("6 'volume' still missing when nothing counts rows", any("volume" in m for m in P.uncovered_parts(
    "Dashboard of transactions in 2025: volume and amount by channel category", p2)))


# reflection round
def chart(q, cols, rows, purpose="comparison"):
    return DashboardItem(q, purpose, False, "answered", "SELECT 1", spec=build_chart_spec(cols, rows, purpose), title=q)


firms = [["A", 10], ["B", 7], ["C", 5]]
ready = [chart("processes per firm", ["firm_name", "processes"], firms)]
refused = DashboardItem("overdue per firm", "comparison", False, "refused", "", message="not answerable")
calls = {}


def fake_planner(request, focus, sm, existing, k):
    calls["k"], calls["existing"] = k, [x.question for x in existing]
    return [item(f"extra {i}?") for i in range(k)]


def fake_runner(items):
    calls["ran"] = [x.question for x in items]
    return [chart(x.question, ["firm_name", "value"], [["A", 1 + i], ["B", 2 + i], ["C", 4 + i]]) for i, x in enumerate(items)]


plan = P.DashboardPlan(title="Legal", kpis=[], charts=[item("processes per firm?")])
out = top_up_charts(ready + [refused], plan, "legal dashboard", "", None, "doc", planner=fake_planner, runner=fake_runner)
check("7 one chart ready -> 3 complementary charts asked", calls.get("k") == 3, calls.get("k"))
check("8 the planner is told what the dashboard already has", calls.get("existing") == ["processes per firm?"])
check("9 complementary charts appended (4 visible)", sum(c.has_chart for c in out) == 4, sum(c.has_chart for c in out))
check("10 plan records the extra items", len(plan.charts) == 4)
calls.clear()
full = [chart(f"c{i}", ["firm_name", "v"], firms) for i in range(4)]
out = top_up_charts(full, plan, "r", "", None, "doc", planner=fake_planner, runner=fake_runner)
check("11 full dashboard: no reflection round", out == full and not calls)
out = top_up_charts(ready, plan, "r", "", None, "doc", planner=lambda *a: (_ for _ in ()).throw(RuntimeError("x")), runner=fake_runner)
check("12 planner failure leaves the dashboard as it was", out == ready)

# derived KPI titles
share = chart("negative share per brand", ["brand_name", "negative_share_pct"], [["Company 1", 76.1], ["Company 2", 60.5], ["Company 3", 58.0]])
share.title = "Negative Share by Brand"
share2 = chart("negative share per topic", ["topic_name", "negative_share_pct"], [["Quality", 70.0], ["Price", 65.0], ["Scent", 20.0]])
share2.title = "Negative Share by Brand"                     # same title on purpose: titles must stay distinct
ks = derived_kpis([share, share2], 2)
check("13 derived KPI reads 'Top <dimension> by <measure>' with the winner below",
      ks[0].title == "Top Brand by Negative Share" and ks[0].spec["context"] == "Company 1", (ks[0].title, ks[0].spec["context"]))
check("14 two KPIs with the same title get distinct titles", ks[0].title != ks[1].title, [k.title for k in ks])
plain = chart("x", ["brand_name", "likes"], [["A", 3], ["B", 2], ["C", 1]])
plain.title = "Likes"
check("15 no 'by' in the chart title -> 'Highest <measure>'", derived_kpis([plain], 1)[0].title.startswith("Highest "),
      derived_kpis([plain], 1)[0].title)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
