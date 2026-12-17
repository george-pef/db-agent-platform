"""
Dashboard pipeline — schema-agnostic, for any documented database.

  request ──> Semantic model (from the Project 1 documentation, deterministic)
          ──> Dashboard Planner (LLM, validated)      : KPIs + charts with a purpose
          ──> Q&A graph per item (qa/runner.ask)       : schema linking, refuse/clarify,
                                                         SQL candidates, join-trap lint,
                                                         refinement, selection
          ──> Chart spec (deterministic rules)        : type, series, formats
          ──> Narrator + Critic (LLM + grounding)     : title, grounded insight

Each item goes through the SAME LangGraph as Project 2 (not the agents one by
one, as the old orchestrator did), so out-of-scope items are refused
(unanswerable / NOT_ANSWERABLE) instead of inventing metrics. Items run in
parallel threads on an in-memory checkpointer (no growth of qa_checkpoints.db).
"""
import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional

from dashboard.chart_spec import _humanize, build_chart_spec, time_unit
from dashboard.scorecard import diversify, merge_scorecards
from dashboard.narrator import narrate, summarize_dashboard
from dashboard.planner import DashboardPlan, PlanItem, plan_dashboard
from dashboard.semantic_model import build_semantic_model

MAX_WORKERS = int(os.environ.get("DASHBOARD_WORKERS", "4"))
MIN_KPIS = 3

_graph = None
_models: Dict[int, object] = {}


def _qa_graph():
    """One in-memory Q&A graph for dashboard items (fresh thread per item in runner.ask)."""
    global _graph
    if _graph is None:
        from langgraph.checkpoint.memory import MemorySaver
        from qa.graph.qa_workflow import build_qa_graph
        _graph = build_qa_graph(checkpointer_override=MemorySaver())
    return _graph


def semantic_model_for(bundle):
    key = id(bundle)
    if key not in _models:
        _models[key] = build_semantic_model(bundle.doc, bundle.value_index.values_by_column(),
                                            bundle.table_stats or {})
    return _models[key]


@dataclass
class DashboardItem:
    question: str
    purpose: str
    is_kpi: bool
    status: str = "pending"           # answered | refused | clarify | empty | error
    sql: str = ""
    columns: List[str] = field(default_factory=list)
    rows: List[list] = field(default_factory=list)
    spec: Optional[Dict] = None
    title: str = ""
    insight: str = ""
    grounding_passed: bool = True
    grounding_issues: List[str] = field(default_factory=list)
    message: str = ""                 # refusal / clarification / error text
    rationale: str = ""

    @property
    def has_chart(self) -> bool:
        return self.status == "answered" and self.spec is not None and self.spec.get("type") != "table"


@dataclass
class DashboardResult:
    title: str
    kpis: List[DashboardItem]
    charts: List[DashboardItem]
    not_available: List[str]
    plan: Optional[DashboardPlan] = None
    summary: List[str] = field(default_factory=list)
    summary_grounded: bool = True
    period: Optional[str] = None        # e.g. "2024-07 → 2026-06", from the time axes of the charts
    layout: Optional[Dict] = None       # pages of the dashboard (dashboard/layout.py); chart = index in `charts`


def _clean(v):
    return float(v) if isinstance(v, Decimal) else v


_AVERAGE_Q = re.compile(r"\b(average|avg|mean)\b", re.I)
_SHARE_Q = re.compile(r"\b(share|percent|percentage|rate|ratio)\b|%", re.I)
# a share qualified by a condition ("share of POSITIVE mentions per brand", "late payment rate per segment") is a
# rate WITHIN each group and does not add up to 100 across groups (Phase 7: a correct chart was flagged)
# denominator = the whole table (a scalar sub-query without filter, or a window over everything)
_GRAND_TOTAL = re.compile(r"/\s*\(\s*SELECT\s+COUNT\s*\(\s*\*\s*\)\s+FROM\s+[\w`.]+\s*\)|"
                          r"\bSUM\s*\(\s*COUNT\s*\(\s*\*\s*\)\s*\)\s*OVER\s*\(\s*\)", re.I)
_RATE_Q = re.compile(r"\b(positive|negative|neutral|late|overdue|resolved|unresolved|converted|active|inactive|"
                     r"closed|open|cancelled|canceled|successful|failed|churned|returned|defaulted)\b"
                     # the semantic model's flag rates: "share of contacts where Conversion Status = 1" (30/11)
                     r"|\bwhere\s+'|\bwhere\s+[\w ]+?\s*=\s*1\b|\brate\b", re.I)


def _spec_values(spec: Dict) -> List[float]:
    if spec.get("type") == "kpi":
        return [spec.get("value")]
    if spec.get("type") == "heatmap":
        return [p[2] for p in spec["series"][0]["values"] if p[2] is not None]
    return [v for srs in spec.get("series", []) for v in srs.get("values", []) if isinstance(v, (int, float))]


