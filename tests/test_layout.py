"""
Dashboard layout (29/11): the layout agent composes the pages; deterministic code only keeps every chart
readable, complete and inside the 12 x 2 grid. No LLM (scripted fake), no DB.

Run:  PYTHONPATH=. python3proj tests/test_layout.py
"""
import sys
from types import SimpleNamespace

from langchain_core.runnables import RunnableLambda

from dashboard.chart_spec import build_chart_spec
from dashboard.layout import (LayoutItem, LayoutPage, LayoutPlan, fallback_layout, min_size, plan_layout,
                              validate_layout)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   ({detail})" if detail and not cond else ""))


class FakeLLM:
    def __init__(self, answer):
        self.answer, self.prompts = answer, []

    def with_structured_output(self, schema):
        def run(pv):
            self.prompts.append(pv.to_string())
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer
        return RunnableLambda(run)


REG = ["Αττική", "Κρήτη", "Θεσσαλία", "Ήπειρος", "Μακεδονία", "Θράκη", "Πελοπόννησος", "Νησιά Αιγαίου", "Στερεά"]
CH = ["Branch", "Web", "Call", "Mobile"]
specs = [
    build_chart_spec(["region", "channel", "n"], [[r, c, 3] for r in REG for c in CH], "comparison"),        # 0 heatmap
    build_chart_spec(["region", "complaints"], [[r, 10 + i] for i, r in enumerate(REG)], "ranking"),       # 1 bar, 9 rows
    build_chart_spec(["channel", "share"], [[c, 25] for c in CH], "composition"),                         # 2 doughnut
    build_chart_spec(["year", "month", "complaints"], [[2025, m, m] for m in range(1, 13)], "trend"),     # 3 line
    build_chart_spec(["region", "average_satisfaction_score"], [[r, 5 + i / 10] for i, r in enumerate(REG[:4])], "comparison"),
]
charts = [SimpleNamespace(spec=s, title=f"Chart {i}", purpose=p, question=f"q{i}")
          for i, (s, p) in enumerate(zip(specs, ["comparison", "ranking", "composition", "trend", "comparison"]))]
types = [s["type"] for s in specs]
print("chart types:", types, "min sizes:", [min_size(s) for s in specs])


def cells(page):
    occ = set()
    for x in page["items"]:
        for r in range(x["r"], x["r"] + x["h"]):
            for c in range(x["c"], x["c"] + x["w"]):
                if (r, c) in occ:
                    return None                       # overlap
                occ.add((r, c))
    return occ


def placed(layout):
    return sorted(x["chart"] for p in layout["pages"] for x in p["items"] if "chart" in x)


# 1. a good proposal is kept as proposed (names, grouping, sizes)
good = LayoutPlan(pages=[
    LayoutPage(name="Overview", items=[LayoutItem(findings=True, w=4, h=2), LayoutItem(chart=0, w=8, h=2)]),
    LayoutPage(name="Where", items=[LayoutItem(chart=1, w=6, h=2), LayoutItem(chart=2, w=6, h=1), LayoutItem(chart=4, w=6, h=1)]),
    LayoutPage(name="Over time", items=[LayoutItem(chart=3, w=12, h=2)])])
lay = plan_layout("complaints by region and channel", "Complaints", charts, True, llm=FakeLLM(good))
check("AI layout used", lay["source"] == "ai")
check("page names and grouping kept; the single-chart tab 'Over time' joins the first page with room (07/12)",
      [p["name"] for p in lay["pages"]] == ["Overview", "Where"]
      and sorted(x.get("chart", -1) for x in lay["pages"][0]["items"]) == [-1, 0, 3], lay["pages"])
check("several charts on one page", len(lay["pages"][1]["items"]) == 3)
check("only the single-chart page was moved", lay["adjustments"] == ["page 'Over time' joined page 'Overview' (room left)"],
      lay["adjustments"])
check("no overlaps and inside the grid", all(cells(p) is not None and all(r < 2 and c < 12 for r, c in cells(p))
                                              for p in lay["pages"]))

# 2. readability: a chart proposed too small is enlarged, and the page that no longer fits is split
small = LayoutPlan(pages=[LayoutPage(name="All", items=[
    LayoutItem(findings=True, w=3, h=2), LayoutItem(chart=0, w=3, h=1), LayoutItem(chart=1, w=3, h=1),
    LayoutItem(chart=2, w=3, h=1), LayoutItem(chart=3, w=3, h=1), LayoutItem(chart=4, w=3, h=1)])])
