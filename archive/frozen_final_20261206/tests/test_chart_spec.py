"""
Isolated test for dashboard/chart_spec.py (no LLM, no DB). Data shapes are the
real results of the P4 baseline runs (24/10).

Run:  PYTHONPATH=. python3proj tests/test_chart_spec.py
"""
from datetime import date

from dashboard.chart_spec import build_chart_spec, value_format, summarize_spec

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   ({detail})" if not cond else ""))
    passed += bool(cond)
    failed += not cond


BRANDS = ["Company 1", "Company 2", "Company 3", "Company 4", "Company 5"]

# S4: brand × (year, month) × avg  → multi-series line (was: one tangled line of 24 points)
rows = [[b, 2026, m, -0.3 + 0.01 * m] for b in BRANDS for m in (6, 7, 8, 9, 10)]
s = build_chart_spec(["brand_name", "year", "month", "average_sentiment_score"], rows, "trend")
check("S4 → line", s["type"] == "line", s["type"])
check("S4 → 5 series (one per brand)", len(s["series"]) == 5, len(s["series"]))
check("S4 → x = 5 periods 2026-06..2026-10", s["categories"] == ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10"],
      s["categories"])
check("S4 → score format", s["value_format"] == "score", s["value_format"])

# S3-2 style: brand × 'YYYY-MM' × count
rows = [[b, f"2026-{m:02d}", float(10 + m)] for b in BRANDS for m in (6, 7, 8)]
s = build_chart_spec(["brand_name", "month", "total_negative_posts"], rows, "trend")
check("brand × YYYY-MM → line with 5 series", s["type"] == "line" and len(s["series"]) == 5, (s["type"], len(s["series"])))
check("counts → integer format", s["value_format"] == "integer", s["value_format"])

# C2-3: 144 rows month × 6 channels
chans = ["ATM", "Internet Banking", "Mobile App", "RM", "Κατάστημα", "Τηλεφωνικό Κέντρο"]
rows = [[f"20{24 + (m // 12)}-{m % 12 + 1:02d}", c, 4210736.16 + m] for m in range(24) for c in chans]
s = build_chart_spec(["month", "channel_name", "total_transaction_volume"], rows, "trend")
check("C2 → line, 6 series, 24 periods sorted", s["type"] == "line" and len(s["series"]) == 6
      and len(s["categories"]) == 24 and s["categories"] == sorted(s["categories"]))
check("large amounts → money format", s["value_format"] == "money", s["value_format"])

# S2-4: topic × brand × avg → heatmap
topics = ["Pricing", "Quality", "Packaging", "Scent", "Ingredients", "Availability", "Customer Service", "Brand Image"]
rows = [[t, b, -0.5] for t in topics for b in BRANDS]
s = build_chart_spec(["topic_name", "brand_name", "average_sentiment_score"], rows, "comparison")
check("topic × brand → heatmap", s["type"] == "heatmap", s["type"])
check("heatmap axes 8 × 5", len(s["categories"]) == 8 and len(s["y_categories"]) == 5)

# S1-3: brand + positive/negative/neutral counts → stacked bar
rows = [["Company 1", 36, 118, 1], ["Company 2", 56, 98, 8], ["Company 3", 71, 102, 3]]
s = build_chart_spec(["brand_name", "positive_count", "negative_count", "neutral_count"], rows, "composition")
check("brand + 3 counts → stacked_bar with 3 series", s["type"] == "stacked_bar" and len(s["series"]) == 3, s["type"])

# shares in percent → 100% stacked
rows = [["Company 1", 23.2, 76.1, 0.7], ["Company 3", 40.3, 58.0, 1.7]]
s = build_chart_spec(["brand_name", "positive_pct", "negative_pct", "neutral_pct"], rows, "composition")
check("brand + 3 pct → stacked_bar_100, percent format", s["type"] == "stacked_bar_100" and s["value_format"] == "percent",
      (s["type"], s["value_format"]))

