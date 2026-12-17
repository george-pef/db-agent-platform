"""
Isolated test for dashboard/planner.validate_plan (no LLM, no DB).
The LLM part of the planner is exercised by the live runs (evaluation/p4_baseline.py).

Run:  PYTHONPATH=. python3proj tests/test_planner_validation.py
"""
from dashboard.planner import DashboardPlan, PlanItem, validate_plan, MAX_CHARTS

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   ({detail})" if not cond and detail else ""))
    passed += bool(cond)
    failed += not cond


def item(q, purpose="comparison", measure="Likes (total)", dims=("Brand Name",), grain=None):
    return PlanItem(question=q, purpose=purpose, measure=measure, dimensions=list(dims),
                    time_grain=grain, rationale="r")


UNUSABLE = ["Replies (not collected)", "Impressions (not collected)", "Reach Score (not computed)"]

plan = DashboardPlan(
    title="Engagement",
    kpis=[item("What is the total number of likes?", "kpi", "Likes (total)", ()),
          item("What is the total number of replies?", "kpi", "Replies", ())],
    charts=[
        item("What are the total likes per brand name?"),
        item("What are total likes per Brand Name?", "ranking"),           # duplicate signature
        item("What is the average number of replies per brand name?", measure="Replies (average)"),
        item("How have total likes changed per month?", "trend", dims=(), grain=None),
        item("Likes per brand per month", "weird", dims=("Brand Name",), grain="fortnight"),
    ] + [item(f"Q{i}", measure=f"M{i}") for i in range(10)],
    not_available=[],
)
v = validate_plan(plan, UNUSABLE)

check("KPI about replies removed", all("replies" not in k.question.lower() for k in v.kpis))
check("chart about replies removed", all("replies" not in c.question.lower() for c in v.charts))
check("not_available explains Replies", any("Replies" in n for n in v.not_available), v.not_available)
check("not_available deduplicated", len(v.not_available) == len(set(v.not_available)))
check("duplicate (same measure+dims+grain) removed",
      sum(1 for c in v.charts if c.measure == "Likes (total)" and c.dimensions == ["Brand Name"] and not c.time_grain) == 1)
trend = next(c for c in v.charts if c.question.startswith("How have"))
check("trend without grain gets 'month'", trend.time_grain == "month")
weird = next(c for c in v.charts if c.question.startswith("Likes per brand"))
check("unknown purpose fixed", weird.purpose in ("trend", "comparison"), weird.purpose)
check("unknown grain fixed to month", weird.time_grain == "month", weird.time_grain)
check(f"charts capped at {MAX_CHARTS}", len(v.charts) == MAX_CHARTS, len(v.charts))
check("KPIs forced to purpose kpi without dimensions", all(k.purpose == "kpi" and not k.dimensions for k in v.kpis))
check("word-boundary: 'Reach' does not remove 'reached'",
      len(validate_plan(DashboardPlan(title="t", kpis=[], charts=[item("How many customers reached the goal?")]),
                        UNUSABLE).charts) == 1)

# entity -> main attribute
ea = {"Brand": "Brand Name", "Geography": "City", "Customer Segment": "Segment Name"}
v = validate_plan(DashboardPlan(title="t", kpis=[], charts=[
    item("What is the average Likes per Brand?", dims=("Brand",)),
    item("What is the total amount per Customer Segment per month?", "trend", dims=("Customer Segment",), grain="month"),
    item("What is the average likes per Brand Name?", measure="x", dims=("Brand Name",))]), [], ea)
check("'per Brand' -> 'per Brand Name' in question", v.charts[0].question.endswith("per Brand Name?"), v.charts[0].question)
check("dimension 'Brand' -> 'Brand Name'", v.charts[0].dimensions == ["Brand Name"])
check("longest entity first ('Customer Segment')", "per Segment Name per month" in v.charts[1].question, v.charts[1].question)
check("already explicit 'per Brand Name' unchanged", v.charts[2].question.endswith("per Brand Name?"), v.charts[2].question)

# 25/11: coverage of the request and trend split by the requested attribute
from dashboard.planner import uncovered_parts, split_trends_by_attribute, request_parts
req = "Give me a dashboard of legal processes by action category: number of processes, cost, outcomes and how long they take to complete"
plan = DashboardPlan(title="t", kpis=[item("How many legal processes are there?", "kpi", "number of processes", ())], charts=[
    item("What is the total Legal Cost per Action Category?", measure="Legal Cost (EUR)", dims=("Action Category",)),
    item("How many processes per Process Outcome and Action Category?", measure="number of processes", dims=("Process Outcome", "Action Category"))])
check("request parts parsed", len(request_parts(req)) == 4, request_parts(req))
check("duration ('how long they take') detected as uncovered", uncovered_parts(req, plan) == ["how long they take to complete"], uncovered_parts(req, plan))
plan.charts.append(item("What is the average number of days from Initiated Date to Completed Date per Action Category?", measure="days", dims=("Action Category",)))
check("covered once a days-between-dates item exists", not uncovered_parts(req, plan), uncovered_parts(req, plan))
check("a part listed in not_available counts as covered", not uncovered_parts(
    "Dashboard of customers: churn and lifetime value", DashboardPlan(title="t", kpis=[], charts=[], not_available=["Churn: not recorded", "Lifetime value: not recorded"])))