lay = plan_layout("x", "x", charts, True, llm=FakeLLM(small))
hm = next(x for p in lay["pages"] for x in p["items"] if x.get("chart") == 0)
check("heatmap 9x4 never smaller than its minimum", hm["w"] >= min_size(specs[0])["w"], hm)
bar = next(x for p in lay["pages"] for x in p["items"] if x.get("chart") == 1)
check("9-row bar gets the full height", bar["h"] == 2, bar)
check("every chart placed exactly once after the split", placed(lay) == [0, 1, 2, 3, 4], placed(lay))
check("corrections are logged", any("readability" in a for a in lay["adjustments"])
      and any("did not fit" in a for a in lay["adjustments"]), lay["adjustments"])
check("every page fits 12 x 2", all(cells(p) is not None for p in lay["pages"]))

# 2b. live 29/11: findings proposed last on an overfull page ended up alone on page 2
over = LayoutPlan(pages=[LayoutPage(name="Overview", items=[
    LayoutItem(chart=0, w=8, h=2), LayoutItem(chart=2, w=4, h=2), LayoutItem(chart=1, w=4, h=1),
    LayoutItem(findings=True, w=4, h=2)]), LayoutPage(name="Trends", items=[LayoutItem(chart=3, w=12, h=1),
                                                                            LayoutItem(chart=4, w=12, h=1)])])
lay = plan_layout("x", "x", charts, True, llm=FakeLLM(over))
check("key findings stay on the first page", any(x.get("findings") for x in lay["pages"][0]["items"]), lay["pages"])
check("overflow page named after its charts, not 'Overview (2)'",
      all("(2)" not in p["name"] for p in lay["pages"]), [p["name"] for p in lay["pages"]])
check("still complete and inside the grid", placed(lay) == [0, 1, 2, 3, 4] and all(cells(p) is not None for p in lay["pages"]))

# 2c. live 29/11 (complaints): an overfull first page left a doughnut alone on a third page, stretched to 12 columns
R11 = [f"R{i}" for i in range(11)]
sp2 = [build_chart_spec(["r", "c", "n"], [[r, c, 1] for r in R11 for c in "abcd"], "comparison"),
       build_chart_spec(["r", "avg_score"], [[r, 0.5] for r in R11], "comparison"),
       build_chart_spec(["year", "month", "n"], [[y, m, m] for y in (2025, 2026) for m in range(1, 13)], "trend"),
       build_chart_spec(["ch", "n"], [[c, 5] for c in "abcdef"], "composition")]
lay = validate_layout([{"name": "Overview", "items": [{"chart": 0, "w": 8, "h": 2}, {"chart": 3, "w": 4, "h": 2},
                                                      {"findings": True, "w": 4, "h": 2}]},
                       {"name": "Regions", "items": [{"chart": 1, "w": 4, "h": 2}, {"chart": 2, "w": 8, "h": 2}]}],
                      sp2, True, purposes=["comparison", "comparison", "trend", "composition"])
check("overflow absorbed by sizing charts down to their minimum: 2 pages, no lone chart",
      len(lay["pages"]) == 2 and all(len(p["items"]) >= 2 for p in lay["pages"]), lay["pages"])
check("no 'did not fit' when shrinking solved it", not any("did not fit" in a for a in lay["adjustments"]), lay["adjustments"])

# 3. completeness: unknown ids, duplicates and missing charts are repaired
bad = LayoutPlan(pages=[LayoutPage(name="A", items=[LayoutItem(chart=7, w=6, h=1), LayoutItem(chart=2, w=6, h=1),
                                                    LayoutItem(chart=2, w=6, h=1)])])
lay = plan_layout("x", "x", charts, True, llm=FakeLLM(bad))
check("unknown id ignored, duplicate ignored, missing charts added", placed(lay) == [0, 1, 2, 3, 4], placed(lay))
check("key findings added to the first page when the agent forgot them",
      any(x.get("findings") for x in lay["pages"][0]["items"]))

# 4. no holes: free cells go to the neighbouring chart
lay = validate_layout([{"name": "P", "items": [{"findings": True, "w": 4, "h": 2}, {"chart": 2, "w": 4, "h": 1}]}],
                      specs, True)
occ = cells(lay["pages"][0])
check("page filled (no empty cells)", occ is not None and len(occ) == 24, sorted(lay["pages"][0]["items"], key=str))
lay = validate_layout([{"name": "P", "items": [{"chart": 2, "w": 4, "h": 1}, {"chart": 4, "w": 4, "h": 1}]}], specs, False)
check("one row only -> page of 1 row, charts share the full width",
      lay["pages"][0]["rows"] == 1 and sum(x["w"] for x in lay["pages"][0]["items"]) == 12, lay["pages"][0])

# 5. the agent fails -> fallback packing, still complete and readable
lay = plan_layout("x", "x", charts, True, llm=FakeLLM(RuntimeError("network")))
check("agent failure -> fallback", lay["source"] == "fallback")
check("fallback complete and inside the grid", placed(lay) == [0, 1, 2, 3, 4] and all(cells(p) is not None for p in lay["pages"]))