# C4: segment counts, composition → doughnut
rows = [["Mass Market", 4457], ["Mass Affluent", 2500], ["Affluent", 1489], ["Private Banking", 314], ["Corporate SME", 939]]
s = build_chart_spec(["segment_name", "customer_count"], rows, "composition")
check("C4 composition ≤6 → doughnut", s["type"] == "doughnut", s["type"])
s = build_chart_spec(["segment_name", "customer_count"], rows, "comparison")
check("same data, comparison, ≤6 additive → column sorted desc", s["type"] == "bar_vertical" and s["series"][0]["values"][0] == 4457, s["type"])
s = build_chart_spec(["segment_name", "customer_count"], rows, "ranking")
check("same data, ranking → horizontal bar", s["type"] == "bar", s["type"])
rows = [["Αττική", 5.71], ["Κρήτη", 5.25], ["Δυτική Ελλάδα", 5.04]]
check("averages comparison (satisfaction 5.04–5.71) → lollipop",
      build_chart_spec(["region", "average_satisfaction_score"], rows, "comparison")["type"] == "lollipop")
rows = [["A", 76.1], ["B", 58.0]]
# changed 22/11: a share per category that is not a part of a whole is a rate -> dot plot (fewer bar charts;
# a dot encodes position, not length, so it does not need a zero baseline)
check("rate comparison (negative share per brand) → dot plot", build_chart_spec(["brand", "negative_share_pct"], rows, "comparison")["type"] == "lollipop")

# averages are never a doughnut
rows = [["A", 0.2], ["B", 0.5], ["C", 0.1]]
check("averages, composition → not a doughnut",
      build_chart_spec(["segment", "average_score"], rows, "composition")["type"] != "doughnut")

# C3-1: 60 branches → top 15 + note
rows = [[f"B-{2000 + i}", 1000 + i] for i in range(60)]
s = build_chart_spec(["branch_code", "total_transaction_amount"], rows, "ranking")
check("60 categories → top 15 bar + note", s["type"] == "bar" and len(s["categories"]) == 15 and "Top 15" in s.get("note", ""))

# KPI
s = build_chart_spec(["avg_sentiment"], [[-0.108]], "kpi")
check("1 row × 1 number → kpi", s["type"] == "kpi" and s["value"] == -0.108)
s = build_chart_spec(["brand_name", "negative_post_count"], [["Company 1", 118]], "ranking")
check("1 row winner → kpi with context", s["type"] == "kpi" and "Company 1" in s["context"])

# date objects
rows = [[date(2026, 6, d), float(d)] for d in range(1, 8)]
check("DATE objects → line", build_chart_spec(["date_key", "posts"], rows, "trend")["type"] == "line")

# month names are categories, not a time axis (they mix years)
rows = [["Ιανουάριος", 5.0], ["Φεβρουάριος", 6.0], ["Μάρτιος", 7.0]]
check("month names → bar (not line)", build_chart_spec(["month_name", "n"], rows, "trend")["type"] == "bar")

# scatter
rows = [[float(i), float(2 * i)] for i in range(10)]
check("2 numeric columns → scatter", build_chart_spec(["likes", "followers"], rows, "relationship")["type"] == "scatter")

# explicit chart type override
rows = [["A", 3], ["B", 5], ["C", 2]]
check("explicit pie → doughnut", build_chart_spec(["k", "n"], rows, "comparison", explicit_type="pie")["type"] == "doughnut")
rows = [[b, f"2026-0{m}", 1.0] for b in BRANDS for m in (6, 7, 8)]
check("explicit pie on multi-series → stacked_bar (honest)",
      build_chart_spec(["b", "month", "n"], rows, "trend", explicit_type="pie")["type"] == "stacked_bar")

