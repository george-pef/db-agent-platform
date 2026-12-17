import os
"""
Isolated test for dashboard/pipeline.check_consistency and the one-retry loop of
run_item (fake Q&A and fake narrator: no LLM, no DB). Cases are the real
mismatches of the v2 run (24/10): C1 'share' answered with amounts, C3 'per
Region' answered per branch, trend without a time axis.

Run:  PYTHONPATH=. python3proj tests/test_consistency_critic.py
"""
import pickle

import dashboard.pipeline as P
from dashboard.chart_spec import build_chart_spec
from dashboard.narrator import Narration
from dashboard.planner import PlanItem
from dashboard.semantic_model import build_semantic_model
from qa.agents.sql_executor import ExecutionResult
from qa.indexing.index_cache import _cache_path

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   ({detail})" if not cond else ""))
    passed += bool(cond)
    failed += not cond


b = pickle.load(open(_cache_path("generated_docs/schema_1_documentation.json"), "rb"))
SM = build_semantic_model(b.doc, b.value_index.values_by_column(), b.table_stats)


def it(q, purpose="comparison", dims=()):
    return PlanItem(question=q, purpose=purpose, measure="m", dimensions=list(dims), time_grain=None, rationale="r")


# C1: share asked, amounts returned
spec = build_chart_spec(["segment_name", "total_payments"], [["Mass Market", 1864079.74], ["Affluent", 546511.72]], "ranking")
fb = P.check_consistency(it("What is the share of loan payments where 'Late Payment Indicator' is true per Segment Name?",
                            "ranking", ["Segment Name"]), spec, SM)
check("C1: share question with values > 100 → feedback", fb and "share/percentage" in fb, fb)
spec = build_chart_spec(["segment_name", "late_share"], [["Mass Market", 7.9], ["Affluent", 8.2]], "ranking")
check("share in 0-100 → ok", P.check_consistency(it("What is the share of late payments per Segment Name?", "ranking",
                                                    ["Segment Name"]), spec, SM) is None)

# C3: per Region asked, result per branch
spec = build_chart_spec(["branch_name", "n"], [["Κατάστημα Αθήνα 1", 900], ["Κατάστημα Βόλος 4", 800]], "comparison")
fb = P.check_consistency(it("What is the number of transactions per Region?", dims=["Region"]), spec, SM)
check("C3: per Region but grouped per branch → feedback names Region + Geography", fb and "Region" in fb and "Geography" in fb, fb)
spec = build_chart_spec(["region", "n"], [["Αττική", 900], ["Κρήτη", 800]], "comparison")
check("grouped by real Region values → ok", P.check_consistency(it("x per Region", dims=["Region"]), spec, SM) is None)

# trend without time axis
spec = build_chart_spec(["channel_name", "n"], [["ATM", 5], ["Mobile App", 7]], "trend")
check("trend without time axis → feedback", "time axis" in (P.check_consistency(it("trend of n per month", "trend"), spec, SM) or ""))
spec = build_chart_spec(["month", "n"], [["2025-01", 5], ["2025-02", 7], ["2025-03", 6]], "trend")
check("trend with periods → ok", P.check_consistency(it("trend of n per month", "trend"), spec, SM) is None)

# screenshot 25/10: attribute used as a FILTER is not a missing breakdown
bs = pickle.load(open(_cache_path("generated_docs/social_db_documentation.json"), "rb"))
SMS = build_semantic_model(bs.doc, bs.value_index.values_by_column(), bs.table_stats)
spec = build_chart_spec(["month", "mentions"], [["2026-06", 41], ["2026-07", 49], ["2026-08", 43]], "trend")
check("Topic Name used as filter ('Pricing' and 'Quality') → no false warning", P.check_consistency(
    it("What is the trend of aspect mentions for Company 1 per month for the topics 'Pricing' and 'Quality'?", "trend",
       ["Topic Name"]), spec, SMS) is None)
spec = build_chart_spec(["segment_name", "avg_amount"], [["Affluent", 1021.0], ["Mass Market", 1016.0]], "comparison")
check("Channel Category 'Digital' as filter → no false warning", P.check_consistency(
    it("What is the average Transaction Amount per Segment Name for 'Digital' channels?", "comparison",
       ["Segment Name", "Channel Category"]), spec, SM) is None)
