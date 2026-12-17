"""
Deterministic chart specification — decides HOW to show a result from the
shape and types of the DATA and the planned analytical purpose, never from
column names of a specific domain.

Replaces analyst_agent._detect_chart_type_from_data ('month' in the name → line,
'positive' in the name → stacked bar, 2 text + 1 number → heatmap), which chose
heatmaps for time series, could not draw several series and did not work on
anonymized schemas.

Following the rule-based visualization recommenders (Show Me, Mackinlay 2007;
Draco, Moritz et al. 2019; the composable reporting system 2509.05721 that uses
LLM semantics + Draco rules): the LLM decides WHAT to ask, rules decide the
encoding. The server also pivots long results (time × category × value) into
series, so the UI only renders.

ChartSpec (JSON-serialisable dict)
  type        kpi | line | bar | bar_vertical | lollipop | grouped_bar | stacked_bar |
              stacked_bar_100 | doughnut | heatmap | scatter | table
  categories  x-axis labels (or heatmap x labels)
  series      [{name, values}]           (heatmap: one series of [x, y, v])
  y_categories  heatmap y labels
  value_format  percent | score | integer | decimal | money
  x_label, y_label, note
"""
import re
from datetime import date, datetime
from typing import Dict, List, Optional

MAX_CATEGORIES = 15      # bar charts: more → top N + note
MAX_SERIES = 8           # multi-series: more → top N by total
MAX_PIE = 6
SUPPORT_COL = "n_rows"   # optional sample-size column of a result
MIN_SUPPORT = 5          # fewer rows than this: the average is not reliable

_TIME_NAME = re.compile(r"(^|_)(date|day|week|month|quarter|year|period|yyyymm|ym)(_|$)", re.I)
_YEAR = re.compile(r"(^|_)year(_|$)", re.I)
_MONTH = re.compile(r"(^|_)(month|month_number|mon)(_|$)", re.I)
_QUARTER = re.compile(r"(^|_)quarter(_|$)", re.I)
_PERIOD_STR = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$|^\d{4}-?W\d{1,2}$|^\d{4}-?Q[1-4]$")
# whole words of the column name, not substrings: "total_revenue_generated" contains "rate" (live 29/11: revenue
# shown as 7657574%) and "registration" contains "ratio"
_PCT_WORDS = {"pct", "percent", "percentage", "share", "shares", "rate", "rates", "ratio", "ratios", "proportion"}
_AVG_WORDS = {"avg", "average", "mean", "score", "scores", "rate", "rates", "ratio", "ratios", "pct", "percent",
              "percentage", "share", "shares"}


def _words_of(name: str):
    return re.findall(r"[a-z]+", re.sub(r"([a-z])([A-Z])", r"\1_\2", str(name)).lower())


def _is_pct(name: str) -> bool:
    return any(w in _PCT_WORDS or w.startswith("percent") for w in _words_of(name))


def _is_avg(name: str) -> bool:
    return any(w in _AVG_WORDS or w.startswith(("percent", "average")) for w in _words_of(name))
_COUNT_NAME = re.compile(r"count|number|num_|_n$|total_|posts|mentions|transactions|customers|volume", re.I)
_BUCKET_NAME = re.compile(r"score|rating|level|bucket|bin|band|grade|stars|tier", re.I)


# ------------------------------------------------------------------ typing
def _is_num(v) -> bool:
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    try:
        float(str(v))
        return str(v).strip() != ""
    except (TypeError, ValueError):
        return False


_KEYLIKE = re.compile(r"(_key|_id|_code|_no)$|^id$", re.I)


def _col_kind(name: str, values: list) -> str:
    vals = [v for v in values if v is not None]
    if not vals:
        return "empty"
    if all(isinstance(v, (date, datetime)) for v in vals):
        return "time"
    if all(isinstance(v, str) and _PERIOD_STR.match(v.strip()) for v in vals):
        return "time"
    if _KEYLIKE.search(name):
        return "category"            # identifiers are labels, never measures
    if all(_is_num(v) for v in vals):
        nums = [float(v) for v in vals]
        if _TIME_NAME.search(name) and all(n.is_integer() for n in nums):
            return "time"
        return "number"
    return "category"