def _spec_labels(spec: Dict) -> set:
    labels = set(spec.get("categories", [])) | set(spec.get("y_categories", []))
    labels |= {srs.get("name") for srs in spec.get("series", [])}
    if spec.get("context"):
        labels |= set(str(spec["context"]).split(" · "))
    return {str(l).strip().lower() for l in labels if l is not None}


def join_hint(sm, dim_table: str, sql: str = "") -> str:
    """
    Documented many->one path from a fact table used in the SQL to the dimension table,
    e.g. 'fact_customer_interaction.channel_key = dim_channel.channel_key' (BFS over relationships).
    """
    if sm is None:
        return ""
    used = {t for t in sm.tables if re.search(rf"\b{re.escape(t)}\b", sql or "", re.I)}
    starts = [t for t in used if sm.tables[t].kind == "fact"] or [f.name for f in sm.facts()]
    edges = {}
    for r in sm.relationships:
        edges.setdefault(r.source_table, []).append(r)
    best = None
    for start in starts:
        queue, seen = [(start, [])], {start}
        while queue:
            cur, path = queue.pop(0)
            if cur == dim_table:
                if best is None or len(path) < len(best):
                    best = path
                break
            for r in edges.get(cur, []):
                if r.target_table not in seen:
                    seen.add(r.target_table)
                    queue.append((r.target_table, path + [r]))
    if not best:
        return ""
    return " and ".join(f"{r.source_table}.{r.source_column} = {r.target_table}.{r.target_column}" for r in best)


def check_consistency(item: PlanItem, spec: Dict, sm=None, sql: str = "") -> Optional[str]:
    """
    Deterministic critic: does the RESULT answer the PLANNED question?
    Returns ALL problems found, joined, for one retry — or None. Returning only the
    first one let the retry fix one problem and keep another (25/10: shares fixed,
    wrong channel field kept). External, checkable signals only — Huang et al. 2024:
    self-correction without such signals does not help.
    """
    issues = _consistency_issues(item, spec, sm, sql)
    return " ALSO: ".join(issues) if issues else None


