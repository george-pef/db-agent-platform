"""
Dashboard Planner — turns a dashboard request into a structured plan
(KPIs + charts, each with an analytical purpose) BEFORE any SQL is written.

Replaces social_orchestrator._generate_dashboard_questions, which had
social-media terms hardcoded in its prompt (brands, sentiment, dim_topic) and
produced the same 5 questions for every request and every database.

Design (from the literature):
  - NL2Dashboard (2601.06126): a Planner expands the request into analysis
    subtasks; the dashboard is an intermediate representation, not free text.
  - Data-to-Dashboard (2505.23695) / LIDA (2303.02927): multi-perspective goals
    (comparison, trend, composition, distribution) grounded in the data.
  - Semantic layers (Cortex Analyst, MetricFlow): the planner may only use
    measures and dimensions that exist in the semantic model.

The LLM proposes; validate_plan() then deterministically removes duplicates,
items that use NOT AVAILABLE fields and caps the size — so a bad plan cannot
reach the Q&A stage.
"""
import re
from typing import List, Optional

from pydantic import BaseModel, Field

PURPOSES = ["comparison", "ranking", "trend", "composition", "distribution", "relationship"]
TIME_GRAINS = ["day", "week", "month", "quarter", "year"]

MAX_KPIS = 4
MAX_CHARTS = 6
# 07/12: at least 4 charts. Held-out 2 dashboards came out with 1-2 visible charts (3 planned, then merged into one
# scorecard); dashboards in the literature and in BI practice show a KPI row plus about 4-8 views (Bach et al. 2023,
# stratified layout; Power BI guidance and community rule of thumb 6-8 visuals per page).
MIN_CHARTS = 4


class PlanItem(BaseModel):
    question: str = Field(description="Self-contained business question for the Q&A system. Names the exact "
                                      "measure, the exact grouping (per <dimension>) and the time grain.")
    purpose: str = Field(description=f"KPI items: 'kpi'. Charts: one of {PURPOSES}.")
    measure: str = Field(description="Business name of the measure, copied from the semantic model "
                                     "(e.g. 'number of <grain>', 'Transaction Amount (total)').")
    dimensions: List[str] = Field(default_factory=list,
                                  description="Business names of the grouping dimensions (0-2). Empty for KPIs.")
    time_grain: Optional[str] = Field(default=None, description=f"For trends: one of {TIME_GRAINS}. Else null.")
    rationale: str = Field(description="One short sentence: what this item tells the user about the request.")


class DashboardPlan(BaseModel):
    title: str = Field(description="Dashboard title, max 8 words, business language.")
    kpis: List[PlanItem] = Field(default_factory=list, description=f"2-{MAX_KPIS} headline numbers.")
    charts: List[PlanItem] = Field(default_factory=list, description=f"{MIN_CHARTS}-{MAX_CHARTS} charts.")
    not_available: List[str] = Field(default_factory=list,
                                     description="Parts of the request the data cannot answer (a measure or attribute "
                                                 "missing from the semantic model), each with the reason.")


