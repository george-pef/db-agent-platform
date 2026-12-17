"""
UI render test (no browser, no server, no LLM): runs the <script> of ui/index.html
in macOS JavaScript (osascript -l JavaScript) with stubbed DOM/ECharts, renders one
ChartSpec of every type with renderSpec(), builds a full dashboard response with
buildResponse(), and checks that nothing throws.

Run:  PYTHONPATH=. python3proj tests/test_ui_render.py      (macOS only)
"""
import json, re, subprocess, sys, tempfile, os

from dashboard.chart_spec import build_chart_spec

B = ["Company 1", "Company 2", "Company 3"]
specs = {
    "line": build_chart_spec(["brand_name", "year", "month", "avg_score"], [[b, 2026, m, -0.3] for b in B for m in (6, 7, 8)], "trend"),
    "bar": build_chart_spec(["brand_name", "negative_share"], [["Company 1", 76.1], ["Company 3", 58.0]], "comparison"),
    "grouped": build_chart_spec(["a", "b", "n"], [[x, y, 3] for x in "ABCDEFGHIJ" for y in "XY"], "comparison"),
    "stacked": build_chart_spec(["brand", "positive_count", "negative_count"], [["A", 3, 5], ["B", 4, 1]], "composition"),
    "stacked100": build_chart_spec(["brand", "positive_pct", "negative_pct"], [["A", 30, 70], ["B", 45, 55]], "composition"),
    "doughnut": build_chart_spec(["seg", "customers"], [["a", 5], ["b", 3]], "composition"),
    "heatmap": build_chart_spec(["topic", "brand", "avg_score"], [[t, b, -0.5] for t in "PQRS" for b in B], "comparison"),
    "heatmap_dense": build_chart_spec(["category", "outcome", "n"], [[c, f"Outcome {i:02d}", i] for i in range(19) for c in "ABC"],
                                      "comparison"),
    "scatter": build_chart_spec(["likes", "followers"], [[1.0, 2.0], [2.0, 3.5]], "relationship"),
    "table": build_chart_spec(["a", "b"], [["x", "y"]], "comparison"),
    "kpi": dict(build_chart_spec(["share"], [[0.76]], "kpi"), value_format="percent"),
    "lollipop": build_chart_spec(["region", "average_satisfaction_score"], [["Αττική", 5.71], ["Κρήτη", 5.25]], "comparison"),
    "column": build_chart_spec(["segment", "customers"], [["A", 5], ["B", 3]], "comparison"),
}
specs["line"]["highlight"] = ["Company 1"]
from dashboard.pipeline import DashboardItem
from dashboard.scorecard import merge_scorecards
_firms = ["Παπαδόπουλος & Συνεργάτες", "Ιωάννου", "Κωνσταντίνου Legal"]
_sc = merge_scorecards([
    DashboardItem("overdue per firm", "ranking", False, "answered", "SELECT 1", spec=build_chart_spec(["firm_name", "overdue_count"], [[f, n] for f, n in zip(_firms, (81, 67, 55))], "ranking"), title="Overdue"),
    DashboardItem("avg days late per firm", "comparison", False, "answered", "SELECT 2", spec=build_chart_spec(["firm_name", "avg_days_late"], [[f, d] for f, d in zip(_firms, (1.78, 1.67, 1.88))], "comparison"), title="Avg days late"),
], DashboardItem, min_visible=0)
specs["scorecard"] = dict(_sc[0].spec, highlight=["Ιωάννου"])
item = lambda q, sp, st="answered": {"question": q, "purpose": "comparison", "status": st, "message": "no such metric",
                                    "sql": "SELECT 1", "spec": sp, "title": "T", "insight": "I", "grounding_passed": True,
                                    "has_chart": st == "answered" and sp is not None and sp["type"] not in ("table", "kpi")}
resp = {"intent": "dashboard", "status": "answered", "text_answer": None,
        "dashboard": {"title": "Test", "not_available": ["Replies (not collected): not available"],
                      "summary": ["Θεσσαλία leads with 159."], "period": "2026-06 → 2026-10"},
        "kpis": [item("k", specs["kpi"])],
        "charts": [item("a", specs["line"]), item("b", specs["heatmap"]), item("c", specs["bar"]), item("d", specs["doughnut"]),
                   item("x?", None, "refused")]}

d = tempfile.mkdtemp()
html = open("ui/index.html", encoding="utf-8").read()
open(os.path.join(d, "ui_check.js"), "w").write(re.search(r"<script>\n(.*)</script>", html, re.S).group(1))
json.dump(specs, open(os.path.join(d, "specs.json"), "w"))
json.dump(resp, open(os.path.join(d, "resp.json"), "w"))
# the same dashboard with a layout from the layout agent: findings + 2 charts on page 1, 2 charts side by side on page 2
resp2 = json.loads(json.dumps(resp))
resp2["dashboard"]["layout"] = {"source": "ai", "adjustments": [], "pages": [
    {"name": "Overview", "rows": 2, "items": [{"findings": True, "r": 0, "c": 0, "w": 4, "h": 2},
                                              {"chart": 0, "r": 0, "c": 4, "w": 8, "h": 1},
                                              {"chart": 1, "r": 1, "c": 4, "w": 4, "h": 1},
                                              {"chart": 2, "r": 1, "c": 8, "w": 4, "h": 1}]},
    {"name": "Channels", "rows": 1, "items": [{"chart": 3, "r": 0, "c": 0, "w": 12, "h": 1}]}]}
json.dump(resp2, open(os.path.join(d, "resp2.json"), "w"))
harness = open("tests/ui_harness.js").read().replace("ARGDIR", json.dumps(d + "/"))
open(os.path.join(d, "h.js"), "w").write(harness)
out = subprocess.run(["osascript", "-l", "JavaScript", os.path.join(d, "h.js")], capture_output=True, text=True)
print(out.stdout or out.stderr)
lines = [l for l in (out.stdout or "").splitlines() if l]
ok = (out.returncode == 0 and lines and not any("ERROR" in l for l in lines)
      and "na=true" in out.stdout and "refused-note=true" in out.stdout and "kpi: OK 76%" in out.stdout
      and "summary=true" in out.stdout and "period=true" in out.stdout and "highlight=true" in out.stdout
      and "lollipop: OK type=bar+scatter" in out.stdout
      and "heatmap_dense: OK rows=19 interval0=true scroll=true" in out.stdout
      and "layout: tabs=Overview|Channels|Notes rows=repeat(2,minmax(0,1fr)) cells=1 / span 4/1 / span 2,5 / span 8/1 / span 1/compact,"
          "5 / span 4/2 / span 1/compact,9 / span 4/2 / span 1/compact rendered=3/4" in out.stdout
      and "layout tab 2: rendered=4/4 grid=true" in out.stdout
      and "scorecard: OK html=true heat=true bar=true top=true hl=true" in out.stdout
      and "tabs=Overview|Comparison|Notes" in out.stdout and "rendered=2/4" in out.stdout and "after tab 2: rendered=4/4" in out.stdout)
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