def _consistency_issues(item: PlanItem, spec: Dict, sm=None, sql: str = "") -> List[str]:
    issues: List[str] = []
    if item.purpose == "trend" and spec.get("type") == "kpi":
        issues.append(("The question asks for a trend over time, but the result is a single number. Group by year "
                "and month (e.g. DATE_FORMAT(<date>, '%Y-%m')) and order chronologically."))
    if spec.get("x_label") == "Period":
        from datetime import date as _date
        years = [int(m.group(1)) for c in spec.get("categories", []) for m in [re.match(r"(\d{4})", str(c))] if m]
        if years and (min(years) < 1900 or max(years) > _date.today().year + 1):
            issues.append((f"The time axis contains impossible years ({min(years)}–{max(years)}): the date was converted "
                    "wrongly. Integer date keys like 20240701 must be used through the date dimension (its year "
                    "and month columns) or STR_TO_DATE(date_key, '%Y%m%d'); never add or format them as numbers."))
    if spec.get("x_label") == "Period" and sm is not None and sql:
        # live 29/11: "(none), 2000-01, 2000-02" on data of 2026 (YEAR() of a small integer), also in the key findings
        rng = data_range_of(sql, sm)
        if rng:
            lo, hi = rng[0].strftime("%Y-%m"), rng[1].strftime("%Y-%m")
            bad = [str(c) for c in spec.get("categories", [])
                   if not re.fullmatch(r"\d{4}(-\d{2})?", str(c))
                   or (len(str(c)) == 7 and not lo <= str(c) <= hi)
                   or (len(str(c)) == 4 and not lo[:4] <= str(c) <= hi[:4])]
            if bad:
                issues.append((f"The time axis contains periods that are not in the data ({', '.join(bad[:3])}); the "
                               f"data run from {lo} to {hi}. The date was converted wrongly: use the year and month "
                               "columns of the date dimension, or YEAR()/MONTH() of the real date column, and never "
                               "apply date functions to keys, counts or month numbers."))
    if len(spec.get("series") or []) >= 3 and _month_only([sr.get("name") for sr in spec["series"]]):
        # D4 (30/11): "monthly revenue" drawn as one line per month NAME (Αύγουστος, Ιανουάριος, ...)
        issues.append(("The result has one series per month name, so months became separate lines. Put the time on "
                       "ONE axis: group by year and month (DATE_FORMAT(<date>, '%Y-%m')) and order chronologically."))
    trend_q = item.purpose == "trend" or any(w in item.question.lower() for w in _TREND_WORDS)
    if trend_q and spec.get("type") != "kpi" and _month_only(spec.get("categories", [])):
        issues.append(("The question asks how something evolved over time, but the time axis has months without the "
                       "year, so the same month of different years is added together. Group by year AND month "
                       "(e.g. DATE_FORMAT(<date>, '%Y-%m') or the year and month columns) and order chronologically."))
    cats = spec.get("categories", [])
    if spec.get("type") != "kpi" and len(cats) != len(set(cats)):
        dup = next(c for c in cats if cats.count(c) > 1)
        issues.append((f"The same category appears several times ('{dup}'), so the query grouped by something finer "
                       "than the question asked (e.g. an extra id or name in GROUP BY). Group ONLY by the requested "
                       "field, so that each category appears once."))
    vals = [v for v in _spec_values(spec) if isinstance(v, (int, float))]
    if spec.get("type") != "kpi" and len(vals) >= 3 and all(v == 0 for v in vals):
        issues.append(("Every value of the result is 0, which is almost certainly a wrong filter or join (the "
                "measure is not empty in the data). Remove filters the question did not ask for and join "
                "only the tables needed."))
    if spec.get("x_label") == "Period" and len(spec.get("categories", [])) >= 3:
        flat = [srs for srs in spec.get("series", [])
                if len({v for v in srs.get("values", []) if v is not None}) == 1
                and sum(v is not None for v in srs.get("values", [])) >= 3]
        if flat and len(flat) == len(spec.get("series", [])):
            issues.append(("Every series has exactly the same value in every period, so the measure was not computed "
                    "per period (it is probably a whole-period value repeated on each month). Compute the "
                    "measure inside the GROUP BY of the period."))
    if (item.purpose == "composition" and _SHARE_Q.search(item.question) and spec.get("type") != "kpi"
            and not _RATE_Q.search(item.question)
            and len(spec.get("series", [])) == 1 and len(vals) >= 2):
        total = sum(vals)
        if not (95 <= total <= 105 or 0.95 <= total <= 1.05):
            issues.append((f"The question asks for shares of a whole, but the shares add up to {total:,.1f} instead of "
                    "100. Divide each group's count by the TOTAL over all groups (one denominator), e.g. "
                    "100 * COUNT(*) / SUM(COUNT(*)) OVER ()."))
    if (_SHARE_Q.search(item.question) and _RATE_Q.search(item.question) and item.dimensions
            and _GRAND_TOTAL.search(sql or "")):
        # Phase 7 (H-C1): "late payment share per product" divided by ALL payments (1.0-1.2% each, summing to
        # the overall 7.9%) instead of each product's own payments (7.4-8.7%)
        issues.append(("The question asks for a rate WITHIN each group, but the query divides by the grand total of "
                       "the whole table, so the values only add up to the overall rate. Divide by each group's own "
                       "count: 100 * SUM(CASE WHEN <condition> THEN 1 ELSE 0 END) / COUNT(*) with the GROUP BY."))
    if _SHARE_Q.search(item.question) and vals and max(abs(v) for v in vals) > 100.0001:
        issues.append(("The question asks for a share/percentage, but the result contains values above 100 "
                f"(e.g. {max(vals, key=abs):,.2f}), so it measured an amount or a count instead. Compute "
                "100 * (number of matching rows) / (number of all rows) for each group."))
    if (item.purpose == "trend" and spec.get("type") != "kpi" and spec.get("x_label") != "Period"
            and not _month_only(spec.get("categories", []))):
        issues.append(("The question asks for a trend over time, but the result has no time axis. Group by year "
                "and month (e.g. DATE_FORMAT(<date>, '%Y-%m')) and order chronologically."))
    if sm is not None and spec.get("type") != "kpi":
        labels = _spec_labels(spec)
        for d in item.dimensions:
            found = sm.attribute(d)
            if not found or not found[0].values:
                continue
            col, table = found
            values = {str(v).strip().lower() for v in col.values}
            q = item.question.lower()
            if any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", q) for v in values if len(v) >= 3):
                continue                 # the attribute is used as a FILTER ('Pricing' and 'Quality'), not a breakdown
            if not labels & values:
                path = join_hint(sm, table.name, sql)
                issues.append((f"The question asks for a breakdown per {col.label} (a field of {table.entity}, values "
                        f"like {', '.join(map(str, col.values[:4]))}), but the result is grouped by something "
                        f"else (another field with a similar name?). Group by {col.table}.{col.column} and "
                        f"show its values." + (f" Join it with: {path}." if path else "")))
                break
    return issues


def _hint(item: PlanItem, sm) -> str:
    """Where the planned attributes live — helps schema linking find multi-hop paths."""
    if sm is None:
        return ""
    parts = []
    for d in item.dimensions:
        found = sm.attribute(d)
        if found:
            parts.append(f"{found[0].label} is a field of {found[1].entity}")
    return "; ".join(parts)


