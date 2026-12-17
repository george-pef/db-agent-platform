"""
Dashboard layout (29/11): which charts share a page, how large each one is, and what the pages are called.

Before, the UI used one fixed rule (one wide chart or two half charts per tab), so five charts became four
tabs and related charts were never seen together. Now:

  1. an LLM layout agent sees the finished charts (type, number of categories / series / points, purpose,
     title) and the request, and composes the pages: it groups charts that tell one part of the story, picks
     the main chart of each page and gives every chart a size on a 12-column x 2-row grid;
  2. deterministic code checks readability, it never designs: every chart appears exactly once, no chart is
     smaller than its data needs (a 19-row heatmap is never a quarter of the screen), and every page fits the
     grid. What does not fit moves to the next page; every correction is logged.

If the agent fails, a simple packing in planner order is used (fallback only).

Sources: Bach et al., Dashboard Design Patterns (screen-fit layouts, grouping related views); Few,
Information Dashboard Design (everything relevant at a glance); NL2Dashboard 2601.06126 (the layout as an
intermediate representation produced by the agent and checked before rendering).

Layout = {"pages": [{"name", "rows": 1|2, "items": [{"chart": i, "r", "c", "w", "h"} | {"findings": True, "r", "c", "w", "h"}]}],
          "source": "ai" | "fallback", "adjustments": [str]}
`chart` is the index of the chart in the list given to plan_layout; r, c = top-left cell (0-based) on the page grid.
"""
import re
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

COLS, ROWS = 12, 2
MAX_PAGES = 6
FINDINGS_MIN_W, FINDINGS_MAX_W = 3, 5


# ------------------------------------------------------------------ readability (deterministic)
def chart_facts(spec: Dict) -> Dict:
    """What the size depends on: categories, series, y categories, points."""
    n = len(spec.get("categories") or [])
    series = spec.get("series") or []
    ny = len(spec.get("y_categories") or [])
    points = max((len(s.get("values") or []) for s in series), default=0)
    return {"type": spec.get("type", ""), "n": n, "series": len(series), "ny": ny, "points": points}


def min_size(spec: Dict) -> Dict:
    """Smallest width (of 12 columns) and height (1 = half the page, 2 = the whole page) a chart stays readable at."""
    f = chart_facts(spec)
    t, n, ns, ny = f["type"], f["n"], f["series"], f["ny"]
    w, h = 4, 1
    if t == "heatmap":                                   # ~45 px per column at 6/12 of a laptop screen
        w = 12 if n > 16 else 8 if n > 8 else 6
        h = 2 if ny > 5 else 1
    elif t in ("bar", "lollipop"):                       # horizontal: one line per category
        w, h = 4, (2 if n > 7 else 1)
    elif t == "bar_vertical":
        w = 3 if n <= 4 else 4 if n <= 8 else 6
    elif t in ("grouped_bar", "stacked_bar", "stacked_bar_100"):
        w = 12 if (n > 8 or n * ns > 16) else 8 if (n > 6 or n * ns > 12) else 6
    elif t == "line":
        w = 6 if (f["points"] > 12 or ns > 3) else 4
    elif t == "doughnut":
        w = 4
    elif t == "scatter":
        w = 4
    elif t == "scorecard":                               # half height holds a header and ~3 rows (D4, 29/11)
        w = 8 if ns > 3 else 6                           # up to 3 measures fit half the width: two side by side
        h = 2 if n > 3 else 1
    elif t == "table":
        w, h = 6, (2 if n > 3 else 1)
    return {"w": w, "h": h}


def _fits(grid: List[List[bool]], w: int, h: int):
    """First free slot (row-major) for a w x h block, like CSS grid's dense auto-placement."""
    for r in range(ROWS - h + 1):
        for c in range(COLS - w + 1):
            if all(not grid[rr][cc] for rr in range(r, r + h) for cc in range(c, c + w)):
                return r, c
    return None


def _place(grid, r, c, w, h):
    for rr in range(r, r + h):
        for cc in range(c, c + w):
            grid[rr][cc] = True