SYSTEM = """You are a senior BI analyst who designs dashboards.
You receive a user's dashboard request and the SEMANTIC MODEL of the database (what can be measured,
by what it can be sliced, the time axis, and what is NOT available). Design ONE coherent dashboard
that answers THIS request — not a generic overview.

{semantic_model}

PLAN RULES
1. Use ONLY measures and dimensions that appear in the semantic model, with their business names.
   Never invent a metric (no "risk score" if only a risk category exists; no ratios that are not
   computable from listed measures). Never use anything under NOT AVAILABLE: if the request asks for
   it, put it in not_available with the reason, and do not plan an item for it. not_available is ONLY for
   measures or attributes missing from the semantic model: never guess which years or dates the data cover
   (the queries filter the period themselves), and never mention your own training data.
2. KPIs ({min_kpis}-{max_kpis}, aim for {max_kpis}): single headline numbers for the whole scope of the request,
   covering DIFFERENT measures (volume, average, share, best/worst entity)
   (e.g. "What is the overall share of X?", "What is the total Y?"). A KPI question must return ONE number.
3. Charts ({min_charts}-{max_charts}): each with a different analytical purpose where possible:
   comparison (a measure across the categories of one dimension), ranking (top 10 of a dimension),
   trend (a measure over time, optionally split by ONE dimension with few values),
   composition (shares of the categories of a dimension, or of a label, in a total),
   distribution (how a measure is spread), relationship (two measures against each other).
   Every chart must help answer the request. If the request names a time aspect, include a trend.
4. No duplicates: never plan two items with the same measure + dimensions + time grain.
4b. Variety: use at least 3 different purposes and at most 2 charts with the same purpose. When the
   request names TWO dimensions ("by region and channel"), include one chart that crosses them
   (the measure per <dimension 1> AND <dimension 2>), plus a composition (share) chart where it fits.
4c. If the request asks how something changes over time for an attribute ("topic sentiment month by
   month"), the trend must be split by that attribute (one line per value), not one overall line.
5. Never ask "which X has the highest Y" for a chart (one bar is not a chart): ask for Y per X
   (a ranking) instead; a single winner can be a KPI.
6. When comparing groups of different sizes, prefer shares (%) or averages over raw counts,
   unless the request is about volume.
7. Questions are for a text-to-SQL system: self-contained, business wording, one measure,
   explicit grouping ("per <dimension>") and explicit time grain ("per month"). Use the exact
   category values when filtering (e.g. Brand Role = 'own'). Do not mention table or column names.
8. Max 2 dimensions per chart (time counts as one). Split by a dimension with many values only
   as a ranking (top 10).
9. "dimensions" are ATTRIBUTE names (e.g. 'Region', 'Brand Name'), not dimension-table names
   (not 'Geography', not 'Brand').
10. If the request names a concept that is an attribute or a category of the model (e.g. "risk" →
   a risk attribute, "region" → Region, "channel" → Channel Name), that attribute MUST be used in
   the dashboard.
11. Prefer the detailed facts. Use a fact marked PRE-AGGREGATED only for a measure that no detailed
   fact has. Shares/percentages are phrased on the detailed fact, e.g. "the share of <grain> whose
   <label> is '<value>'", never as an average of a daily percentage.
12. When the request compares one entity with others ("X vs competitors", "X vs the rest"), show the
   individual categories (each one separately, X highlighted), not only the aggregated groups.
12b. When the request CONTRASTS categories of one attribute ("digital vs physical", "own vs competitors",
   "A vs B"), split by that attribute so every compared category appears — do NOT filter to one of them.
12c. When a fact lists several Dates, every trend names its date ("per month of Initiated Date"), and a
   question may compare two of them (e.g. "share of closed processes whose Completed Date is after their
   Deadline Date") — such a comparison is available, not missing.
12e. A request about individual records (authors, customers, accounts) is answerable when the fact lists an
   Identifier for them: use the number of distinct identifiers as a KPI and rank the top 10 identifiers by a
   measure (e.g. "top 10 Author Handle by number of posts"). Never list them as not available.
12f. To count entities that have their own dimension ("number of customers", accounts, branches, employees),
   count that dimension (its rows), grouped by its own attributes or the dimensions it reaches. Never count the
   rows of a fact that merely references them: a fact row is an event or a relationship, and one customer has
   several.
12g. A named business metric that the semantic model does not contain (customer lifetime value, churn, NPS,
   ROI, retention, market share…) goes to not_available with the reason. Never present a balance, a count or an
   average as that metric, and do not name it in the title: the title describes what the dashboard shows.
12d. A term listed under "Defined conditions" (e.g. overdue, late) IS available: plan it with exactly that
   definition, written into the question. Never list it in not_available and never replace it by a proxy
   (such as a status value).
13. Never restrict to a window relative to today ("last month", "this year", "recent weeks") unless the
   user names a specific period: the data may not reach today. "Over the last months" = the whole
   period, per month.
{entities}"""

HUMAN = "Dashboard request: {request}\nFocus (from the intent planner): {focus}"


# ------------------------------------------------------------------ validation
def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9%]+", " ", (s or "").lower()).strip()