# Result cache: the same question on the same documentation and database within CACHE_TTL seconds is not run
# again (a follow-up such as "show the second chart as a line chart" repeats the question of that chart, and
# a dashboard is often re-run after a small change). Answers only; refusals and errors are not cached.
CACHE_TTL = 15 * 60
_cache: Dict[tuple, tuple] = {}


def _cache_key(question: str, doc_path: str) -> tuple:
    try:
        stamp = os.path.getmtime(doc_path)          # a regenerated documentation invalidates the cache
    except OSError:
        stamp = 0
    return (os.environ.get("DB_NAME", ""), doc_path, stamp, re.sub(r"\s+", " ", question.strip().lower()))


# ------------------------------------------------------------------ partial last period (25/11)
_END: Dict[tuple, Optional[object]] = {}


def _to_date(v):
    from datetime import date, datetime
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    m = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})", str(v or "").strip())
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def fact_date_range(table: str, sm) -> Optional[tuple]:
    """(earliest, latest) date in a fact table over its time columns, cached per database."""
    key = (os.environ.get("DB_NAME", ""), table.lower())
    if key not in _END:
        lo = hi = None
        t = sm.tables.get(table) if sm else None
        try:
            from core.database import get_db_engine
            from sqlalchemy import text
            with get_db_engine().connect() as conn:
                for c in (t.by_role("time") if t else []):
                    a, b = conn.execute(text(f"SELECT MIN(`{c.column}`), MAX(`{c.column}`) FROM `{t.name}` "
                                             f"WHERE `{c.column}` IS NOT NULL AND `{c.column}` <> 0")).one()
                    a, b = _to_date(a), _to_date(b)
                    if a and (lo is None or a < lo):
                        lo = a
                    if b and (hi is None or b > hi):
                        hi = b
        except Exception as e:
            print(f"    [period] dates of {table} not available: {e}")
        _END[key] = (lo, hi) if lo and hi else None
    return _END[key]


def fact_end_date(table: str, sm) -> Optional[object]:
    """Latest date in a fact table (over its time columns), cached per database."""
    r = fact_date_range(table, sm)
    return r[1] if r else None


def data_range_of(sql: str, sm) -> Optional[tuple]:
    """Date range of the facts a query reads (None when it reads no fact)."""
    if not sm or not sql:
        return None
    ranges = [r for r in (fact_date_range(t.name, sm) for t in sm.facts()
                          if re.search(rf"\b{re.escape(t.name)}\b", sql, re.I)) if r]
    return (min(r[0] for r in ranges), max(r[1] for r in ranges)) if ranges else None


_MONTHS = {m.lower() for m in ("January February March April May June July August September October November "
                               "December Jan Feb Mar Apr Jun Jul Aug Sep Sept Oct Nov Dec Ιανουάριος Φεβρουάριος "
                               "Μάρτιος Απρίλιος Μάιος Ιούνιος Ιούλιος Αύγουστος Σεπτέμβριος Οκτώβριος Νοέμβριος "
                               "Δεκέμβριος").split()}


def _month_only(cats) -> bool:
    """1..12 or month names without a year: the same month of different years is merged."""
    cs = [str(c).strip().lower() for c in cats]
    return len(cs) >= 3 and (all(re.fullmatch(r"(0?[1-9]|1[0-2])", c) for c in cs) or all(c in _MONTHS for c in cs))


def mark_partial_period(spec: Dict, sql: str, sm) -> None:
    """
    A monthly trend whose last month is incomplete (the data end on 21 June) gets a note, and that month is
    not treated as a low by the narrator (Phase 7, H-C4: "dropped to its lowest in June 2026").
    """
    if not spec or spec.get("x_label") != "Period" or not spec.get("categories") or not sm:
        return
    last = str(spec["categories"][-1])
    if not re.fullmatch(r"\d{4}-\d{2}", last):
        return
    import calendar
    facts = [t.name for t in sm.facts() if re.search(rf"\b{re.escape(t.name)}\b", sql or "", re.I)]
    ends = [d for d in (fact_end_date(f, sm) for f in facts) if d]
    if not ends:
        return
    end = max(ends)
    # day 1 = a monthly snapshot dated at the start of the month (balances, instalments): a complete period
    if end.strftime("%Y-%m") == last and 1 < end.day < calendar.monthrange(end.year, end.month)[1]:
        spec["partial_period"] = last
        spec["note"] = f"The last period ({last}) is incomplete: the data end on {end.strftime('%d %b %Y')}."


def _ask(question: str, request: str, item: PlanItem, doc_path: str) -> dict:
    import time
    key = _cache_key(question, doc_path)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        print(f"    [cache] reused the result of: {question[:70]}")
        return hit[1]
    res = _ask_uncached(question, request, item, doc_path)
    if res.get("status") == "answered":
        _cache[key] = (time.time(), res)
    return res