# year + Greek month name (C1 v2) → chronological period labels, line
rows = [[2024, "Δεκέμβριος", 2.1e6], [2024, "Ιούλιος", 2.0e6], [2025, "Ιανουάριος", 2.2e6], [2024, "Σεπτέμβριος", 2.05e6]]
s = build_chart_spec(["year", "month_name", "total_payment_amount"], rows, "trend")
check("year + Greek month names → line over 2024-07..2025-01", s["type"] == "line"
      and s["categories"] == ["2024-07", "2024-09", "2024-12", "2025-01"], (s["type"], s["categories"]))
# key columns are labels (C3 v2: geography_key became a scatter axis)
rows = [[121, 10, 7], [124, 12, 9], [127, 8, 5]]
s = build_chart_spec(["geography_key", "total_interactions", "resolved_interactions"], rows, "composition")
check("geography_key is a category, not a scatter axis", s["type"] != "scatter", s["type"])

# S4 v2b: one 'month_year' column with 'YYYY-MM' values must not be merged with itself
rows = [[f"2026-{m:02d}", b, 0.1 * m] for m in (6, 7, 8) for b in BRANDS]
s = build_chart_spec(["month_year", "brand_name", "avg_sentiment_score"], rows, "trend")
check("month_year column → multi-series line over 2026-06..08", s["type"] == "line" and s["categories"] == ["2026-06", "2026-07", "2026-08"]
      and len(s["series"]) == 5, (s["type"], s["categories"][:3]))

# shares that add up to 100% are parts of a whole → doughnut; shares that do not → bar
rows = [["Digital", 33.3], ["Physical", 33.5], ["Assisted", 33.2]]
check("composition of shares summing to 100 → doughnut", build_chart_spec(["channel_category", "share_pct"], rows, "composition")["type"] == "doughnut")
rows = [["A", 7.9], ["B", 8.2]]
check("composition of rates not summing to 100 → not doughnut", build_chart_spec(["segment", "late_share"], rows, "composition")["type"] != "doughnut")

# crm 25/10: satisfaction score 1..10 with counts → histogram (columns), not scatter
rows = [[i, c] for i, c in zip(range(1, 11), [105, 105, 105, 91, 102, 95, 112, 101, 80, 87])]
s = build_chart_spec(["satisfaction_score", "complaint_count"], rows, "distribution")
check("score buckets + counts → column histogram 1..10", s["type"] == "bar_vertical" and s["categories"][0] == "1"
      and s["series"][0]["values"][0] == 105 and s["value_format"] == "integer", (s["type"], s.get("value_format")))
rows = [[float(i), float(2 * i) + 0.5] for i in range(30)]
check("continuous numeric pairs stay a scatter", build_chart_spec(["likes", "followers"], rows, "relationship")["type"] == "scatter")

# social 30/10: n_rows is metadata; thin cells are flagged and never narrated
rows = [["Company 2", "Scent", 0.65, 40], ["Company 1", "Customer Service", 0.90, 1], ["Company 3", "Scent", 0.66, 30],
        ["Company 5", "Scent", 0.70, 25], ["Company 3", "Pricing", -0.61, 43], ["Company 2", "Pricing", -0.61, 40],
        ["Company 1", "Scent", 0.39, 15], ["Company 5", "Pricing", -0.53, 24], ["Company 1", "Pricing", -0.68, 34]]
s = build_chart_spec(["brand_name", "topic_name", "avg_sentiment_score", "n_rows"], rows, "comparison")
check("n_rows is not plotted as a measure", s["type"] == "heatmap" and len(s["series"][0]["values"][0]) == 4, s["type"])
check("heatmap carries no warning note (nothing faded or hidden)", "note" not in s, s.get("note"))
txt = summarize_spec(s)
check("thin cell (0.90) not narrated", "0.9" not in txt.replace("0.90", "0.9").split("COMPUTED")[0], txt[:200])
check("computed fact: best in Scent = Company 5", "Scent: highest Company 5 = 0.7" in txt, txt)
rows = [["Company 1", "positive", 55], ["Company 1", "negative", 122], ["Company 3", "positive", 106], ["Company 3", "negative", 124],
        ["Company 2", "positive", 85], ["Company 2", "negative", 120], ["Company 3", "neutral", 2], ["Company 2", "neutral", 2]]
