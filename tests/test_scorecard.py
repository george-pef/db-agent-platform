"""
Scorecard merge (dashboard/scorecard.py): charts that break different measures down by the same
dimension become one table; everything else is left alone. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_scorecard.py
"""
import sys

from dashboard.chart_spec import build_chart_spec
from dashboard.pipeline import DashboardItem
from dashboard.scorecard import merge_scorecards

FIRMS = ["Papadopoulos", "Ioannou", "Konstantinou", "Dimitriou"]
DEPTS = ["Compliance", "Credit", "Risk Management"]


def item(q, cols, rows, purpose="comparison", title="", grounded=True, status="answered"):
    return DashboardItem(q, purpose, False, status, f"SELECT '{q}'", columns=cols, rows=rows,
                         spec=build_chart_spec(cols, rows, purpose) if rows else None, title=title or q,
                         insight=f"insight {q}.", grounding_passed=grounded)


passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra and not cond else ""))


over_f = item("overdue per firm", ["firm_name", "overdue_count"], [[f, n] for f, n in zip(FIRMS, (81, 67, 56, 32))], "ranking")
late_f = item("avg days late per firm", ["firm_name", "avg_days_late"], [[f, d] for f, d in zip(FIRMS, (1.78, 1.67, 1.88, 1.70))])
over_d = item("overdue per dept", ["department", "overdue_count"], [[d, n] for d, n in zip(DEPTS, (163, 143, 122))], "ranking")
late_d = item("avg days late per dept", ["department", "avg_days_late"], [[d, n] for d, n in zip(DEPTS, (1.13, 1.25, 1.10))])
trend = item("overdue per month", ["year", "month", "n"], [[2025, m, m * 3] for m in range(1, 7)], "trend")

out = merge_scorecards([over_f, late_f, over_d, late_d, trend], DashboardItem, min_visible=0)
check("1 two pairs → two scorecards + trend", [c.spec["type"] for c in out] == ["scorecard", "scorecard", "line"],
      [c.spec["type"] for c in out])
sc = out[0].spec
check("2 ranked by the first measure", sc["categories"] == FIRMS, sc["categories"])
check("3 second measure follows its category", sc["series"][1]["values"] == [1.78, 1.67, 1.88, 1.70], sc["series"][1]["values"])
check("4 averages shown as heat, counts as bars", [s["display"] for s in sc["series"]] == ["bar", "heat"])
check("5 SQL of both kept", "overdue per firm" in out[0].sql and "avg days late per firm" in out[0].sql)
check("6 insights of both kept", "insight overdue per firm." in out[0].insight and "insight avg days late per firm." in out[0].insight)
check("7 CSV rows = categories × measures", out[0].rows[0] == ["Papadopoulos", 81.0, 1.78], out[0].rows[0])
check("8 title names the dimension", out[0].title.endswith("scorecard"), out[0].title)

# different dimensions are not merged
out = merge_scorecards([over_f, over_d], DashboardItem, min_visible=0)
check("9 different categories → unchanged", [c.spec["type"] for c in out] == ["bar", "bar"] or
      all(c.spec["type"] != "scorecard" for c in out), [c.spec["type"] for c in out])

# a flagged chart is not merged (its warning must stay visible)
bad = item("avg days late per firm", ["firm_name", "avg_days_late"], [[f, 1.5] for f in FIRMS], grounded=False)
out = merge_scorecards([over_f, bad], DashboardItem, min_visible=0)
check("10 unverified chart not merged", all(c.spec["type"] != "scorecard" for c in out))

# a single chart, trends and refused items are left alone
refused = item("x", [], [], status="refused")
out = merge_scorecards([over_f, trend, refused], DashboardItem, min_visible=0)
check("11 nothing to merge → same list", out == [over_f, trend, refused])

# missing category in the second measure → None, not a shifted value
late_3 = item("avg days late 3 firms", ["firm_name", "avg_days_late"], [[f, d] for f, d in zip(FIRMS[:3] + ["Extra"], (1.78, 1.67, 1.88, 2.0))])
out = merge_scorecards([over_f, late_3], DashboardItem, min_visible=0)
s = out[0].spec if out[0].spec["type"] == "scorecard" else None
check("12 partial overlap below threshold → not merged", s is None)

# three measures max, the 4th stays a chart
m3 = item("cost per firm", ["firm_name", "total_cost"], [[f, c] for f, c in zip(FIRMS, (900, 500, 700, 100))])
m4 = item("count per firm", ["firm_name", "process_count"], [[f, c] for f, c in zip(FIRMS, (300, 250, 200, 90))])
out = merge_scorecards([over_f, late_f, m3, m4], DashboardItem, min_visible=0)
check("13 at most 3 measures per scorecard", len(out) == 2 and len(out[0].spec["series"]) == 3, [c.spec["type"] for c in out])

# dashboard-level variety (29/11: one bar chart per dashboard): the rest change type in rotation, never their data
from dashboard.scorecard import diversify
REG = ["Attica", "Crete", "Macedonia", "Thessaly", "Epirus", "Thrace", "Ionian", "Aegean"]
b1 = item("complaints per region", ["region", "complaints"], [[r, 100 - i] for i, r in enumerate(REG)], "ranking")
b2 = item("cost per action", ["action", "total_cost"], [[a, c] for a, c in zip("ABCD", (900.5, 500.2, 300.1, 100.7))], "ranking")
b3 = item("processes per status", ["status", "n"], [["Open", 97], ["Closed", 1966], ["Cancelled", 158]], "ranking")
b4 = item("avg handling per channel", ["channel", "minutes"], [[r, 10.5 + i] for i, r in enumerate(REG)], "ranking")
for x in (b1, b2, b3, b4):
    x.spec["type"] = "bar"
before = [list(x.spec["series"][0]["values"]) for x in (b1, b2, b3, b4)]
out = diversify([b1, b2, trend, b3, b4])
check("14 first bar stays a bar, the second (amounts, not counts) → dot plot",
      b1.spec["type"] == "bar" and b2.spec["type"] == "lollipop", (b1.spec["type"], b2.spec["type"]))
check("15 third bar (3 counts) → doughnut", b3.spec["type"] == "doughnut", b3.spec["type"])
check("16 fourth bar (8 categories, a dot plot already used) → column, not a second dot plot",
      b4.spec["type"] == "bar_vertical", b4.spec["type"])
check("17 trend untouched, data unchanged", trend.spec["type"] == "line"
      and before == [list(x.spec["series"][0]["values"]) for x in (b1, b2, b3, b4)])

# 07/12: a merge never leaves fewer than MIN_VISIBLE (4) visible charts (held-out 2: legal dashboard = one scorecard)
out = merge_scorecards([over_f, late_f, over_d, late_d, trend], DashboardItem)
check("18 default guard: the first pair merges (5 -> 4 visible), the second does not (would leave 3)",
      [x.spec["type"] for x in out][0] == "scorecard" and len(out) == 4, [x.spec["type"] for x in out])
out = merge_scorecards([over_f, over_d, trend], DashboardItem)
check("19 three charts: nothing merged, all stay visible", len(out) == 3 and all(x.spec["type"] != "scorecard" for x in out),
      [x.spec["type"] for x in out])

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