def _ask_uncached(question: str, request: str, item: PlanItem, doc_path: str) -> dict:
    from qa.runner import ask

    def auto_clarify(cq: str) -> str:
        # A dashboard cannot stop and wait: answer the clarification with the plan's intent.
        return (f"Use the most standard business interpretation. This is one element of a dashboard "
                f"about: {request}. Purpose of this element: {item.rationale}")
    return ask(_qa_graph(), question, doc_path, on_clarify=auto_clarify)


def run_item(item: PlanItem, request: str, doc_path: str, explicit_type: Optional[str] = None,
             sm=None, note: str = "") -> DashboardItem:
    out = DashboardItem(question=item.question, purpose=item.purpose, is_kpi=item.purpose == "kpi",
                        rationale=item.rationale)
    question = item.question
    if not out.is_kpi and item.dimensions and _AVERAGE_Q.search(item.question):
        # an average must carry its sample size: a cell built on 1 row is not a finding
        question += "\n(Also return COUNT(*) AS n_rows for each group.)"
    if note:                            # feedback of a check across items (breakdown_mismatches): Q&A only
        question += f"\n(Note: {note})"
    base_question = question
    first_answer = None                 # (columns, rows, spec, sql) of attempt 1, if it produced data
    for attempt in range(2):
        try:
            res = _ask(question, request, item, doc_path)
        except Exception as e:
            out.status, out.message = "error", f"{type(e).__name__}: {e}"
            return out
        out.sql = res.get("sql") or ""
        final = res.get("final")
        result = getattr(final, "result", None)
        feedback = None
        if res["status"] == "refused":
            out.status, out.message = "refused", res.get("answer") or "Not answerable from this database."
            hint = _hint(item, sm)
            feedback = (f"{hint}. Join through the documented relationships to reach it." if hint else None)
        elif res["status"] == "clarify":
            out.status, out.message = "clarify", res.get("clarifying_question") or ""
        elif res["status"] != "answered" or result is None or not result.success:
            out.status, out.message = "error", (getattr(result, "error", None) or "No answer produced.")
        elif not result.rows:
            out.status, out.message = "empty", "The query returned no rows."
        else:
            out.columns = list(result.columns)
            out.rows = [[_clean(v) for v in r] for r in result.rows]
            out.spec = build_chart_spec(out.columns, out.rows, "kpi" if out.is_kpi else item.purpose, explicit_type)
            if out.spec.get("type") == "kpi" and out.spec.get("value_format") != "percent":
                lbl = next((c for c in out.columns if _humanize(c) == out.spec.get("label")), "")
                unit = time_unit(item.question, lbl)
                if unit:
                    out.spec["unit"] = unit
            out.status, out.message = "answered", ""
            feedback = check_consistency(item, out.spec, sm, out.sql)
            if feedback and attempt == 0:
                print(f"    [critic] result does not match the question: {feedback[:100]}")
                first_answer = (out.columns, out.rows, out.spec, out.sql)
        if not feedback or attempt == 1:
            break
        question = f"{base_question}\n(Note: {feedback})"
    if out.status != "answered" and first_answer is not None:
        # the retry failed: show the first result (flagged by the consistency check) rather than nothing
        out.columns, out.rows, out.spec, out.sql = first_answer
        out.status, out.message = "answered", ""
    if (out.status == "answered" and item.purpose == "trend" and out.spec
            and any("no time axis" in i for i in _consistency_issues(item, out.spec, sm, out.sql))):
        # a "trend" that still has no time axis after the retry (e.g. grouped by holiday name) is a wrong chart,
        # not a small-data case: it goes to the dashboard notes instead of being drawn
        out.status = "empty"
        out.message = "could not be shown as a trend: the result has no time axis"
        out.spec = None
        return out
    impossible = [i for i in (_consistency_issues(item, out.spec, sm, out.sql) if out.status == "answered" and out.spec
                              else []) if any(k in i for k in _IMPOSSIBLE)]
    if impossible:
        # impossible values that the retry did not fix (07/12, held-out 2 rerun: 'active share' 112.64% drawn with a
        # ⚠ and narrated) are a wrong computation, not a small-data case: notes instead of a chart
        out.status = "empty"
        out.message = "could not be computed correctly: " + next(v for k, v in _IMPOSSIBLE.items() if k in impossible[0])
        out.spec = None
        return out
    if out.status == "answered":
        mark_partial_period(out.spec, out.sql, sm)
        n, ok, issues = narrate(request, item.question, item.purpose, out.spec, out.columns, out.rows)
        out.title, out.insight, out.grounding_passed, out.grounding_issues = n.title, n.insight, ok, issues
        mismatch = check_consistency(item, out.spec, sm, out.sql)
        if mismatch:
            out.grounding_passed = False
            out.grounding_issues = out.grounding_issues + [f"consistency: {mismatch}"]
    return out