s = build_chart_spec(["brand_name", "sentiment", "aspect_mentions"], rows, "composition")
check("brand × label counts, composition → heatmap (3×3)", s["type"] == "heatmap", s["type"])

# formats
check("value_format pct by name", value_format("negative_share", [76.1]) == "percent")
check("summarize_spec mentions series values", "Company 1" in summarize_spec(
    build_chart_spec(["brand_name", "n"], [["Company 1", 3], ["Company 3", 5]], "comparison")))

_s = summarize_spec(build_chart_spec(["brand_name", "avg_score"], [["Company 5", 0.0539063], ["Company 1", -0.3180645]], "comparison"))
check("narrator data: scores rounded (no 0.0539063)", "0.054" in _s and "0.0539063" not in _s, _s)
_s = summarize_spec(build_chart_spec(["firm", "dept", "n"], [[f, d, 160.0] for f in "ABC" for d in "XYZ"], "comparison"))
check("narrator data: whole numbers without .0", ": 160" in _s and "160.0" not in _s, _s[:120])
# a rate per category (not parts of a whole) is read like an average: dot plot, not bars
_r = build_chart_spec(["legal_action", "overdue_share_pct"], [["Auction", 31.2], ["Payment order", 18.5], ["Lawsuit", 22.0]], "ranking")
check("rate % per category -> lollipop", _r["type"] == "lollipop", _r["type"])
_r = build_chart_spec(["segment", "customer_share_pct"], [["A", 50.0], ["B", 30.0], ["C", 20.0]], "composition")
check("shares that add up to 100 stay a doughnut", _r["type"] == "doughnut", _r["type"])

_r = build_chart_spec(["holiday_name", "n"], [["Χριστούγεννα", 5], [None, 40], ["None", 3]], "comparison")
check("missing category shown as (none)", "(none)" in _r["categories"] and "None" not in _r["categories"], _r["categories"])

_k = build_chart_spec(["overdue_count", "total_closed_processes", "share_overdue"], [[428, 1966, 21.7701]], "kpi")
check("one row, several numbers → KPI on the share, others as context",
      _k["type"] == "kpi" and _k["value"] == 21.7701 and "1966" in _k["context"] and _k["value_format"] == "percent", _k)

# live 29/11 (D4): "total_revenue_generated" contains "rate" -> the revenue KPI was shown as 7657574%
_k = build_chart_spec(["total_revenue_generated"], [[7657574.3]], "kpi")
check("'generated' is not a rate: revenue KPI formatted as money", _k["value_format"] == "money", _k["value_format"])
check("whole words still count: response_rate is a percent, avg_score an average",
      value_format("response_rate", [0.36]) == "percent")
_b = build_chart_spec(["campaign_type", "revenue_generated"], [["Email", 1560201.37], ["SMS", 700421.34], ["Direct Mail", 1430000.5]],
                      "composition")
check("revenue by type is additive (doughnut allowed), not an average", _b["type"] in ("doughnut", "bar", "bar_vertical")
      and _b["value_format"] == "money", (_b["type"], _b["value_format"]))

# live 29/11 (D4): responses (2,527) and response rate (0.36) as two bar series on one axis
_m = build_chart_spec(["campaign_type", "total_responses", "response_rate"],
                      [["Email", 2527, 0.348], ["SMS", 1340, 0.352], ["Social Media", 1109, 0.348]], "composition")
check("count + rate per category -> scorecard, one column per measure in its own format",
      _m["type"] == "scorecard" and [s_["value_format"] for s_ in _m["series"]] == ["integer", "percent"], _m.get("type"))
_g = build_chart_spec(["segment", "deposits", "withdrawals"], [["A", 120.5, 90.25], ["B", 80.75, 60.5], ["C", 40.5, 30.25]],
                      "comparison")
check("two measures of the same kind and scale stay a grouped bar", _g["type"] == "grouped_bar", _g["type"])

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