def _signature(item: PlanItem) -> tuple:
    return (_norm(item.measure), tuple(sorted(_norm(d) for d in item.dimensions)),
            (item.time_grain or "").lower())


def _resolve_entities(item: PlanItem, entity_attr: dict, entity_labels: Optional[dict] = None) -> None:
    """
    'per Brand' -> 'per Brand Name' (dimension entity -> its main attribute). When the question itself names
    another attribute of that entity, that one wins (live 30/11: question 'per Region', dimension 'Geography'
    resolved to City, and the critic then forced the chart to cities).
    """
    lower = {k.lower(): v for k, v in entity_attr.items()}
    labels = {k.lower(): v for k, v in (entity_labels or {}).items()}
    q = item.question.lower()
    dims = []
    for d in item.dimensions:
        named = [l for l in labels.get(d.lower(), []) if re.search(rf"\b{re.escape(l.lower())}\b", q)]
        dims.append(max(named, key=len) if named else lower.get(d.lower(), d))
    item.dimensions = dims
    for ent, attr in sorted(entity_attr.items(), key=lambda kv: -len(kv[0])):
        if ent.lower() == attr.lower():
            continue
        # "per Campaign Type" is already an attribute of Campaign: never "per Campaign Name Type" (30/11)
        tails = {attr.split()[-1]} | {l[len(ent):].split()[0] for l in labels.get(ent.lower(), [])
                                      if l.lower().startswith(ent.lower() + " ")}
        stop = "|".join(re.escape(t) for t in sorted(tails, key=len, reverse=True))
        item.question = re.sub(rf"\b(per|by|for each|across|of each) {re.escape(ent)}\b(?! (?:{stop})\b)",
                               rf"\1 {attr}", item.question, flags=re.I)


def validate_plan(plan: DashboardPlan, unavailable_labels: List[str], entity_attr: Optional[dict] = None,
                  entity_labels: Optional[dict] = None) -> DashboardPlan:
    """
    Deterministic guard after the LLM:
      - removes items whose question/measure/dimensions mention a NOT AVAILABLE field
        (and records them in not_available),
      - removes duplicate items (same measure + dimensions + time grain),
      - fixes purposes/time grains outside the allowed sets,
      - caps KPIs/charts.
    """
    bad = [(_norm(l), l) for l in unavailable_labels if _norm(l)]
    # a label like "Replies (not collected)" -> match on its first words ("replies")
    bad_keys = [(re.sub(r"\s*(not collected|not computed|empty|unused)\s*$", "", n).strip(), l) for n, l in bad]
    seen, notes = set(), list(plan.not_available)
    category_labels = sorted({l for ls in (entity_labels or {}).values() for l in ls}, key=len, reverse=True)

    def keep(item: PlanItem, is_kpi: bool) -> bool:
        if entity_attr:
            _resolve_entities(item, entity_attr, entity_labels)
        text = _norm(" ".join([item.question, item.measure] + item.dimensions))
        # an average / total of a CATEGORY (30/11: "Average Income Bracket for Affluent" = 3.51 for brackets such as
        # '100K-250K') has no meaning: the item is dropped and the reason noted
        for lab in category_labels:
            if re.search(rf"\b(average|avg|mean|total|sum)\s+(of\s+(the\s+)?)?{re.escape(lab.lower())}\b",
                         (item.measure + " " + item.question).lower()):
                notes.append(f"{lab}: a category; it cannot be averaged or summed (shown by count or share instead).")
                return False
        for key, label in bad_keys:
            if key and re.search(rf"\b{re.escape(key)}\b", text):
                notes.append(f"{label}: not available in the data (column is always empty/0).")
                return False
        if is_kpi:
            item.purpose, item.dimensions, item.time_grain = "kpi", [], None
        else:
            if item.purpose not in PURPOSES:
                item.purpose = "trend" if item.time_grain else "comparison"
            if item.time_grain and item.time_grain.lower() not in TIME_GRAINS:
                item.time_grain = "month"
            if item.purpose == "trend" and not item.time_grain:
                item.time_grain = "month"
        sig = ("kpi" if is_kpi else "chart",) + _signature(item)
        if sig in seen:
            return False
        seen.add(sig)
        return True

    kpis = [k for k in plan.kpis if keep(k, True)][:MAX_KPIS]
    charts = [c for c in plan.charts if keep(c, False)][:MAX_CHARTS]
    dedup_notes = list(dict.fromkeys(notes))
    return DashboardPlan(title=plan.title, kpis=kpis, charts=charts, not_available=dedup_notes)