def _fill_gaps(placed: List[Dict], grid: List[List[bool]], rows: int) -> None:
    """Empty cells left by the proposal are given to the neighbouring chart (down first, then right): no holes."""
    if rows == 2:
        for x in placed:
            if x["h"] == 1 and x["r"] == 0 and all(not grid[1][cc] for cc in range(x["c"], x["c"] + x["w"])):
                _place(grid, 1, x["c"], x["w"], 1)
                x["h"] = 2
    for x in sorted(placed, key=lambda x: -x["c"]):
        while x["c"] + x["w"] < COLS and all(not grid[rr][x["c"] + x["w"]] for rr in range(x["r"], x["r"] + x["h"])):
            for rr in range(x["r"], x["r"] + x["h"]):
                grid[rr][x["c"] + x["w"]] = True
            x["w"] += 1
    for x in sorted(placed, key=lambda x: x["c"]):        # a hole on the left: the chart to its right grows left
        while x["c"] > 0 and all(not grid[rr][x["c"] - 1] for rr in range(x["r"], x["r"] + x["h"])):
            for rr in range(x["r"], x["r"] + x["h"]):
                grid[rr][x["c"] - 1] = True
            x["c"] -= 1
            x["w"] += 1


def _pack(todo: List[Dict]):
    grid = [[False] * COLS for _ in range(ROWS)]
    placed, rest = [], []
    for x in todo:
        slot = _fits(grid, x["w"], x["h"])
        if slot is None:
            rest.append(x)
            continue
        _place(grid, slot[0], slot[1], x["w"], x["h"])
        placed.append(dict(x, r=slot[0], c=slot[1]))
    return placed, rest, grid


_PURPOSE_NAMES = {"trend": "Trends", "comparison": "Comparison", "ranking": "Ranking", "composition": "Composition",
                  "distribution": "Distribution", "relationship": "Relationships"}


def rest_names(items: List[Dict], purposes: Optional[List[str]]) -> List[str]:
    names = []
    for x in items:
        if "chart" in x and purposes:
            n = _PURPOSE_NAMES.get(purposes[x["chart"]], "Details")
            if n and n not in names:
                names.append(n)
    return names


_FINDINGS_NAME = re.compile(r"\b(findings?|summary|highlights?|notes?|insights?)\b", re.I)


def _content_name(names: List[str], fallback: str) -> str:
    return " & ".join(names[:2]) if names else f"{fallback} (more)"


def _consolidate(packed: List[Dict], specs: List[Dict], adj: List[str], per_page: int = 3) -> None:
    """
    No tab with a single chart when it fits elsewhere (07/12, held-out 2 screenshots: "one chart per tab"): a later
    page that holds one chart joins the first earlier page with room for it (charts at their minimum size if
    needed; the gap filling enlarges them again). While the dashboard has more pages than about `per_page` items
    each would need, a later page of two charts may join too. (Bach et al. 2023: screen-fit single pages are the
    most common dashboard structure.)
    """
    import math
    target = max(1, math.ceil(sum(len(p["items"]) for p in packed) / per_page))
    at_min = lambda y: y if y.get("findings") else dict(y, **min_size(specs[y["chart"]]))
    changed = True
    while changed:
        changed = False
        for i in range(len(packed)):
            for j in range(i + 1, len(packed)):
                n_j = len(packed[j]["items"])
                pages_now = sum(1 for p in packed if p["items"])
                if n_j == 0 or any(y.get("findings") for y in packed[j]["items"]):
                    continue
                if not (n_j == 1 or (n_j == 2 and pages_now > target)):
                    continue
                moving = [at_min(y) for y in packed[j]["items"]]
                for base in (packed[i]["items"], [at_min(y) for y in packed[i]["items"]]):
                    _, rest, _ = _pack(base + moving)
                    if not rest:
                        adj.append(f"page '{packed[j]['name']}' joined page '{packed[i]['name']}' (room left)")
                        packed[i]["items"] = base + moving
                        packed[j]["items"] = []
                        changed = True
                        break
                if changed:
                    break
            if changed:
                break