# screenshot 25/10: a trend that came back as one number
spec = build_chart_spec(["total_transactions"], [[194829]], "trend")
check("trend answered with a single number → feedback", "single number" in (P.check_consistency(
    it("What is the monthly trend of digital transactions?", "trend"), spec, SM) or ""))

# follow-up 25/10: integer date key converted wrongly → years 2191
spec = build_chart_spec(["month", "channel_name", "n"], [[f"2191-{m:02d}", c, 23000] for m in (9, 10, 11) for c in ("ATM", "Web")], "trend")
check("impossible years on the time axis → feedback", "impossible years" in (P.check_consistency(it("n per month", "trend"), spec, SM) or ""))

# screenshot 25/10 (social): retweets all 0 / flat sentiment lines / shares all 100
spec = build_chart_spec(["brand", "month", "retweets"], [[b, f"2026-0{m}", 0] for b in ("A", "B") for m in (6, 7, 8)], "trend")
check("all-zero result → feedback", "is 0" in (P.check_consistency(it("Retweets per brand per month", "trend"), spec, SM) or ""))
spec = build_chart_spec(["brand", "month", "avg_score"], [[b, f"2026-0{m}", v] for b, v in (("A", -0.26), ("B", 0.05)) for m in (6, 7, 8)], "trend")
check("every series constant over time → feedback", "same value in every period" in (P.check_consistency(it("Sentiment per brand per month", "trend"), spec, SM) or ""))
spec = build_chart_spec(["brand", "month", "avg_score"], [["A", "2026-06", 0.9], ["A", "2026-07", -0.1], ["A", "2026-08", 0.2]], "trend")
check("varying series → ok", P.check_consistency(it("Sentiment per month", "trend"), spec, SM) is None)
spec = build_chart_spec(["brand_name", "share_of_posts"], [["Company 1", 100.0], ["Company 3", 100.0], ["Company 2", 100.0]], "composition")
check("shares not adding up to 100 → feedback", "add up to" in (P.check_consistency(it("What is the share of posts per Brand Name?", "composition"), spec, SM) or ""))
spec = build_chart_spec(["brand_name", "share_of_posts"], [["Company 1", 20.6], ["Company 3", 23.4], ["Company 2", 21.5], ["Company 4", 17.5], ["Company 5", 17.0]], "composition")
check("shares adding up to 100 → ok", P.check_consistency(it("What is the share of posts per Brand Name?", "composition"), spec, SM) is None)

# screenshot 25/10 (crm): "per Channel Name" answered with the customer's PREFERRED channel codes
spec = build_chart_spec(["preferred_channel", "complaint_share"], [["BR", 26.45], ["WEB", 24.9], ["CALL", 24.1], ["MOBILE", 22.0], ["RM", 2.54]], "composition")
fb = P.check_consistency(it("What is the share of complaints per Channel Name?", "composition", ["Channel Name"]), spec, SM,
                         "SELECT c.preferred_channel, ... FROM fact_customer_interaction f JOIN dim_customer c ON ...")
check("preferred channel instead of Channel Name → feedback with the join path",
      fb and "dim_channel.channel_name" in fb and "fact_customer_interaction.channel_key = dim_channel.channel_key" in fb, fb)

# screenshot 30/10: region repeated (top 15 of 1000) = grouped finer than asked
spec = build_chart_spec(["region", "complaints"], [["Ιόνια Νησιά", 22], ["Κρήτη", 14], ["Ιόνια Νησιά", 13]], "comparison")
check("duplicate categories → feedback", "several times" in (P.check_consistency(it("Complaints per Region", dims=["Region"]), spec, SM) or ""))

# KPI strip topped up from verified charts (no LLM, no new query)
good = P.DashboardItem(question="q", purpose="comparison", is_kpi=False, status="answered",
                       spec=build_chart_spec(["brand_name", "average_likes"], [["Company 3", 98.47], ["Company 5", 101.04]], "comparison"), title="t")