# 6. the prompt gives the agent the data facts and the minimum sizes
fake = FakeLLM(good)
plan_layout("complaints", "Complaints", charts, True, llm=fake)
check("prompt lists every chart with its minimum size", all(f"id {i}:" in fake.prompts[0] for i in range(5))
      and "min_w" in fake.prompts[0] and "9 categories x 4 rows" in fake.prompts[0], fake.prompts[0][-600:])
check("no charts -> empty layout", plan_layout("x", "x", [], True, llm=FakeLLM(good))["pages"] == [])
check("fallback_layout alone", placed(fallback_layout(specs, False)) == [0, 1, 2, 3, 4])
# 6b. a proposal that breaks a rule gets one retry with the broken rules named
class SeqLLM(FakeLLM):
    def with_structured_output(self, schema):
        def run(pv):
            self.prompts.append(pv.to_string())
            return self.answer.pop(0)
        return RunnableLambda(run)


seq = SeqLLM([bad, good])
lay = plan_layout("complaints", "Complaints", charts, True, llm=seq)
check("broken proposal -> retry -> the corrected proposal is used",
      len(seq.prompts) == 2 and [p["name"] for p in lay["pages"]] == ["Overview", "Where"], lay["pages"])
check("retry prompt names the broken rules", "broke these rules" in seq.prompts[1] and "not placed" in seq.prompts[1])
check("the retry is logged", lay["adjustments"] and lay["adjustments"][0].startswith("retried"), lay["adjustments"])
seq = SeqLLM([good])
plan_layout("complaints", "Complaints", charts, True, llm=seq)
check("good proposal -> no retry", len(seq.prompts) == 1)

# 7. pipeline: refused/empty charts are not laid out, ids point to positions in the dashboard's chart list
from dashboard.pipeline import DashboardItem, dashboard_layout
items = [DashboardItem(question="q0", purpose="comparison", is_kpi=False, status="answered", spec=specs[2], title="A"),
         DashboardItem(question="q1", purpose="trend", is_kpi=False, status="refused"),
         DashboardItem(question="q2", purpose="trend", is_kpi=False, status="answered", spec=specs[3], title="B")]
two = LayoutPlan(pages=[LayoutPage(name="Main", items=[LayoutItem(chart=0, w=6, h=2), LayoutItem(chart=1, w=6, h=2)])])
lay = dashboard_layout("r", "t", items, False, llm=FakeLLM(two))
check("pipeline maps ids to the dashboard's chart list (refused chart skipped)", placed(lay) == [0, 2], lay)
check("no charts shown -> no layout", dashboard_layout("r", "t", items[1:2], False, llm=FakeLLM(two)) is None)
# 07/12: key findings proposed on a later page are moved to the first page; two-chart pages are kept
late = LayoutPlan(pages=[
    LayoutPage(name="Where", items=[LayoutItem(chart=1, w=6, h=2), LayoutItem(chart=2, w=6, h=2)]),
    LayoutPage(name="Detail", items=[LayoutItem(chart=0, w=8, h=2), LayoutItem(chart=4, w=4, h=2)]),
    LayoutPage(name="Time", items=[LayoutItem(findings=True, w=4, h=2), LayoutItem(chart=3, w=8, h=2)])])
lay = plan_layout("x", "x", charts, True, llm=FakeLLM(late))
check("findings moved to the first page", any(x.get("findings") for x in lay["pages"][0]["items"]), lay["pages"][0])
check("findings logged", any("key findings moved" in a for a in lay["adjustments"]), lay["adjustments"])
check("every chart still placed once", sorted(x["chart"] for p in lay["pages"] for x in p["items"] if "chart" in x) == [0, 1, 2, 3, 4])
# 07/12 (held-out 2 G-C2): findings proposed on a page 'Key Findings' with two charts -> moved; the tab is renamed
kf = LayoutPlan(pages=[
    LayoutPage(name="Overview", items=[LayoutItem(chart=3, w=6, h=1), LayoutItem(chart=2, w=6, h=1),
                                       LayoutItem(chart=1, w=6, h=1)]),
    LayoutPage(name="Key Findings", items=[LayoutItem(findings=True, w=4, h=2), LayoutItem(chart=0, w=8, h=2),
                                           LayoutItem(chart=4, w=4, h=2)])])
lay = plan_layout("x", "x", charts, True, llm=FakeLLM(kf))
names = [p["name"] for p in lay["pages"]]
check("no tab called 'Key Findings' without the findings", all(
    any(x.get("findings") for x in p["items"]) for p in lay["pages"] if "finding" in p["name"].lower()), names)
check("the renamed tab is named after its charts", "Comparison" in " ".join(names), names)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