_IMPOSSIBLE = {"contains values above 100": "a share came out above 100%",
               "contains impossible years": "the time axis had impossible years"}
_PER = re.compile(r"\s+(?:per|by|for each|across)\s+", re.I)


def _qnorm(q: str) -> str:
    return re.sub(r"[\s?.!]+$", "", (q or "").split("\n")[0].strip()).lower()


def _within_groups(value: float, group_values: List[float]) -> bool:
    lo, hi = min(group_values), max(group_values)
    tol = 0.01 * max(abs(lo), abs(hi), 1e-9)
    # the same measure may come as a ratio in one query and as a percentage in the other
    return any(lo - tol <= value * f <= hi + tol for f in (1, 100, 0.01))


def breakdown_mismatches(kpis: List[DashboardItem], charts: List[DashboardItem]) -> List[tuple]:
    """
    Check across items (07/12, held-out 2: overdue share 21.77% overall, 3.8%-5.4% per law firm from an inverted
    ratio): an overall average or share is a weighted mean of its group values, so it lies between their minimum and
    maximum. A chart whose question is a KPI's question + 'per <attribute>' and whose values do not contain the KPI's
    value computes the measure differently. Returns (index in charts, feedback) pairs.
    """
    out = []
    for k in kpis:
        if k.status != "answered" or not k.spec or k.spec.get("type") != "kpi":
            continue
        v, kq = k.spec.get("value"), _qnorm(k.question)
        if not isinstance(v, (int, float)) or not (_AVERAGE_Q.search(kq) or _SHARE_Q.search(kq)):
            continue
        for i, c in enumerate(charts):
            if c.status != "answered" or not c.spec or c.spec.get("type") in ("kpi", "table"):
                continue
            cq = _qnorm(c.question)
            if not (cq.startswith(kq) and _PER.match(cq[len(kq):])):
                continue
            vals = [x for x in _spec_values(c.spec) if isinstance(x, (int, float))]
            if len(vals) < 2 or _within_groups(v, vals):
                continue
            out.append((i, f"the overall value of this measure is {round(v, 4)} ('{k.question.strip()}'), but the "
                           f"values per group range from {round(min(vals), 4)} to {round(max(vals), 4)}. An overall "
                           f"average or share always lies between its group values, so the per-group formula is "
                           f"wrong (e.g. an inverted ratio or another denominator). Compute it exactly like the "
                           f"overall value, grouped by the requested attribute."))
    return out


def recheck_breakdowns(kpis: List[DashboardItem], charts: List[DashboardItem], items: List[PlanItem],
                       request: str, doc_path: str, sm=None, runner=None) -> List[DashboardItem]:
    """One retry per mismatched chart (items[i] planned charts[i]); a chart still inconsistent is flagged (⚠)."""
    charts = list(charts)
    for i, msg in breakdown_mismatches(kpis, charts):
        print(f"    [critic] breakdown does not match its total: {charts[i].question[:70]}")
        again = (runner or run_item)(items[i], request, doc_path, sm=sm, note=msg)
        if again.status == "answered" and again.spec and not breakdown_mismatches(kpis, [again]):
            charts[i] = again
        else:
            charts[i].grounding_passed = False
            charts[i].grounding_issues = charts[i].grounding_issues + [f"consistency: {msg}"]
    return charts


_COVERAGE_CLAIM = re.compile(r"\b(?:does|do|did)\s*n[o']t\s+(?:extend|cover|reach|include|go)\b|\bnot\s+(?:extend|cover)\w*"
                             r"|\bno data\b|\boutside (?:of )?the data|\bbeyond the data|\bmay not (?:be )?(?:available|exist)"
                             r"|\bdata (?:is |are )?(?:only )?(?:up to|until)\b", re.I)
# a note about the language model itself, not about the database (07/12, held-out 2 rerun: 'Data for 2025 may not be
# available as the training data is up to October 2023')
_MODEL_CLAIM = re.compile(r"\btraining data\b|\bknowledge cut-?off\b|\bmy (?:knowledge|data)\b", re.I)
_YEAR = re.compile(r"\b(19[5-9]\d|20\d\d)\b")


def drop_contradicted_notes(notes: List[str], ranges: List[tuple]) -> List[str]:
    """
    A 'not available' note claiming that the data do not cover a year the facts do cover is dropped (07/12, held-out
    2: 'Transactions specifically in 2025 cannot be filtered if the data does not extend to 2025' on transactions of
    2024-07..2026-06, under charts of 2025). Notes about missing measures or attributes are never touched.
    """
    kept = []
    for n in notes or []:
        if _MODEL_CLAIM.search(n):
            print(f"  [dashboard] note about the language model dropped: {n[:80]}")
            continue
        years = {int(y) for y in _YEAR.findall(n)}
        if (years and _COVERAGE_CLAIM.search(n)
                and all(any(lo.year <= y <= hi.year for lo, hi in ranges) for y in years)):
            print(f"  [dashboard] note contradicted by the data dropped: {n[:80]}")
            continue
        kept.append(n)
    return kept