def validate_layout(raw_pages: List[Dict], specs: List[Dict], has_findings: bool, source: str = "ai",
                    purposes: Optional[List[str]] = None) -> Dict:
    """
    raw_pages: [{"name", "items": [{"chart": i | "findings": True, "w", "h"}]}] as proposed.
    Returns a layout that is complete, readable and fits the grid; corrections are listed in "adjustments".
    """
    adj, seen, pages = [], set(), []
    queue = []                                           # (page name, item) in proposed order
    for pi, p in enumerate(raw_pages or []):
        name = (str(p.get("name") or "").strip() or f"Page {pi + 1}")[:28]
        for it in p.get("items") or []:
            queue.append((pi, name, it))
    items_by_page: Dict[int, Dict] = {}
    findings_done = False
    for pi, name, it in queue:
        page = items_by_page.setdefault(pi, {"name": name, "items": []})
        if it.get("findings"):
            if not has_findings or findings_done:
                continue
            findings_done = True
            w = min(FINDINGS_MAX_W, max(FINDINGS_MIN_W, int(it.get("w") or 4)))
            page["items"].append({"findings": True, "w": w, "h": 2})
            continue
        i = it.get("chart")
        if not isinstance(i, int) or i < 0 or i >= len(specs):
            adj.append(f"unknown chart {i!r} ignored")
            continue
        if i in seen:
            adj.append(f"chart {i} placed twice: second place ignored")
            continue
        seen.add(i)
        m = min_size(specs[i])
        w = int(it.get("w") or m["w"])
        h = int(it.get("h") or m["h"])
        w2, h2 = min(COLS, max(m["w"], w)), min(ROWS, max(m["h"], h, 1))
        if (w2, h2) != (w, h):
            adj.append(f"chart {i} ({specs[i].get('type')}): {w}x{h} -> {w2}x{h2} (readability)")
        page["items"].append({"chart": i, "w": w2, "h": h2})
    missing = [i for i in range(len(specs)) if i not in seen]
    if missing:
        adj.append(f"charts {missing} were not placed: added at the end")
        last = max(items_by_page) + 1 if items_by_page else 0
        items_by_page[last] = {"name": "More", "items": [{"chart": i, **min_size(specs[i])} for i in missing]}
    if has_findings and not findings_done:
        adj.append("key findings were not placed: added to the first page")
        first = min(items_by_page) if items_by_page else 0
        items_by_page.setdefault(first, {"name": "Overview", "items": []})["items"].insert(
            0, {"findings": True, "w": 4, "h": 2})
    elif has_findings and items_by_page:                 # 07/12: the agent put the findings on the third page
        first = min(items_by_page)
        for pi in sorted(items_by_page):
            f = next((x for x in items_by_page[pi]["items"] if x.get("findings")), None)
            if f is not None and pi != first:
                items_by_page[pi]["items"].remove(f)
                items_by_page[first]["items"].insert(0, f)
                adj.append(f"key findings moved from page '{items_by_page[pi]['name']}' to the first page")
            if f is not None:
                break

    # pack every page (key findings first: top-left of the first page). A page that does not fit is first packed
    # again with every chart at its minimum size (the gap filling enlarges them afterwards). What still does not fit
    # goes to another page that has room, and only then to a new page named after its charts.
    packed, overflow = [], []
    for pi in sorted(items_by_page):
        todo = sorted(items_by_page[pi]["items"], key=lambda x: not x.get("findings"))
        name = items_by_page[pi]["name"]
        placed, rest, _ = _pack(todo)
        if rest:
            shrunk = [x if x.get("findings") else dict(x, **min_size(specs[x["chart"]])) for x in todo]
            p2, r2, _ = _pack(shrunk)
            if len(r2) < len(rest):
                adj.append(f"page '{name}': charts set to their minimum size to fit together")
                placed, rest = p2, r2
            if rest:
                adj.append(f"page '{name}' did not fit: {len(rest)} item(s) moved")
        packed.append({"name": name, "items": [{k: v for k, v in x.items() if k not in ("r", "c")} for x in placed]})
        overflow += [(len(packed) - 1, x) for x in rest]
    new_items = []
    for home, x in overflow:
        order = list(range(home + 1, len(packed))) + list(range(home, -1, -1))   # next pages first
        small = dict(x, **min_size(specs[x["chart"]]))
        for j in order:
            have = packed[j]["items"]
            at_min = [y if y.get("findings") else dict(y, **min_size(specs[y["chart"]])) for y in have]
            # as they are; the moved chart at its minimum; then every chart of that page at its minimum (the gap
            # filling enlarges them again) — one more chart on a page beats a page with a single stretched chart
            for base, cand in ((have, x), (have, small), (at_min, small)):
                _, r3, _ = _pack(base + [cand])
                if not r3:
                    packed[j]["items"] = base + [cand]
                    break
            else:
                continue
            break
        else:
            new_items.append(x)
    todo = new_items
    _consolidate(packed, specs, adj)
    while todo:                                          # the rest: new pages after the AI's pages
        placed, rest, _ = _pack(todo)
        packed.append({"name": _content_name(rest_names(placed, purposes), "More"),
                       "items": [{k: v for k, v in x.items() if k not in ("r", "c")} for x in placed]})
        todo = rest
    for pg in packed:
        placed, _, grid = _pack(pg["items"])
        rows = 2 if any(grid[1]) else 1
        _fill_gaps(placed, grid, rows)
        pages.append({"name": pg["name"], "rows": rows, "items": placed})
    pages = [p for p in pages if p["items"]]
    for p in pages:
        # 07/12 (held-out 2): the agent put the findings on a page 'Key Findings'; they were moved to the first page
        # and the tab kept its name over two charts. A tab named after findings / notes must hold the findings.
        if _FINDINGS_NAME.search(p["name"]) and not any(x.get("findings") for x in p["items"]):
            new = _content_name(rest_names(p["items"], purposes), "Details")
            adj.append(f"page '{p['name']}' holds no findings: renamed '{new}'")
            p["name"] = new
    used = {}
    for p in pages:                                      # unique tab names
        k = p["name"].lower()
        if k in used:
            used[k] += 1
            p["name"] = f"{p['name']} {used[k]}"
        else:
            used[k] = 1
    if len(pages) > MAX_PAGES:
        adj.append(f"{len(pages)} pages: more than {MAX_PAGES}")
    return {"pages": pages, "source": source, "adjustments": adj}