bad = P.DashboardItem(question="q", purpose="comparison", is_kpi=False, status="answered", grounding_passed=False,
                      spec=build_chart_spec(["brand_name", "total"], [["A", 900], ["B", 5]], "comparison"), title="t")
d = P.derived_kpis([bad, good], 1)
check("derived KPI: skips flagged charts, takes the max with its category",
      len(d) == 1 and d[0].spec["value"] == 101.04 and d[0].spec["context"] == "Company 5" and d[0].spec["type"] == "kpi", d)
check("derived KPI: nothing when none needed", P.derived_kpis([good], 0) == [])

# hint for refusals
check("hint says where Region lives", P._hint(it("q", dims=["Region"]), SM) == "Region is a field of Geography")

# ---------------- retry loop with a fake Q&A
calls = []


class Final:
    def __init__(self, cols, rows):
        self.result = ExecutionResult(success=True, columns=cols, rows=rows, row_count=len(rows))


def fake_ask(question, request, item, doc_path):
    calls.append(question)
    if len(calls) == 1:   # first: refused (Region not found)
        return {"status": "refused", "answer": "I can't answer that.", "sql": "SELECT 'NOT_ANSWERABLE'", "final": None}
    return {"status": "answered", "sql": "SELECT g.region, SUM(t.amount) ...", "answer": "",
            "final": Final(["region", "total_amount"], [("Αττική", 120000000.5), ("Κρήτη", 50000000.25)])}


P._ask = fake_ask
P.narrate = lambda *a, **k: (Narration(title="Amount by region", insight="Αττική leads."), True, [])
out = P.run_item(it("What is the total Transaction Amount per Region?", dims=["Region"]), "branch performance by region",
                 "doc.json", sm=SM)
check("refused → retried once", len(calls) == 2, calls)
check("retry question carries the hint", "Region is a field of Geography" in calls[1], calls[-1])
check("retry answered → chart", out.status == "answered" and out.spec["type"] in ("bar", "bar_vertical"), (out.status, out.spec))

calls.clear()


def always_amounts(question, request, item, doc_path):
    calls.append(question)
    return {"status": "answered", "sql": "SELECT ...", "answer": "",
            "final": Final(["segment_name", "total_payments"], [("Mass Market", 1864079.74), ("Affluent", 546511.72)])}


P._ask = always_amounts
out = P.run_item(it("What is the share of late payments per Segment Name?", "ranking", ["Segment Name"]), "risk", "d", sm=SM)
check("persistent mismatch → max 2 attempts", len(calls) == 2, len(calls))
# 07/12: a share above 100% after the retry is an impossible value, not a small-data case → notes, not a chart
check("persistent impossible share (amounts) → not drawn, explained in notes",
      out.status == "empty" and out.spec is None and "above 100%" in out.message, (out.status, out.message))

# live 25/10: retry of a mismatching result FAILED → keep the first result, flagged
calls.clear()


def mismatch_then_error(question, request, item, doc_path):
    calls.append(question)
    if len(calls) == 1:
        return {"status": "answered", "sql": "SELECT brand, SUM(likes) ...", "answer": "",
                "final": Final(["brand_name", "total_likes"], [("Company 3", 5524.0), ("Company 2", 5484.0)])}
    return {"status": "error", "sql": "", "answer": "", "final": None}


P._ask = mismatch_then_error
out = P.run_item(it("What is the share of total Likes per Brand Name?", "composition", ["Brand Name"]), "r", "d", sm=SM)
check("failed retry, first result impossible (share = amounts) → notes", out.status == "empty" and out.spec is None,
      (out.status, out.message))
calls.clear()


def shares_then_error(question, request, item, doc_path):
    calls.append(question)
    if len(calls) == 1:   # shares of a whole that do not add up to 100: wrong but possible values
        return {"status": "answered", "sql": "SELECT brand, ...", "answer": "",
                "final": Final(["brand_name", "post_share"], [("A", 49.0), ("B", 45.0), ("C", 31.0)])}
    return {"status": "error", "sql": "", "answer": "", "final": None}


P._ask = shares_then_error
out = P.run_item(it("What is the share of posts per Brand Name?", "composition", ["Brand Name"]), "r", "d", sm=SM)
check("failed retry → first (possible) result kept and flagged", out.status == "answered" and out.spec
      and out.grounding_passed is False, (out.status, out.grounding_issues))

