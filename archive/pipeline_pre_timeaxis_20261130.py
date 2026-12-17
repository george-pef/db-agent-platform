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

from dashboard.chart_spec import build_chart_spec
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
                     r"closed|open|cancelled|canceled|successful|failed|churned|returned|defaulted)\b", re.I)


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
    if item.purpose == "trend" and spec.get("type") != "kpi" and spec.get("x_label") != "Period":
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


def fact_end_date(table: str, sm) -> Optional[object]:
    """Latest date in a fact table (over its time columns), cached per database."""
    key = (os.environ.get("DB_NAME", ""), table.lower())
    if key not in _END:
        best = None
        t = sm.tables.get(table) if sm else None
        try:
            from core.database import get_db_engine
            from sqlalchemy import text
            with get_db_engine().connect() as conn:
                for c in (t.by_role("time") if t else []):
                    d = _to_date(conn.execute(text(f"SELECT MAX(`{c.column}`) FROM `{t.name}`")).scalar())
                    if d and (best is None or d > best):
                        best = d
        except Exception as e:
            print(f"    [period] end date of {table} not available: {e}")
        _END[key] = best
    return _END[key]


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
             sm=None) -> DashboardItem:
    out = DashboardItem(question=item.question, purpose=item.purpose, is_kpi=item.purpose == "kpi",
                        rationale=item.rationale)
    question = item.question
    if not out.is_kpi and item.dimensions and _AVERAGE_Q.search(item.question):
        # an average must carry its sample size: a cell built on 1 row is not a finding
        question += "\n(Also return COUNT(*) AS n_rows for each group.)"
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
    if out.status == "answered":
        mark_partial_period(out.spec, out.sql, sm)
        n, ok, issues = narrate(request, item.question, item.purpose, out.spec, out.columns, out.rows)
        out.title, out.insight, out.grounding_passed, out.grounding_issues = n.title, n.insight, ok, issues
        mismatch = check_consistency(item, out.spec, sm, out.sql)
        if mismatch:
            out.grounding_passed = False
            out.grounding_issues = out.grounding_issues + [f"consistency: {mismatch}"]
    return out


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
    charts = done[len(plan.kpis):]
    # a "KPI" that returned several rows is shown as a chart; a chart with one number as a KPI
    moved_to_charts = [k for k in kpis if k.status == "answered" and k.spec and k.spec["type"] != "kpi"]
    moved_to_kpis = [c for c in charts if c.status == "answered" and c.spec and c.spec["type"] == "kpi"
                     and c.purpose != "trend"]
    kpis = [k for k in kpis if k not in moved_to_charts] + moved_to_kpis
    charts = [c for c in charts if c not in moved_to_kpis] + moved_to_charts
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
    return DashboardResult(title=plan.title, kpis=kpis, charts=charts,
                           not_available=plan.not_available, plan=plan,
                           summary=summary, summary_grounded=grounded, period=data_period(charts),
                           layout=dashboard_layout(request, plan.title, charts, bool(summary)))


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


def derived_kpis(charts: List[DashboardItem], need: int) -> List[DashboardItem]:
    """
    Tops up the KPI strip from verified single-series charts ('Highest Average Likes: Company 5
    Essences'). No LLM and no new query: the value is already in a checked result.
    """
    out = []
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
        out.append(DashboardItem(
            question=c.question, purpose="kpi", is_kpi=True, status="answered", sql=c.sql,
            columns=c.columns, rows=c.rows, title=f"Highest {name}",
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
    periods = sorted(c for it in items if it.spec and it.spec.get("x_label") == "Period"
                     for c in it.spec.get("categories", []))
    return f"{periods[0]} → {periods[-1]}" if periods else None


_TREND_WORDS = ("over time", "trend", "per month", "monthly", "per week", "weekly", "per day", "daily",
                "per year", "yearly", "per quarter", "evolution", "evolved", "changed")


def run_single_chart(question: str, bundle, doc_path: str, explicit_type: Optional[str] = None) -> DashboardItem:
    ql = question.lower()
    purpose = "trend" if any(w in ql for w in _TREND_WORDS) else (
        "composition" if any(w in ql for w in ("share", "breakdown", "distribution", "pie", "doughnut")) else "comparison")
    item = PlanItem(question=question, purpose=purpose, measure="", dimensions=[], time_grain=None,
                    rationale="The user's chart request.")
    return run_item(item, question, doc_path, explicit_type, semantic_model_for(bundle))
