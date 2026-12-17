"""
Check across items (dashboard/pipeline.breakdown_mismatches, 07/12): an overall average or share lies between its
group values. Held-out 2 dashboard 'legal processes by law firm': KPI 'share of overdue closed processes' = 0.2177,
the chart of the same question 'per Law Firm Name' = 3.8..5.4 (inverted ratio) -> one retry with feedback, a chart
still inconsistent gets the ⚠. The 8 logged held-out 2 dashboards: only that chart may fire. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_breakdown_check.py
"""
import glob
import json
import sys

from dashboard.chart_spec import build_chart_spec
from dashboard.pipeline import DashboardItem, breakdown_mismatches, recheck_breakdowns
from dashboard.planner import PlanItem

passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


def kpi(q, value, col="share"):
    return DashboardItem(q, "kpi", True, "answered", "SELECT 1", spec=build_chart_spec([col], [[value]], "kpi"))


def chart(q, rows, col="share"):
    return DashboardItem(q, "comparison", False, "answered", "SELECT 1",
                         spec=build_chart_spec(["law_firm_name", col], rows, "comparison"), title=q)


KQ = "What is the share of closed legal processes whose Completed Date is after their Deadline Date?"
CQ = "What is the share of closed legal processes whose Completed Date is after their Deadline Date per Law Firm Name?"
inverted = [["Κωνσταντίνου Legal", 5.01818], ["Μακρή", 3.80357], ["Βασιλείου", 4.67568], ["Δημητρίου", 5.41176]]
right = [["Κωνσταντίνου Legal", 0.1993], ["Μακρή", 0.2629], ["Βασιλείου", 0.2139], ["Δημητρίου", 0.1848]]
right_pct = [[n, v * 100] for n, v in right]

k = kpi(KQ, 0.2177)
check("inverted ratio per firm (3.8..5.4) vs overall 0.2177 -> mismatch", [i for i, _ in breakdown_mismatches([k], [chart(CQ, inverted)])] == [0])
check("correct ratios per firm -> no mismatch", not breakdown_mismatches([k], [chart(CQ, right)]))
check("correct, as percentages (x100) -> no mismatch", not breakdown_mismatches([k], [chart(CQ, right_pct)]))
check("chart of another question -> not compared", not breakdown_mismatches(
    [k], [chart("What is the average Legal Cost per Law Firm Name?", inverted)]))
check("counts (no average / share) -> not compared", not breakdown_mismatches(
    [kpi("How many legal processes are there?", 2221, "n")],
    [chart("How many legal processes are there per Law Firm Name?", [["A", 419], ["B", 171]], "n")]))
check("average within the group range -> no mismatch", not breakdown_mismatches(
    [kpi("What is the average satisfaction score?", 5.486, "avg")],
    [chart("What is the average satisfaction score per Channel Name?", [["ATM", 5.46], ["Κατάστημα", 5.41], ["RM", 5.55]], "avg")]))
msg = breakdown_mismatches([k], [chart(CQ, inverted)])[0][1]
check("feedback names the overall value and the group range", "0.2177" in msg and "3.8036" in msg and "5.4118" in msg, msg)

# retry
item = PlanItem(question=CQ, purpose="comparison", measure="share", dimensions=["Law Firm Name"], rationale="r")
seen = {}


def fixed_runner(it, request, doc_path, sm=None, note=""):
    seen["note"] = note
    return chart(CQ, right)


out = recheck_breakdowns([k], [chart(CQ, inverted)], [item], "legal", "doc", runner=fixed_runner)
check("retry receives the feedback", "0.2177" in seen.get("note", ""))
check("retry that fixes it replaces the chart", max(out[0].spec["series"][0]["values"]) == 0.2629 and out[0].grounding_passed)
out = recheck_breakdowns([k], [chart(CQ, inverted)], [item], "legal", "doc",
                         runner=lambda *a, **kw: chart(CQ, inverted))
check("retry still wrong -> chart kept with ⚠ (grounding_passed False)",
      not out[0].grounding_passed and any(i.startswith("consistency:") for i in out[0].grounding_issues))

# the 8 logged held-out 2 dashboards (07/12): only the law-firm overdue chart fires
fired = []
for f in sorted(glob.glob("evaluation/p4_runs/heldout2_ui/ui_*.json")):
    d = json.load(open(f, encoding="utf-8"))
    items = [DashboardItem(x["question"], x.get("purpose", ""), x in d["kpis"], x.get("status", "answered"), x.get("sql", ""),
                           spec=x.get("spec"), title=x.get("title", "")) for x in d["kpis"] + d["charts"]]
    ks = [i for i in items if i.is_kpi]
    cs = [i for i in items if not i.is_kpi]
    fired += [cs[i].title for i, _ in breakdown_mismatches(ks, cs)]
check("logged dashboards: only 'Overdue Legal Processes by Law Firm' fires",
      fired == ["Overdue Legal Processes by Law Firm"], fired)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