def fallback_layout(specs: List[Dict], has_findings: bool, purposes: Optional[List[str]] = None) -> Dict:
    """Packing in planner order at the minimum readable size (used only when the agent fails)."""
    items = ([{"findings": True, "w": 4, "h": 2}] if has_findings else []) \
        + [{"chart": i, **{k: max(v, 6) if k == "w" else v for k, v in min_size(s).items()}} for i, s in enumerate(specs)]
    return validate_layout([{"name": "Overview", "items": items}], specs, has_findings, source="fallback",
                           purposes=purposes)


# ------------------------------------------------------------------ the layout agent (LLM)
class LayoutItem(BaseModel):
    chart: Optional[int] = Field(default=None, description="Chart id. Omit for the key findings block.")
    findings: bool = Field(default=False, description="True only for the key findings block.")
    w: int = Field(description="Width in columns of a 12-column grid (3-12).")
    h: int = Field(description="Height: 1 = half the page height, 2 = the full page height.")


class LayoutPage(BaseModel):
    name: str = Field(description="Tab name, 1-3 words of business language (e.g. 'Overview', 'Regions', 'Over time').")
    items: List[LayoutItem]


class LayoutPlan(BaseModel):
    pages: List[LayoutPage]


SYSTEM = """You are a senior dashboard designer. You arrange the finished charts of ONE dashboard into tabbed
pages. Each page is a grid of 12 columns x 2 rows that fills the screen without scrolling.

Design the layout for THIS dashboard (there is no standard layout):
- Put charts that answer the same part of the request on the same page (same dimension, same theme, or a chart
  and the breakdown that explains it). A page usually holds 3-4 items (charts or the key findings); one chart
  alone only when it needs the space or has nothing related. Supporting charts take half the height (h 1).
- Give each page one main chart: the one that answers that part of the request best gets the most space.
  Supporting charts are smaller.
- The first page answers the core of the request at a glance. {findings_rule}
- Never make a chart smaller than its minimum size (min_w columns, min_h rows), given for each chart below.
  You may make it larger.
- On one page the items must fit 12 x 2: the sum of w*h is at most 24, and items in the same row sum to at most 12.
- Use every chart id exactly once. Name every page with 1-3 business words; no two pages share a name.
- Fewer pages is better as long as every chart stays readable.

Example of one valid page: key findings w 4 h 2 + a chart w 8 h 1 + two charts w 4 h 1 (4x2 + 8x1 + 4x1 + 4x1 = 24).
Before answering, check every page: all ids used once, every size at least its minimum, sum of w*h <= 24.
"""