# ------------------------------------------------------------------ coverage and trend split (25/11)
_STOP = {"the", "a", "an", "of", "and", "or", "for", "per", "by", "each", "every", "with", "their", "they", "them", "it",
         "its", "how", "what", "which", "who", "show", "me", "give", "dashboard", "chart", "number", "total", "average",
         "overview", "analysis", "about", "across", "between", "over", "time", "month", "monthly", "trend", "do", "does",
         "is", "are", "was", "were", "our", "we", "to", "in", "on", "at", "from", "as", "all", "much", "many", "get", "gets"}
# phrases that mean a duration between two dates
_DURATION = re.compile(r"\b(how long|duration|take[s]? to complete|time to (close|complete|resolve)|days to)\b", re.I)
_DURATION_ITEM = re.compile(r"\b(days?|duration|between|time to|elapsed)\b", re.I)
_TREND_REQ = re.compile(r"\b(trend|over time|month by month|per month|monthly|each month|evolv\w*|changed?)\b", re.I)


def _stem(w: str) -> str:
    w = w.lower()
    for suf in ("ies", "es", "s", "ing", "ed"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def request_parts(request: str) -> List[str]:
    """'Dashboard of X: a, b, c and d' -> ['a', 'b', 'c', 'd'] (only lists of requested measures/aspects)."""
    text = request.split(":", 1)[1] if ":" in request else ""
    if not text:
        return []
    parts = re.split(r",|\band\b|;", text)
    return [p.strip(" .?") for p in parts if any(w not in _STOP and len(w) > 2 for w in re.findall(r"[a-zA-Z]+", p.lower()))]


def uncovered_parts(request: str, plan: DashboardPlan) -> List[str]:
    """Requested parts that no KPI/chart (or not_available entry) mentions, by word stems."""
    covered_text = " ".join(it.question + " " + it.measure + " " + " ".join(it.dimensions)
                            for it in plan.kpis + plan.charts) + " " + " ".join(plan.not_available)
    stems = {_stem(w) for w in re.findall(r"[a-zA-Z]+", covered_text)}
    has_trend = any(it.purpose == "trend" for it in plan.charts)
    missing = []
    for part in request_parts(request):
        if _TREND_REQ.search(part) and has_trend:     # 'how they evolve over time' is what a trend chart shows (06/12)
            continue
        if _DURATION.search(part):
            if not _DURATION_ITEM.search(covered_text):
                missing.append(part)
            continue
        words = [_stem(w) for w in re.findall(r"[a-zA-Z]+", part) if w.lower() not in _STOP and len(w) > 2]
        words += [_stem(x) for w in words for x in _SYNONYMS.get(w, ())]
        if words and not any(w in stems or any(s.startswith(w[:5]) for s in stems if len(w) >= 5) for w in words):
            missing.append(part)
    return missing


# a requested word and the words a plan uses for it (07/12: "volume" was reported as not covered next to the
# number of transactions)
_SYNONYMS = {"volume": ("number", "count"), "quantity": ("number", "count"), "spend": ("amount", "cost"),
             "spending": ("amount", "cost"), "revenue": ("amount", "revenue"), "sale": ("amount", "number")}


def plan_complement(request: str, focus: str, semantic_model, existing: List[PlanItem], k: int,
                    llm=None) -> List[PlanItem]:
    """
    One reflection round when a dashboard ends up with fewer than MIN_CHARTS visible charts (07/12): the planner is
    shown what the dashboard already has and asked for k more charts from other angles. Duplicates of existing items
    are dropped. (Data-to-Dashboard, 2505.23695, loops on an evaluator until every criterion is met; one round is
    enough here.)
    """
    from langchain_core.prompts import ChatPromptTemplate
    if llm is None:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
    chain = ChatPromptTemplate.from_messages([("system", SYSTEM), ("human", HUMAN)]) | llm.with_structured_output(DashboardPlan)
    shown = "; ".join(it.question for it in existing)
    plan = chain.invoke({
        "semantic_model": semantic_model.to_prompt(), "min_kpis": 0, "max_kpis": 0,
        "min_charts": k, "max_charts": k + 1, "entities": "", "request": request,
        "focus": (f"{focus or request}\nThe dashboard already shows: {shown}. Plan {k} MORE charts that answer the "
                  "request from other angles: another dimension the request names, a trend over time, a composition "
                  "(shares) or a distribution. Never repeat a measure with the same grouping. No KPIs."),
    })
    plan = validate_plan(plan, [c.label for c in semantic_model.unusable()], semantic_model.entity_attributes(),
                         _entity_labels(semantic_model))
    seen = {_signature(it) for it in existing}
    out = []
    for c in plan.charts:
        if _signature(c) not in seen:
            seen.add(_signature(c))
            out.append(c)
    return out[:k]


def split_trends_by_attribute(plan: DashboardPlan, request: str, semantic_model) -> None:
    """
    'How topic sentiment evolved month by month' / 'monthly X for each brand': every trend without a
    breakdown gets the requested attribute (planner rule 4c was not applied reliably by the LLM).
    """
    if not _TREND_REQ.search(request):
        return
    names = {}
    for ent, attr in semantic_model.entity_attributes().items():
        names[ent.lower()] = attr
    for t in semantic_model.tables.values():
        for c in t.by_role("category"):
            names.setdefault(c.label.lower(), c.label)
    req = request.lower()
    hit = None
    for m in re.finditer(r"\b(?:per|each|every|by|for each|across)\s+((?:\w+\s?){1,3})", req):
        words = m.group(1).split()
        for k in range(len(words), 0, -1):
            cand = " ".join(words[:k])
            for c in (cand, cand.rstrip("s"), re.sub(r"ies$", "y", cand)):
                if c in names and c not in ("month", "day", "week", "year", "quarter"):
                    hit = names[c]
                    break
            if hit:
                break
        if hit:
            break
    if not hit:
        # 'topic sentiment month by month': an entity named right before the measure
        for c, attr in sorted(names.items(), key=lambda kv: -len(kv[0])):
            if re.search(rf"\b{re.escape(c)}s?\b", req) and c not in ("month", "date"):
                hit = attr
                break
    if not hit:
        return
    for it in plan.charts:
        if it.purpose == "trend" and not it.dimensions:
            it.dimensions = [hit]
            if hit.lower() not in it.question.lower():
                it.question = it.question.rstrip("?") + f" per {hit}?"


_START_DATE = re.compile(r"\b(initiat\w*|start\w*|open\w*|creat\w*|submit\w*|received|begin\w*|launch\w*)\b", re.I)
_END_DATE = re.compile(r"\b(complet\w*|clos\w*|end\w*|resolv\w*|finish\w*|settl\w*|termination)\b", re.I)


def _request_dimension(request: str, plan: DashboardPlan, semantic_model, fact) -> Optional[str]:
    """The grouping the request names ('by action category'), else the one the plan's charts use most."""
    reach = {fact.name, *fact.reachable}
    labels = {c.label.lower(): c.label for t in semantic_model.tables.values() if t.name in reach
              for c in t.by_role("category")}
    for ent, attr in semantic_model.entity_attributes().items():
        labels.setdefault(ent.lower(), attr)
    for m in re.finditer(r"\b(?:per|by|for each|each|across)\s+((?:[\w']+\s?){1,3})", request.lower()):
        words = m.group(1).split()
        for k in range(len(words), 0, -1):
            cand = " ".join(words[:k])
            for c in (cand, cand.rstrip("s")):
                if c in labels:
                    return labels[c]
    used = [d for it in plan.charts for d in it.dimensions if d.lower() in labels]
    return max(set(used), key=used.count) if used else None


def add_duration_items(plan: DashboardPlan, request: str, semantic_model) -> Optional[PlanItem]:
    """
    'How long they take to complete' (UI test T2, 29/11): the LLM planner dropped the duration even after the
    coverage retry. When the request asks for a duration, no item covers it and a fact has a start and an end date,
    a chart item 'average number of days from <start> to <end> per <dimension>' is added deterministically.
    """
    if not _DURATION.search(request):
        return None
    covered = " ".join(it.question + " " + it.measure for it in plan.kpis + plan.charts)
    if _DURATION_ITEM.search(covered):
        return None
    pref = lambda text: {w[:5] for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP and w != "fact" and len(w) > 2}
    req = pref(request)
    best = None
    for f in semantic_model.facts():
        dates = f.by_role("time")
        start = next((c for c in dates if _START_DATE.search(c.label)), None)
        end = next((c for c in dates if c is not start and _END_DATE.search(c.label)), None)
        if not (start and end):
            continue
        score = len(pref(f"{f.entity} {f.name}") & req)
        if best is None or score > best[0]:
            best = (score, f, start, end)
    if best is None:
        return None
    _, fact, start, end = best
    dim = _request_dimension(request, plan, semantic_model, fact)
    # the columns are named: with three dates on one fact the generator joined dim_date and failed (live 29/11)
    q = (f"What is the average number of days from {start.label} ({start.ref}) to {end.label} ({end.ref})"
         + (f" per {dim}?" if dim else "?"))
    item = PlanItem(question=q + f" Only {fact.entity} rows where {end.label} is filled.",
                    purpose="comparison" if dim else "kpi", measure=f"Average days from {start.label} to {end.label}",
                    dimensions=[dim] if dim else [], rationale="How long it takes, as the request asks.")
    if dim:
        if len(plan.charts) >= MAX_CHARTS:
            plan.charts[-1] = item
        else:
            plan.charts.append(item)
    else:
        plan.kpis = (plan.kpis + [item])[-MAX_KPIS:] if len(plan.kpis) >= MAX_KPIS else plan.kpis + [item]
    plan.not_available = [n for n in plan.not_available if not _DURATION.search(n)]
    return item


def _plurals(value: str):
    v = value.lower()
    head, last = (v.rsplit(" ", 1) + [""])[:2] if " " in v else ("", v)
    forms = {last + "s", last + "es"} | ({last[:-1] + "ies"} if last.endswith("y") else set())
    return {(head + " " + f).strip() for f in forms}


def keep_request_values(plan: DashboardPlan, request: str, semantic_model) -> List[str]:
    """
    'Dashboard of customer COMPLAINTS by region and channel' (live 29/11): one run planned every item on ALL
    interactions (6,000 instead of 983 complaints). A value of a category that the request names in the plural
    ('complaints' -> Interaction Type = 'Complaint', 'fraud reports', 'credit cards') is the subject of the
    dashboard: every item that does not mention it gets it as a filter. Names of entities ('Company 2 versus the
    other brands') are never plural and stay comparisons; two values of the same field ('complaints vs inquiries')
    are a breakdown, not a filter. Returns the filters applied.
    """
    req = " " + re.sub(r"[^\w\s]", " ", request.lower()) + " "
    # a value that is also the name of an entity or a field ('brand' of Topic Category vs the Brand entity) is
    # what the plural refers to ('the other brands'), not a filter
    names = set()
    for t in semantic_model.tables.values():
        names |= set(re.findall(r"[a-z]+", f"{t.entity} {t.name}".lower()))
        for c in t.columns:
            names |= set(re.findall(r"[a-z]+", (c.label or "").lower()))
    found = {}
    for t in semantic_model.tables.values():
        for c in t.by_role("category"):
            for v in c.values or []:
                if str(v).lower() in names:
                    continue
                if len(str(v)) >= 4 and any(f" {f} " in req for f in _plurals(str(v))):
                    found.setdefault((c.label, c.table, c.column), []).append(str(v))
    applied = []
    for (label, table, column), vals in found.items():
        if len(vals) != 1:
            continue
        value = vals[0]
        stems = [w[:5] for w in value.lower().split() if len(w) >= 4]
        for it in plan.kpis + plan.charts:
            text_ = (it.question + " " + it.measure).lower()
            if label in it.dimensions or all(st in text_ for st in stems):
                continue
            it.question = it.question.rstrip() + f" Only rows where {label} is '{value}'."
        applied.append(f"{label} = '{value}'")
    if applied:
        print(f"  [planner] subject of the request kept as a filter: {', '.join(applied)}")
    return applied


def _entity_labels(semantic_model) -> dict:
    """dimension entity -> labels of its categorical attributes ('Geography' -> ['City', 'Region'])."""
    return {t.entity: [c.label for c in t.by_role("category")] for t in semantic_model.tables.values()
            if t.kind == "dimension"}


# ------------------------------------------------------------------ LLM call
def plan_dashboard(request: str, focus: str, semantic_model, n_charts: int = 5,
                   entity_filters: Optional[List[str]] = None, llm=None) -> DashboardPlan:
    from langchain_core.prompts import ChatPromptTemplate
    if llm is None:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
    n_charts = max(MIN_CHARTS, min(MAX_CHARTS, n_charts or 5))
    entities = ""
    if entity_filters:
        entities = ("14. The request is about these specific values: " + ", ".join(entity_filters)
                    + ". Keep them in scope (as filters or as highlighted categories).")
    prompt = ChatPromptTemplate.from_messages([("system", SYSTEM), ("human", HUMAN)])
    chain = prompt | llm.with_structured_output(DashboardPlan)
    min_kpis = 3 if n_charts > 3 else 2
    inputs = {
        "semantic_model": semantic_model.to_prompt(),
        "min_kpis": min_kpis, "max_kpis": MAX_KPIS,
        "min_charts": MIN_CHARTS, "max_charts": n_charts,
        "entities": entities,
        "request": request, "focus": focus or request,
    }
    plan = chain.invoke(inputs)
    if len(plan.charts) < MIN_CHARTS:
        focus = inputs["focus"]
        inputs["focus"] = (f"{focus}\nYour previous plan had only {len(plan.charts)} chart(s): plan at least "
                           f"{MIN_CHARTS}, each answering a different part of the request or the same part from another "
                           "angle (another dimension the request names, a trend, a composition, a distribution).")
        retry = chain.invoke(inputs)
        inputs["focus"] = focus
        if len(retry.charts) > len(plan.charts):
            plan = retry
    if len(plan.kpis) < min_kpis:
        inputs["focus"] = (f"{inputs['focus']}\nYour previous plan had only {len(plan.kpis)} KPI(s): "
                           f"plan at least {min_kpis}, each on a different measure.")
        retry = chain.invoke(inputs)
        if len(retry.kpis) > len(plan.kpis):
            plan = retry
    plan = validate_plan(plan, [c.label for c in semantic_model.unusable()], semantic_model.entity_attributes(), _entity_labels(semantic_model))
    missing = uncovered_parts(request, plan)
    if missing:
        # one more planning round with the gap named (Phase 7: "how long they take" was silently dropped)
        inputs["focus"] = (f"{inputs['focus']}\nYour previous plan did not cover these parts of the request: "
                           + "; ".join(missing) + ". Add a KPI or chart for each of them, or list it in "
                           "not_available with the reason.")
        retry = validate_plan(chain.invoke(inputs), [c.label for c in semantic_model.unusable()],
                              semantic_model.entity_attributes(), _entity_labels(semantic_model))
        if len(uncovered_parts(request, retry)) < len(missing):
            plan = retry
        plan.not_available += [f"{m}: not covered by this dashboard." for m in uncovered_parts(request, plan)]
    add_duration_items(plan, request, semantic_model)
    keep_request_values(plan, request, semantic_model)
    split_trends_by_attribute(plan, request, semantic_model)
    print(f"  [planner] '{plan.title}': {len(plan.kpis)} KPI(s), {len(plan.charts)} chart(s)"
          + (f", not available: {len(plan.not_available)}" if plan.not_available else ""))
    for it in plan.kpis + plan.charts:
        print(f"    - [{it.purpose}] {it.question}")
    return plan