def _run_all(items: List[PlanItem], request: str, doc_path: str, explicit_type=None, sm=None) -> List[DashboardItem]:
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = [pool.submit(run_item, it, request, doc_path, explicit_type, sm) for it in items]
        return [f.result() for f in futures]


def run_dashboard(request: str, intent, bundle, doc_path: str) -> DashboardResult:
    sm = semantic_model_for(bundle)
    plan = plan_dashboard(request, getattr(intent, "focus", "") or request, sm,
                          n_charts=getattr(intent, "n_charts", 5) or 5,
                          entity_filters=getattr(intent, "entity_filters", None))
    done = _run_all(plan.kpis + plan.charts, request, doc_path, sm=sm)
    kpis = done[:len(plan.kpis)]
    charts = recheck_breakdowns(kpis, done[len(plan.kpis):], plan.charts, request, doc_path, sm)
    # a "KPI" that returned several rows is shown as a chart; a chart with one number as a KPI
    moved_to_charts = [k for k in kpis if k.status == "answered" and k.spec and k.spec["type"] != "kpi"]
    moved_to_kpis = [c for c in charts if c.status == "answered" and c.spec and c.spec["type"] == "kpi"
                     and c.purpose != "trend"]
    kpis = [k for k in kpis if k not in moved_to_charts] + moved_to_kpis
    charts = [c for c in charts if c not in moved_to_kpis] + moved_to_charts
    hide_uninformative(charts)
    charts = top_up_charts(charts, plan, request, getattr(intent, "focus", "") or request, sm, doc_path)
    kpis = kpis + derived_kpis(charts, MIN_KPIS - sum(k.status == "answered" for k in kpis))
    apply_highlight(kpis + charts, getattr(intent, "entity_filters", None) or [])
    charts = diversify(merge_scorecards(charts, DashboardItem))
    try:
        summary, grounded = summarize_dashboard(request, kpis + charts)
    except Exception as e:
        print(f"  [dashboard] summary skipped: {e}")
        summary, grounded = [], True
    print(f"  [dashboard] {sum(k.status == 'answered' for k in kpis)}/{len(kpis)} KPIs, "
          f"{sum(c.has_chart for c in charts)}/{len(charts)} charts ready")
    ranges = [r for r in (fact_date_range(t.name, sm) for t in sm.facts()) if r] if plan.not_available else []
    return DashboardResult(title=plan.title, kpis=kpis, charts=charts,
                           not_available=drop_contradicted_notes(plan.not_available, ranges), plan=plan,
                           summary=summary, summary_grounded=grounded, period=data_period(charts),
                           layout=dashboard_layout(request, plan.title, charts, bool(summary)))


def top_up_charts(charts: List[DashboardItem], plan, request: str, focus: str, sm, doc_path: str,
                  planner=None, runner=None) -> List[DashboardItem]:
    """
    Reflection round (07/12): when fewer than MIN_VISIBLE charts are ready (items refused, empty or uninformative,
    or the planner was frugal), the planner is asked once for complementary charts, which run through the same
    question pipeline and critic. No round when the dashboard is already full.
    """
    from dashboard.planner import plan_complement
    from dashboard.scorecard import MIN_VISIBLE
    need = MIN_VISIBLE - sum(1 for c in charts if c.has_chart)
    if need <= 0:
        return charts
    try:
        extra = (planner or plan_complement)(request, focus, sm, plan.kpis + plan.charts, need)
    except Exception as e:
        print(f"  [dashboard] complement skipped: {e}")
        return charts
    if not extra:
        return charts
    print(f"  [dashboard] only {MIN_VISIBLE - need} chart(s) ready: {len(extra)} complementary chart(s) planned")
    done = (runner or (lambda items: _run_all(items, request, doc_path, sm=sm)))(extra)
    new = [d for d in done if d.status == "answered" and d.spec and d.spec.get("type") != "kpi"]
    hide_uninformative(new)
    plan.charts += extra
    return charts + new


def dashboard_layout(request: str, title: str, charts: List[DashboardItem], has_findings: bool,
                     llm=None) -> Optional[Dict]:
    """The layout agent arranges the charts that are shown; ids are mapped back to positions in `charts`."""
    from dashboard.layout import plan_layout
    shown = [i for i, c in enumerate(charts) if c.has_chart]
    if not shown:
        return None
    layout = plan_layout(request, title, [charts[i] for i in shown], has_findings, llm=llm)
    for p in layout["pages"]:
        for x in p["items"]:
            if "chart" in x:
                x["chart"] = shown[x["chart"]]
    return layout


