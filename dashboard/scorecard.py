"""
Scorecard: merges charts that break different measures down by the SAME dimension
("Overdue processes by Law Firm" + "Average days late by Law Firm") into one compact table
(rank, category, one column per measure with an in-cell bar). Two bar charts that share their
categories are easier to compare side by side in one table than in two separate charts, and the
dashboard gets fewer, more varied visuals.

Deterministic: no LLM and no new query; only verified results are merged, so the numbers,
insights and SQL of the merged charts are kept as they are.
"""
import re
from typing import Dict, List

MERGEABLE = ("bar", "bar_vertical", "lollipop", "doughnut")
MIN_OVERLAP = 0.8      # Jaccard overlap of the category sets
MAX_METRICS = 3
MAX_CATEGORIES = 25


def _key(label) -> str:
    return str(label).strip().lower()


def _candidate(c) -> bool:
    sp = c.spec or {}
    cats = sp.get("categories") or []
    return (c.has_chart and c.grounding_passed is not False and sp.get("type") in MERGEABLE
            and len(sp.get("series") or []) == 1 and sp.get("x_label") != "Period"
            and 2 <= len(cats) <= MAX_CATEGORIES)


def _overlap(a: List, b: List) -> float:
    sa, sb = {_key(x) for x in a}, {_key(x) for x in b}
    return len(sa & sb) / max(1, len(sa | sb))


def build_scorecard_spec(parts: List) -> Dict:
    """parts: DashboardItems with single-series specs over (nearly) the same categories."""
    first = parts[0].spec
    order, seen = [], set()
    for p in parts:                      # union of categories, in the order of the first chart
        for c in p.spec["categories"]:
            if _key(c) not in seen:
                seen.add(_key(c))
                order.append(c)
    series = []
    for p in parts:
        sp = p.spec
        lookup = {_key(c): v for c, v in zip(sp["categories"], sp["series"][0]["values"])}
        series.append({"name": p.title or sp["series"][0]["name"], "metric": sp["series"][0]["name"],
                       "values": [lookup.get(_key(c)) for c in order],
                       "value_format": sp.get("value_format", "decimal"), "purpose": p.purpose,
                       # averages/scores were dot plots (zoomed axis): a bar from 0 would hide their
                       # differences, so the UI shows them as a colour scale instead
                       "display": "heat" if sp.get("type") == "lollipop" else "bar"})
    # rank by the first measure (largest first), missing values last
    idx = sorted(range(len(order)), key=lambda i: (series[0]["values"][i] is None, -(series[0]["values"][i] or 0)))
    spec = {"type": "scorecard", "categories": [order[i] for i in idx],
            "series": [dict(s, values=[s["values"][i] for i in idx]) for s in series],
            "value_format": first.get("value_format", "decimal"),
            "x_label": first.get("x_label", ""), "y_label": series[0]["metric"]}
    hl = sorted({h for p in parts for h in (p.spec.get("highlight") or [])})
    if hl:
        spec["highlight"] = hl
    return spec


MIN_VISIBLE = 4   # 07/12: a merge never leaves the dashboard with fewer visible charts than this


def merge_scorecards(charts: List, item_cls, min_visible: int = MIN_VISIBLE) -> List:
    """
    Returns the chart list with groups of 2..MAX_METRICS same-dimension charts replaced by one
    scorecard item, placed where the first chart of the group was. Other charts are untouched.
    A group is merged only while the dashboard keeps at least `min_visible` visible charts (07/12: the
    legal held-out dashboard was reduced to a single scorecard).
    """
    used, groups = set(), []
    visible = sum(1 for c in charts if getattr(c, "has_chart", False))
    for i, c in enumerate(charts):
        if i in used or not _candidate(c):
            continue
        group = [i]
        for j in range(i + 1, len(charts)):
            if (j not in used and len(group) < MAX_METRICS and _candidate(charts[j])
                    and _overlap(c.spec["categories"], charts[j].spec["categories"]) >= MIN_OVERLAP):
                group.append(j)
        if len(group) >= 2 and visible - (len(group) - 1) >= min_visible:
            used.update(group)
            groups.append(group)
            visible -= len(group) - 1
    if not groups:
        return charts
    first_of = {g[0]: g for g in groups}
    out = []
    for i, c in enumerate(charts):
        if i in first_of:
            parts = [charts[k] for k in first_of[i]]
            spec = build_scorecard_spec(parts)
            dim = spec["x_label"] or "Category"
            out.append(item_cls(
                question=" | ".join(p.question for p in parts), purpose="comparison", is_kpi=False,
                status="answered",
                sql="\n\n".join(f"-- {p.title or p.question}\n{p.sql}" for p in parts),
                columns=[dim] + [s["name"] for s in spec["series"]],
                rows=[[cat] + [s["values"][k] for s in spec["series"]] for k, cat in enumerate(spec["categories"])],
                spec=spec,
                title=re.sub(r"\s+(name|code|label)$", "", dim, flags=re.I) + " scorecard",   # "Firm name" -> "Firm scorecard"
                insight=" ".join(p.insight for p in parts if p.insight),
                grounding_passed=all(p.grounding_passed is not False for p in parts),
                grounding_issues=[x for p in parts for x in p.grounding_issues],
                rationale="Merged: " + "; ".join(p.title or p.question for p in parts)))
        elif i not in used:
            out.append(c)
    return out


MAX_BARS = 1                      # 29/11: "still many bar charts" (D6: bar, bar, dot plot on one page)
_BARS = ("bar", "bar_vertical")


def diversify(charts: List, max_bars: int = MAX_BARS) -> List:
    """
    Dashboard-level variety (feedback: "too many bar charts"). Each chart's type is chosen on its own, so a
    dashboard of rankings becomes a column of bars. After the first `max_bars` single-series bar charts,
    the rest change type, never their data, rotating so that the same alternative is not repeated: up to 6
    non-negative additive values become a doughnut (share of the total), averages / rates a dot plot, and when
    that alternative is already on the dashboard, a column chart (up to 8 categories). Trends, multi-series and
    flagged charts are left alone.
    """
    used = {(c.spec or {}).get("type") for c in charts if c.has_chart}
    seen = 0
    for c in charts:
        sp = c.spec or {}
        if not c.has_chart or sp.get("type") not in _BARS or len(sp.get("series") or []) != 1 \
                or sp.get("x_label") == "Period":
            continue
        seen += 1
        if seen <= max_bars or c.grounding_passed is False:
            continue
        vals = [v for v in sp["series"][0]["values"] if v is not None]
        n = len(sp.get("categories", []))
        additive = sp.get("value_format") in ("integer", "money") or all(float(v).is_integer() for v in vals)
        first = "doughnut" if (additive and vals and min(vals) >= 0 and n <= 6) else "lollipop"
        if first in used and n <= 8 and sp.get("type") != "bar_vertical" and "bar_vertical" not in used:
            new = "bar_vertical"
        else:
            new = first
        sp["type"] = new
        used.add(new)
    return charts