# 22/11: a "trend" that still has no time axis after the retry (live: overdue share by holiday name) → notes
calls.clear()


def never_time(question, request, item, doc_path):
    calls.append(question)
    return {"status": "answered", "sql": "SELECT holiday_name, ...", "answer": "",
            "final": Final(["holiday_name", "overdue_share"], [("Εθνική Εορτή", 54.5), ("Χριστούγεννα", 25.0), ("Θεοφάνεια", 10.0)])}


P._ask = never_time
out = P.run_item(it("How has the overdue share changed over time per Holiday Name?", "trend", ["Holiday Name"]), "r", "d", sm=SM)
check("trend without time axis after retry → not drawn, explained in notes",
      out.status == "empty" and out.spec is None and "no time axis" in out.message and len(calls) == 2, (out.status, out.message))

# 22/11: a rate within each group is not a share of a whole (no "add up to 100" issue)
_sp = P.build_chart_spec(["brand_name", "positive_share"], [["Company 5", 49.09], ["Company 3", 45.69], ["Company 1", 31.07]], "composition")
check("rate within groups (positive share per brand) not flagged",
      not any("add up" in i for i in P._consistency_issues(it("What is the share of positive aspect mentions per Brand Name?", "composition", ["Brand Name"]), _sp, SM)))
_sp = P.build_chart_spec(["brand_name", "post_share"], [["A", 49.0], ["B", 45.0], ["C", 31.0]], "composition")
check("share of the whole that does not add up is still flagged",
      any("add up" in i for i in P._consistency_issues(it("What is the share of posts per Brand Name?", "composition", ["Brand Name"]), _sp, SM)))

# 22/11 (H-C1): rate within each group computed over the grand total → flagged
_sp = P.build_chart_spec(["product_name", "late_share"], [["Car loan", 1.23], ["Business loan", 1.16], ["Mortgage", 1.04]], "composition")
_q = it("What is the share of late payments per Product Name?", "composition", ["Product Name"])
check("rate over the grand total → flagged",
      any("grand total" in i for i in P._consistency_issues(_q, _sp, SM,
          "SELECT p.product_name, 100*SUM(f.is_late)/(SELECT COUNT(*) FROM fact_loan_payment) FROM fact_loan_payment f JOIN dim_product p ON f.product_key=p.product_key GROUP BY p.product_name")))
check("rate over the group's own count → not flagged",
      not any("grand total" in i for i in P._consistency_issues(_q, _sp, SM,
          "SELECT p.product_name, 100*SUM(f.is_late)/COUNT(*) FROM fact_loan_payment f JOIN dim_product p ON f.product_key=p.product_key GROUP BY p.product_name")))

# 25/11: partial last month (data end on 21 June) is marked and not narrated as a low; monthly snapshots are not
from datetime import date
from dashboard.chart_spec import summarize_spec
P._END.clear()
P._END[(os.environ.get("DB_NAME", ""), "fact_customer_interaction")] = (date(2024, 7, 1), date(2026, 6, 21))
P._END[(os.environ.get("DB_NAME", ""), "fact_account_balance")] = (date(2024, 7, 1), date(2026, 6, 1))


class _F:
    def __init__(self, n): self.name = n


class _SMP:
    tables = {}
    def facts(self): return [_F("fact_customer_interaction"), _F("fact_account_balance")]


_sp = P.build_chart_spec(["year", "month", "n"], [[2026, m, v] for m, v in ((4, 240), (5, 273), (6, 183))], "trend")
P.mark_partial_period(_sp, "SELECT ... FROM fact_customer_interaction i JOIN dim_date d ON ...", _SMP())
check("partial last month marked", _sp.get("partial_period") == "2026-06" and "incomplete" in _sp.get("note", ""), _sp.get("note"))
check("partial month not the computed low", "lowest 2026-04" in summarize_spec(_sp), summarize_spec(_sp))
_sp = P.build_chart_spec(["year", "month", "avg_balance"], [[2026, m, v] for m, v in ((4, 21.0), (5, 21.9), (6, 22.5))], "trend")
P.mark_partial_period(_sp, "SELECT ... FROM fact_account_balance b JOIN dim_date d ON ...", _SMP())
check("monthly snapshot (dated on the 1st) not marked", "partial_period" not in _sp, _sp.get("note"))