def hide_uninformative(charts: List[DashboardItem]) -> None:
    """
    A comparison in which every category has the same value (D6, 29/11: 'active relationships by region' = 100% in
    all 11 regions) says one thing; the chart is replaced by that sentence in the Notes.
    """
    for c in charts:
        sp = c.spec or {}
        if not c.has_chart or sp.get("x_label") == "Period" or len(sp.get("series") or []) != 1 \
                or sp.get("type") in ("heatmap", "scorecard", "scatter"):
            continue
        vals = sp["series"][0].get("values") or []
        if len(vals) >= 3 and None not in vals and len({round(float(v), 6) for v in vals}) == 1:
            v = float(vals[0])
            shown = f"{v:g}%" if sp.get("value_format") == "percent" and v > 1 else f"{v:,.4g}"
            c.status = "empty"
            c.message = (f"every {sp.get('x_label') or 'category'} has the same value ({shown}), so the chart "
                         f"would show nothing")


def derived_kpis(charts: List[DashboardItem], need: int) -> List[DashboardItem]:
    """
    Tops up the KPI strip from verified single-series charts ('Highest Average Likes: Company 5
    Essences'). No LLM and no new query: the value is already in a checked result.
    """
    out, titles = [], set()
    for c in charts:
        if len(out) >= need:
            break
        sp = c.spec or {}
        if (not c.has_chart or c.grounding_passed is False or sp.get("x_label") == "Period"
                or sp.get("type") not in ("bar", "bar_vertical", "lollipop", "doughnut")
                or len(sp.get("series", [])) != 1):
            continue
        pairs = [(k, v) for k, v in zip(sp["categories"], sp["series"][0]["values"]) if isinstance(v, (int, float))]
        if len(pairs) < 2:
            continue
        cat, val = max(pairs, key=lambda x: x[1])
        name = sp["series"][0]["name"]
        # 07/12: "Top <dimension> by <measure>" with the winner below ("Top Brand name: 76%" read as a brand count).
        # The measure comes from the chart title the narrator wrote ("Total Legal Cost by Action"), not the SQL alias.
        dim = re.sub(r"\s+(name|code|label)$", "", sp.get("x_label") or "", flags=re.I).strip()
        measure = re.split(r"\s+(?:by|per)\s+", c.title or "", maxsplit=1)[0].strip()
        if dim and measure and measure != (c.title or "").strip():
            title = f"Top {dim} by {measure}"
        else:
            title = "Highest " + (name if name[:2].isupper() else name[:1].lower() + name[1:])
        if title in titles:                                  # 30/11: two identical KPI titles
            title = f"{title} ({sp.get('x_label') or 'category'})"
        titles.add(title)
        out.append(DashboardItem(
            question=c.question, purpose="kpi", is_kpi=True, status="answered", sql=c.sql,
            columns=c.columns, rows=c.rows, title=title,
            spec={"type": "kpi", "value": val, "label": name, "context": cat,
                  "value_format": sp.get("value_format", "decimal"), "categories": [], "series": []}))
    return out


def apply_highlight(items: List[DashboardItem], entities: List[str]) -> None:
    """Marks the categories the request is about (e.g. Company 1) so the UI can emphasise them."""
    want = {str(e).strip().lower() for e in entities if str(e).strip()}
    if not want:
        return
    for it in items:
        sp = it.spec
        if not sp:
            continue
        labels = list(sp.get("categories", [])) + [s.get("name") for s in sp.get("series", [])]
        hits = sorted({l for l in labels if l and str(l).strip().lower() in want})
        if hits:
            sp["highlight"] = hits


def data_period(items: List[DashboardItem]) -> Optional[str]:
    """Header chip: only real periods (YYYY or YYYY-MM) of verified charts — never '(none)' or month numbers."""
    periods = sorted(str(c) for it in items
                     if it.spec and it.spec.get("x_label") == "Period" and it.grounding_passed
                     for c in it.spec.get("categories", []) if re.fullmatch(r"\d{4}(-\d{2})?", str(c)))
    return f"{periods[0]} → {periods[-1]}" if periods else None


_TREND_WORDS = ("over time", "trend", "per month", "monthly", "per week", "weekly", "per day", "daily",
                "per year", "yearly", "per quarter", "evolution", "evolved", "evolve", "changed",
                "month by month", "each month", "by month", "year by year")


def run_single_chart(question: str, bundle, doc_path: str, explicit_type: Optional[str] = None) -> DashboardItem:
    ql = question.lower()
    purpose = "trend" if any(w in ql for w in _TREND_WORDS) else (
        "composition" if any(w in ql for w in ("share", "breakdown", "distribution", "pie", "doughnut")) else "comparison")
    item = PlanItem(question=question, purpose=purpose, measure="", dimensions=[], time_grain=None,
                    rationale="The user's chart request.")
    return run_item(item, question, doc_path, explicit_type, semantic_model_for(bundle))