check("no colon list -> nothing to check", uncovered_parts("Give me a dashboard of complaints by region", plan) == [])
req2 = "Build a dashboard about customer complaints: how many we get, by region and channel, and how they evolve over time"
p2 = DashboardPlan(title="t", kpis=[item("How many complaints?", "kpi", "number of complaints", ())], charts=[
    item("What is the number of complaints per Region?", measure="number of complaints", dims=("Region",)),
    item("What is the number of complaints per Channel Name?", measure="number of complaints", dims=("Channel Name",))])
check("'how they evolve over time' uncovered without a trend chart", any("evolve" in x for x in uncovered_parts(req2, p2)), uncovered_parts(req2, p2))
p2.charts.append(item("What is the number of complaints per month per Region?", "trend", "number of complaints", ("Region",)))
check("…covered by a trend chart (06/12: the Notes said 'not covered')", not uncovered_parts(req2, p2), uncovered_parts(req2, p2))


class _T:                                           # minimal semantic model stand-in
    def __init__(self, labels): self._l = labels
    def by_role(self, role): return [type("C", (), {"label": l})() for l in self._l] if role == "category" else []


class _SM:
    tables = {"dim_topic": _T(["Topic Name"]), "dim_brand": _T(["Brand Name"])}
    def entity_attributes(self): return {"Topic": "Topic Name", "Brand": "Brand Name"}


p2 = DashboardPlan(title="t", kpis=[], charts=[item("What is the average sentiment score per month?", "trend", "Sentiment Score", (), "month"),
                                               item("What is the average sentiment per Brand Name?", dims=("Brand Name",))])
split_trends_by_attribute(p2, "How did topic sentiment evolve month by month?", _SM())
check("'topic sentiment month by month' -> trend split by Topic Name", p2.charts[0].dimensions == ["Topic Name"]
      and "per Topic Name" in p2.charts[0].question, (p2.charts[0].dimensions, p2.charts[0].question))
check("non-trend chart untouched", p2.charts[1].dimensions == ["Brand Name"])
p3 = DashboardPlan(title="t", kpis=[], charts=[item("What is the number of posts per month?", "trend", "number of posts", (), "month")])
split_trends_by_attribute(p3, "Monthly number of posts for each brand", _SM())
check("'for each brand' -> Brand Name", p3.charts[0].dimensions == ["Brand Name"], p3.charts[0].dimensions)
p4 = DashboardPlan(title="t", kpis=[], charts=[item("What is the number of posts per month?", "trend", "number of posts", (), "month")])
split_trends_by_attribute(p4, "Show the number of posts per month", _SM())
check("no attribute requested -> trend unchanged", p4.charts[0].dimensions == [], p4.charts[0].dimensions)

# live 30/11: question "per Region", dimension "Geography" -> resolved to City (first attribute), then the critic
# forced the chart to cities ("Average satisfaction by City")
_ea, _el = {"Geography": "City"}, {"Geography": ["City", "Region"]}
_v = validate_plan(DashboardPlan(title="t", kpis=[], charts=[
    item("What is the average satisfaction score per Region?", dims=("Geography",)),
    item("What is the number of customers per Geography?", measure="number of customer", dims=("Geography",))]),
    [], _ea, _el)
check("question names Region -> dimension Region, not the default City", _v.charts[0].dimensions == ["Region"],
      _v.charts[0].dimensions)
check("question names only the entity -> its main attribute (City)", _v.charts[1].dimensions == ["City"]
      and "per City" in _v.charts[1].question, (_v.charts[1].dimensions, _v.charts[1].question))

# live 30/11: KPI "Average Income Bracket for Affluent Segment" = 3.51 (brackets such as '100K-250K')
_v = validate_plan(DashboardPlan(title="t", kpis=[
    item("What is the average Income Bracket of customers in the 'Affluent' segment?", "kpi", "average Income Bracket", ()),
    item("What is the average Satisfaction Score?", "kpi", "Satisfaction Score (average)", ())], charts=[]),
    [], {"Customer": "Customer Type"}, {"Customer": ["Customer Type", "Income Bracket", "Risk Profile"]})
check("average of a category dropped with a reason; average of a measure kept",
      len(_v.kpis) == 1 and "Satisfaction" in _v.kpis[0].question and any("Income Bracket" in n for n in _v.not_available),
      ([k.question for k in _v.kpis], _v.not_available))

# 30/11: "per Campaign Type" was rewritten to "per Campaign Name Type" (entity Campaign -> Campaign Name)
_v = validate_plan(DashboardPlan(title="t", kpis=[], charts=[
    item("What is the revenue per Campaign Type?", dims=("Campaign Type",)),
    item("What is the revenue per Campaign?", dims=("Campaign",))]),
    [], {"Campaign": "Campaign Name"}, {"Campaign": ["Campaign Name", "Campaign Type", "Objective"]})
check("'per Campaign Type' untouched; 'per Campaign' -> 'per Campaign Name'",
      _v.charts[0].question == "What is the revenue per Campaign Type?" and "per Campaign Name?" in _v.charts[1].question,
      [c.question for c in _v.charts])

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