_MONTH_NAMES = {m: i + 1 for i, ms in enumerate([
    ("january", "jan", "ιανουάριος", "ιανουαρίου"), ("february", "feb", "φεβρουάριος", "φεβρουαρίου"),
    ("march", "mar", "μάρτιος", "μαρτίου"), ("april", "apr", "απρίλιος", "απριλίου"),
    ("may", "μάιος", "μαΐου", "μαιος"), ("june", "jun", "ιούνιος", "ιουνίου", "ιουνιος"),
    ("july", "jul", "ιούλιος", "ιουλίου", "ιουλιος"), ("august", "aug", "αύγουστος", "αυγούστου", "αυγουστος"),
    ("september", "sep", "sept", "σεπτέμβριος", "σεπτεμβρίου"), ("october", "oct", "οκτώβριος", "οκτωβρίου"),
    ("november", "nov", "νοέμβριος", "νοεμβρίου"), ("december", "dec", "δεκέμβριος", "δεκεμβρίου"),
]) for m in ms}


def _month_number(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return _MONTH_NAMES.get(str(v).strip().lower())


def _fmt_period(row, idx_year, idx_part, part):
    y, p = row[idx_year], row[idx_part]
    try:
        y = int(float(y))
        p = _month_number(p) if part == "month" else int(float(p))
        if p is None:
            raise ValueError
    except (TypeError, ValueError):
        return f"{y}-{p}"
    return f"{y}-{p:02d}" if part == "month" else f"{y}-Q{p}"


def _natural_key(label: str):
    """Numbers in numeric order (1, 2, ..., 10, 11, 12 — not 1, 10, 11, 12, 2), then text."""
    t = str(label)
    if re.fullmatch(r"-?\d+(\.\d+)?", t):
        return (0, float(t), "")
    return (1, 0.0, t)


def _label(v) -> str:
    if v is None or (isinstance(v, str) and v.strip().lower() in ("", "none", "null")):
        return "(none)"          # e.g. days that are not holidays; "None" on an axis looks like a bug
    if isinstance(v, (date, datetime)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def value_format(name: str, values: List[float]) -> str:
    vals = [v for v in values if v is not None]
    if _is_pct(name):
        return "percent"
    if vals and all(-1.0 <= v <= 1.0 for v in vals) and any(v != int(v) for v in vals):
        return "score"
    if vals and all(float(v).is_integer() for v in vals):
        return "integer"
    if vals and max(abs(v) for v in vals) >= 1000:
        return "money"
    return "decimal"


_UNITS = {"second": "seconds", "minute": "minutes", "hour": "hours", "day": "days", "week": "weeks"}
_UNIT_Q = re.compile(r"\bin (seconds?|minutes?|hours?|days?|weeks?)\b", re.I)


def time_unit(question: str, column: str) -> Optional[str]:
    """
    Unit of a duration KPI (07/12, held-out 2: 'Average Duration of Legal Processes 34.09' with no unit): a unit
    word in the column name ('average_duration_days', not 'per_day'), else 'in <unit>' in the question.
    """
    toks = [t.lower() for t in re.split(r"[_\W]+", column or "") if t]
    for i, t in enumerate(toks):
        u = _UNITS.get(t[:-1] if t.endswith("s") else t)
        if u and (i == 0 or toks[i - 1] != "per"):
            return u
    m = _UNIT_Q.search(question or "")
    if m:
        w = m.group(1).lower()
        return _UNITS[w[:-1] if w.endswith("s") else w]
    return None


def _humanize(col: str) -> str:
    s = re.sub(r"[_]+", " ", col).strip()
    return s[:1].upper() + s[1:] if s else col


# ------------------------------------------------------------------ main
def build_chart_spec(columns: List[str], rows: List[list], purpose: str = "comparison",
                     explicit_type: Optional[str] = None) -> Dict:
    """Returns a ChartSpec dict (see module docstring)."""
    if not rows or not columns:
        return {"type": "table", "categories": [], "series": [], "note": "No data."}

    cols = list(columns)
    data = [list(r) for r in rows]

    # optional sample-size column (added by the pipeline to averages): metadata, not a measure
    support = None
    low = [c.lower() for c in cols]
    if SUPPORT_COL in low and len(cols) > 2:
        i = low.index(SUPPORT_COL)
        support = [r[i] for r in data]
        cols = cols[:i] + cols[i + 1:]
        data = [r[:i] + r[i + 1:] for r in data]

    # 1) merge (year, month|quarter) column pairs into one period label
    # a column whose name has both words ('month_year') is already a period, not a part
    both = lambda c: _YEAR.search(c) and (_MONTH.search(c) or _QUARTER.search(c))
    iy = next((i for i, c in enumerate(cols) if _YEAR.search(c) and not both(c)), None)
    ip = next((i for i, c in enumerate(cols) if _MONTH.search(c) and not both(c)), None)
    part = "month"
    if ip is None:
        ip, part = next((i for i, c in enumerate(cols) if _QUARTER.search(c) and not both(c)), None), "quarter"
    if iy is not None and ip is not None:
        period = [_fmt_period(r, iy, ip, part) for r in data]
        keep = [i for i in range(len(cols)) if i not in (iy, ip)]
        cols = ["period"] + [cols[i] for i in keep]
        data = [[period[j]] + [data[j][i] for i in keep] for j in range(len(data))]

    kinds = [_col_kind(c, [r[i] for r in data]) for i, c in enumerate(cols)]
    times = [i for i, k in enumerate(kinds) if k == "time"]
    cats = [i for i, k in enumerate(kinds) if k == "category"]
    nums = [i for i, k in enumerate(kinds) if k == "number"]
    t = times[0] if times else None

    if not nums:
        return {"type": "table", "categories": [], "series": [], "columns": cols,
                "rows": [[_label(v) for v in r] for r in data], "note": "No numeric column to plot."}

    # 2) KPI: one row. With several numbers ("overdue_count, total_closed, share_overdue") the headline is the
    #    ratio/average if there is one, else the last number; the other numbers become its context
    #    (live 22/11: such a row was drawn as a one-point scatter)
    if len(data) == 1 and not explicit_type and not cats[1:]:
        k = next((i for i in nums if _is_pct(cols[i])), None)
        if k is None:
            k = next((i for i in nums if _is_avg(cols[i])), nums[-1])
        v = float(data[0][k])
        others = [f"{_humanize(cols[i])} {_label(data[0][i])}" for i in nums if i != k]
        return {"type": "kpi", "value": v, "label": _humanize(cols[k]),
                "context": " · ".join([_label(data[0][i]) for i in cats + times] + others),
                "value_format": value_format(cols[k], [v]), "categories": [], "series": []}

    spec: Dict = {}

    # 3) time axis
    if t is not None:
        if cats:
            spec = _pivot(cols, data, x=t, s=cats[0], v=nums[0], sort_x=True)
            spec["type"] = "line" if len(spec["categories"]) >= 3 else "grouped_bar"
        else:
            spec = _wide(cols, data, x=t, vs=nums, sort_x=True)
            spec["type"] = "line" if len(spec["categories"]) >= 3 else "bar_vertical"
        spec["x_label"] = "Period"

    # 4) two categorical dimensions + a measure
    elif len(cats) >= 2:
        a, b = cats[0], cats[1]
        na, nb = len({_label(r[a]) for r in data}), len({_label(r[b]) for r in data})
        if min(na, nb) >= 3 and max(na, nb) <= 20:
            spec = _heatmap(cols, data, x=a, y=b, v=nums[0], support=support)
        else:
            # series = the dimension with fewer values
            x, s = (a, b) if na >= nb else (b, a)
            spec = _pivot(cols, data, x=x, s=s, v=nums[0], sort_x=False)
            spec["type"] = "stacked_bar" if purpose == "composition" else "grouped_bar"

    # 5) one categorical dimension
    elif cats:
        x = cats[0]
        if len(nums) >= 2 and _mixed_measures(cols, data, nums,
                                              parts=all(_COUNT_NAME.search(cols[i]) or _is_pct(cols[i]) for i in nums)):
            # a count next to a rate (D4, 29/11: 2,527 responses and a 0.36 response rate as bars on one axis,
            # the rate invisible): one column per measure, each in its own format
            spec = _measure_scorecard(cols, data, x, nums[:4])
        elif len(nums) >= 2:
            spec = _wide(cols, data, x=x, vs=nums, sort_x=False)
            parts = all(_COUNT_NAME.search(cols[i]) or _is_pct(cols[i]) for i in nums)
            if parts and purpose in ("composition", "distribution", "comparison"):
                spec["type"] = "stacked_bar_100" if all(_is_pct(cols[i]) for i in nums) else "stacked_bar"
            else:
                spec["type"] = "grouped_bar"
        else:
            spec = _wide(cols, data, x=x, vs=nums, sort_x=False, sort_desc=True)
            vals = spec["series"][0]["values"]
            name = cols[nums[0]]
            additive = not _is_avg(name)
            is_avg = bool(_is_avg(name)) and not _is_pct(name)
            parts_of_100 = (_is_pct(name) and vals and all(v is not None and v >= 0 for v in vals)
                            and (abs(sum(vals) - 100) <= 2 or abs(sum(vals) - 1) <= 0.02))
            if (purpose == "composition" and len(vals) <= MAX_PIE
                    and ((additive and all(v is not None and v >= 0 for v in vals)) or parts_of_100)):
                spec["type"] = "doughnut"
            elif (is_avg or (_is_pct(name) and not parts_of_100)) and purpose != "composition":
                # a rate per category ("overdue share by action") is not a part of a whole: like an average,
                # its differences are what matters, so it gets the same dot plot
                # averages/scores: a dot plot on a zoomed axis shows the real differences;
                # bars must start at 0 and make 5.04 vs 5.71 look equal (Cleveland & McGill 1984)
                spec["type"] = "lollipop"
            elif purpose == "comparison" and len(vals) <= 6 and additive:
                spec["type"] = "bar_vertical"
            else:
                spec["type"] = "bar"

    # 6) numbers only
    else:
        xvals = [r[nums[0]] for r in data]
        bucket = (len(nums) >= 2 and all(_is_num(v) and float(v).is_integer() for v in xvals)
                  and len(set(xvals)) <= 20 and (purpose == "distribution" or _BUCKET_NAME.search(cols[nums[0]])))
        if bucket:
            # a score/rating/level with its count = a histogram: columns, not a scatter
            rows_sorted = sorted(data, key=lambda r: float(r[nums[0]]))
            spec = {"type": "bar_vertical", "categories": [_label(r[nums[0]]) for r in rows_sorted],
                    "series": [{"name": _humanize(cols[nums[1]]),
                                "values": [None if r[nums[1]] is None else float(r[nums[1]]) for r in rows_sorted]}],
                    "x_label": _humanize(cols[nums[0]])}
            nums = nums[1:]
        elif len(nums) >= 2:
            spec = {"type": "scatter", "categories": [],
                    "series": [{"name": f"{_humanize(cols[nums[0]])} vs {_humanize(cols[nums[1]])}",
                                "values": [[float(r[nums[0]]), float(r[nums[1]])] for r in data]}],
                    "x_label": _humanize(cols[nums[0]]), "y_label": _humanize(cols[nums[1]])}
        else:
            spec = _wide(cols, data, x=None, vs=nums, sort_x=False)
            spec["type"] = "bar_vertical"

    if explicit_type:
        spec["type"] = _coerce_explicit(explicit_type, spec)

    spec.setdefault("y_label", _humanize(cols[nums[0]]))
    spec.setdefault("x_label", _humanize(cols[cats[0]]) if cats else "")
    all_vals = [v for s in spec.get("series", []) for v in (s["values"] if spec["type"] != "heatmap"
                                                           else [p[2] for p in s["values"]])
                if isinstance(v, (int, float))]
    spec["value_format"] = value_format(cols[nums[0]], all_vals)
    return spec


def _coerce_explicit(req: str, spec: Dict) -> str:
    req = (req or "").lower()
    if req in ("pie", "doughnut") and len(spec.get("series", [])) > 1:
        return "stacked_bar"          # a pie cannot show several series honestly
    mapping = {"pie": "doughnut", "bar_horizontal": "bar", "dot": "lollipop"}
    return mapping.get(req, req)


def _wide(cols, data, x, vs, sort_x, sort_desc=False):
    rows = data
    if sort_x and x is not None:
        rows = sorted(data, key=lambda r: _natural_key(_label(r[x])))
    if sort_desc:
        rows = sorted(data, key=lambda r: -float(r[vs[0]] or 0))
    note = None
    if x is not None and len(rows) > MAX_CATEGORIES and not sort_x:
        note = f"Top {MAX_CATEGORIES} of {len(rows)} shown."
        rows = rows[:MAX_CATEGORIES]
    cats = [_label(r[x]) for r in rows] if x is not None else [str(i + 1) for i in range(len(rows))]
    series = [{"name": _humanize(cols[v]), "values": [None if r[v] is None else float(r[v]) for r in rows]}
              for v in vs]
    out = {"categories": cats, "series": series}
    if note:
        out["note"] = note
    return out


def _mixed_measures(cols, data, nums, parts: bool = False) -> bool:
    """
    Measures that cannot share one value axis: different formats, or magnitudes more than 20x apart (not for parts
    of one whole such as positive / negative / neutral shares, which may differ a lot and still stack).
    """
    fmts, mags = set(), []
    for i in nums:
        vals = [float(r[i]) for r in data if r[i] is not None]
        if not vals:
            continue
        fmts.add(value_format(cols[i], vals))
        mags.append(max(abs(v) for v in vals))
    if len(fmts) > 1:
        return True
    return not parts and len(mags) >= 2 and min(mags) > 0 and max(mags) / min(mags) > 20


def _measure_scorecard(cols, data, x, nums) -> Dict:
    """One row per category, one column per measure (ranked by the first measure)."""
    rows = sorted(data, key=lambda r: (r[nums[0]] is None, -float(r[nums[0]] or 0)))
    series = []
    for i in nums:
        vals = [None if r[i] is None else float(r[i]) for r in rows]
        series.append({"name": _humanize(cols[i]), "metric": _humanize(cols[i]), "values": vals,
                       "value_format": value_format(cols[i], [v for v in vals if v is not None]),
                       "purpose": "comparison", "display": "heat" if _is_avg(cols[i]) else "bar"})
    return {"type": "scorecard", "categories": [_label(r[x]) for r in rows], "series": series,
            "value_format": series[0]["value_format"], "x_label": _humanize(cols[x]), "y_label": series[0]["metric"]}


def _pivot(cols, data, x, s, v, sort_x):
    xs, ss, cell = [], [], {}
    for r in data:
        xl, sl = _label(r[x]), _label(r[s])
        if xl not in xs:
            xs.append(xl)
        if sl not in ss:
            ss.append(sl)
        cell[(xl, sl)] = None if r[v] is None else float(r[v])
    if sort_x:
        xs.sort(key=_natural_key)
    note = None
    if len(ss) > MAX_SERIES:
        totals = {sl: sum(abs(cell.get((xl, sl)) or 0) for xl in xs) for sl in ss}
        ss = sorted(ss, key=lambda k: -totals[k])[:MAX_SERIES]
        note = f"Top {MAX_SERIES} series shown."
    series = [{"name": sl, "values": [cell.get((xl, sl)) for xl in xs]} for sl in ss]
    out = {"categories": xs, "series": series, "series_label": _humanize(cols[s])}
    if note:
        out["note"] = note
    return out


def _heatmap(cols, data, x, y, v, support=None):
    xs = sorted({_label(r[x]) for r in data}, key=_natural_key)
    ys = sorted({_label(r[y]) for r in data}, key=_natural_key)
    pts = []
    for i, r in enumerate(data):
        pt = [xs.index(_label(r[x])), ys.index(_label(r[y])), None if r[v] is None else float(r[v])]
        if support is not None and _is_num(support[i]):
            pt.append(int(float(support[i])))    # 4th value: rows behind this cell
        pts.append(pt)
    return {"type": "heatmap", "categories": xs, "y_categories": ys,
            "series": [{"name": _humanize(cols[v]), "values": pts}],
            "x_label": _humanize(cols[x]), "y_label": _humanize(cols[y])}


def _n(v):
    """
    A value as the narrator should read it: whole numbers without '.0' ("160", not "160.0") and other values
    rounded (0.054, 554.98), so insights do not repeat database precision such as 0.0539063. The grounding
    check accepts rounded numbers, so nothing else changes.
    """
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return v
    if float(v).is_integer():
        return int(v)
    return round(v, 2) if abs(v) >= 1 else round(v, 3)


def summarize_spec(spec: Dict, max_points: int = 40) -> str:
    """Compact text of what the chart shows — fed to the narrator for title/insight."""
    t = spec.get("type")
    if t == "kpi":
        return f"KPI {spec.get('label')}: {_n(spec.get('value'))} {spec.get('context', '')}"
    lines = [f"Chart type: {t}. X: {spec.get('x_label', '')}. Y: {spec.get('y_label', '')}."]
    cats = spec.get("categories", [])
    if t == "heatmap":
        ys = spec.get("y_categories", [])
        pts = [p for p in spec["series"][0]["values"] if p[2] is not None
               and (len(p) < 4 or p[3] >= MIN_SUPPORT)]        # unreliable cells are not narrated
        for p in pts[:max_points]:
            lines.append(f"  {cats[p[0]]} / {ys[p[1]]}: {_n(p[2])}")
        if pts:
            hi, lo = max(pts, key=lambda p: p[2]), min(pts, key=lambda p: p[2])
            lines.append("COMPUTED FACTS (use these for every highest/lowest/best/worst claim):")
            lines.append(f"  overall highest: {cats[hi[0]]} / {ys[hi[1]]} = {_n(hi[2])}; lowest: {cats[lo[0]]} / {ys[lo[1]]} = {_n(lo[2])}")
            for i, c in enumerate(cats):
                col = [p for p in pts if p[0] == i]
                if len(col) >= 2:
                    h, l = max(col, key=lambda p: p[2]), min(col, key=lambda p: p[2])
                    lines.append(f"  {c}: highest {ys[h[1]]} = {_n(h[2])}, lowest {ys[l[1]]} = {_n(l[2])}")
            for i, y in enumerate(ys):
                row = [p for p in pts if p[1] == i]
                if len(row) >= 2:
                    h, l = max(row, key=lambda p: p[2]), min(row, key=lambda p: p[2])
                    lines.append(f"  {y}: highest {cats[h[0]]} = {_n(h[2])}, lowest {cats[l[0]]} = {_n(l[2])}")
    elif t == "scatter":
        lines.append(f"  {len(spec['series'][0]['values'])} points")
    else:
        for s in spec.get("series", []):
            pairs = [f"{c}={_n(v)}" for c, v in zip(cats, s["values"])][:max_points]
            lines.append(f"  {s['name']}: " + ", ".join(pairs))
            known = [(c, v) for c, v in zip(cats, s["values"]) if isinstance(v, (int, float))
                     and c != spec.get("partial_period")]       # an incomplete last month is not a "low"
            if len(known) >= 2:
                h, l = max(known, key=lambda x: x[1]), min(known, key=lambda x: x[1])
                lines.append(f"  COMPUTED FACTS for {s['name']}: highest {h[0]} = {_n(h[1])}, lowest {l[0]} = {_n(l[1])}")
    if spec.get("note"):
        lines.append(f"  Note: {spec['note']}")
    return "\n".join(lines)