HUMAN = """Dashboard request: {request}
Dashboard title: {title}

Charts:
{charts}
{feedback}"""

# corrections that mean the proposal broke a rule (not just a chart enlarged for readability)
_SERIOUS = ("not placed", "did not fit", "placed twice", "unknown chart")


def _chart_lines(charts, specs) -> str:
    out = []
    for i, (c, s) in enumerate(zip(charts, specs)):
        f, m = chart_facts(s), min_size(s)
        size = f"{f['n']} categories" + (f" x {f['ny']} rows" if f["ny"] else "") + \
               (f", {f['series']} series" if f["series"] > 1 else "") + (f", {f['points']} points" if f["type"] == "line" else "")
        hint = "h must be 2 (needs the full page height)" if m["h"] == 2 else "h 1 or 2"
        out.append(f"- id {i}: [{f['type']}, purpose {getattr(c, 'purpose', '')}] \"{getattr(c, 'title', '') or getattr(c, 'question', '')}\""
                   f" ({size}); MINIMUM w {m['w']}, {hint} (min_w {m['w']}, min_h {m['h']})")
    return "\n".join(out)


def plan_layout(request: str, title: str, charts: List, has_findings: bool, llm=None) -> Dict:
    """charts: objects with .spec, .title, .purpose, .question (DashboardItem). Never raises."""
    specs = [c.spec for c in charts]
    purposes = [getattr(c, "purpose", "") for c in charts]
    if not specs:
        return {"pages": [], "source": "fallback", "adjustments": []}
    try:
        from langchain_core.prompts import ChatPromptTemplate
        if llm is None:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
        findings_rule = ("It also holds the key findings block (text, full height, 3-5 columns wide)."
                         if has_findings else "There is no key findings block.")
        chain = ChatPromptTemplate.from_messages([("system", SYSTEM), ("human", HUMAN)]) | llm.with_structured_output(LayoutPlan)
        inputs = {"findings_rule": findings_rule, "request": request, "title": title,
                  "charts": _chart_lines(charts, specs), "feedback": ""}

        def propose():
            plan = chain.invoke(inputs)
            raw = [{"name": p.name, "items": [it.model_dump() for it in p.items]} for p in plan.pages]
            return validate_layout(raw, specs, has_findings, source="ai", purposes=purposes)

        layout = propose()
        serious = [a for a in layout["adjustments"] if a.startswith(_SERIOUS) or any(k in a for k in _SERIOUS)]
        if serious:
            # one retry with the broken rules named (the same critic pattern as the charts)
            inputs["feedback"] = ("\nYour previous layout broke these rules: " + "; ".join(serious)
                                  + ". Fix them: every id exactly once, every page within 12 x 2 at the minimum sizes.\n")
            retry = propose()
            n_serious = lambda l: sum(any(k in a for k in _SERIOUS) for a in l["adjustments"])
            if n_serious(retry) <= n_serious(layout):
                layout = retry
            layout["adjustments"] = ["retried: " + "; ".join(serious)] + layout["adjustments"]
    except Exception as e:
        print(f"  [layout] agent failed ({type(e).__name__}: {e}): fallback packing")
        layout = fallback_layout(specs, has_findings, purposes)
    print(f"  [layout] {layout['source']}: " + " | ".join(
        f"{p['name']}: " + ", ".join(("findings" if x.get("findings") else f"#{x['chart']}") + f" {x['w']}x{x['h']}"
                                     for x in p["items"]) for p in layout["pages"])
          + (f"  (adjusted: {'; '.join(layout['adjustments'])})" if layout["adjustments"] else ""))
    return layout