# live 29/11: a trend of posts per month showed "(none), 2000-01, 2000-02, 2000-03" on data of 2026 (and the key
# findings said "January 2000"); T6 / D5: months without the year, in text order 1, 10, 11, 12, 2
SQL_I = "SELECT ... FROM fact_customer_interaction i JOIN dim_date d ON ..."
_bad = P.build_chart_spec(["brand", "year", "month", "n"], [["A", None, None, 104], ["A", 2000, 1, 58], ["A", 2000, 2, 40]], "trend")
fb = P.check_consistency(it("number of posts per brand per month", "trend"), _bad, _SMP(), SQL_I)
check("periods outside the data range (2000-01, (none)) -> feedback", fb and "not in the data" in fb and "2024-07" in fb, fb)
_ok = P.build_chart_spec(["year", "month", "n"], [[2025, m, 10 + m] for m in range(1, 7)], "trend")
check("periods inside the data range -> no period feedback",
      "not in the data" not in (P.check_consistency(it("n per month", "trend"), _ok, _SMP(), SQL_I) or ""))
_mo = P.build_chart_spec(["region", "month_number", "n"], [[r, m, 5] for r in ("Α", "Β") for m in range(1, 13)], "comparison")
fb = P.check_consistency(it("How did the number of complaints evolve month by month for each region?"), _mo, _SMP(), SQL_I)
check("months without year on an 'evolve month by month' question -> feedback", fb and "without the year" in fb, fb)
check("month numbers in numeric order (1, 2, ..., 12)", _mo["categories"][:4] == ["1", "2", "3", "4"], _mo["categories"])
check("months without year but no trend question (seasonality) -> no feedback",
      "without the year" not in (P.check_consistency(it("Which month has the most complaints on average?"), _mo, _SMP(), SQL_I) or ""))
_good = P.DashboardItem(question="q", purpose="trend", is_kpi=False, status="answered", spec=_ok)
_none = P.DashboardItem(question="q", purpose="trend", is_kpi=False, status="answered", spec=_bad,
                        grounding_passed=False)      # what the critic leaves when the retry does not fix the axis
_flag = P.DashboardItem(question="q", purpose="trend", is_kpi=False, status="answered", spec=_ok, grounding_passed=False)
check("header period: only real periods of verified charts", P.data_period([_none, _good]) == "2025-01 → 2025-06"
      and P.data_period([_flag]) is None, P.data_period([_none, _good]))

# D4 (30/11): monthly revenue as one line per month NAME
_mn = P.build_chart_spec(["year", "month", "month_name", "revenue"],
                         [[y, k + 1, m, 300.5 + k] for k, m in enumerate(("Ιανουάριος", "Μάιος", "Ιούλιος", "Αύγουστος"))
                          for y in (2024, 2025)], "trend")
check("series = month names -> feedback", "one series per month name" in (P.check_consistency(it("monthly revenue", "trend"), _mn, SM) or ""),
      [x["name"] for x in _mn.get("series", [])])
# D6 (29/11): "active relationships by region" = 100% in every region -> a sentence in the Notes, not a chart
_eq = P.DashboardItem(question="share of active relationships per Region", purpose="comparison", is_kpi=False,
                      status="answered", spec=P.build_chart_spec(["region", "active_share_pct"],
                                                                 [[r, 100.0] for r in ("A", "B", "C", "D")], "comparison"))
_var = P.DashboardItem(question="avg per Region", purpose="comparison", is_kpi=False, status="answered",
                       spec=P.build_chart_spec(["region", "avg_score"], [["A", 5.6], ["B", 5.4], ["C", 5.2]], "comparison"))
P.hide_uninformative([_eq, _var])
check("all-equal comparison -> not drawn, explained in the Notes",
      _eq.status == "empty" and "same value (100%)" in _eq.message and _var.status == "answered", (_eq.status, _eq.message))

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
