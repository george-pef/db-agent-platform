"""
Deterministic repair of MySQL error 1055 (ONLY_FULL_GROUP_BY) — 07/12.

A query that selects (or orders by) a non-aggregated expression that is not in its GROUP BY is rejected by MySQL.
The LLM fixer often fails on it twice (held-out 2 dashboards: 'trend of Outstanding Balance per month' after the
MONTH-WITHOUT-YEAR fix selected YEAR(date) but grouped by the month only -> 'No answer produced'; same failure seen
in D6 on 30/11). Standard SQL requires every non-aggregated select expression in the GROUP BY, so the repair adds
the missing ones: an expression that depends only on columns already grouped is left alone (MySQL accepts it), an
aggregate, a window function, a literal or a reference to a select alias is never added.
"""
from typing import Optional, Set

import sqlglot
from sqlglot import exp


def _norm(e) -> str:
    return e.sql(dialect="mysql").lower().replace("`", "")


def _col_key(c: exp.Column) -> str:
    return f"{c.table.lower()}.{c.name.lower()}" if c.table else c.name.lower()


def _needs_group(e, grouped: Set[str], grouped_cols: Set[str], grouped_names: Set[str]) -> bool:
    if e is None or isinstance(e, (exp.Literal, exp.Star, exp.Null, exp.Boolean)):
        return False
    if e.find(exp.AggFunc) or e.find(exp.Window) or e.find(exp.Subquery):
        return False
    if _norm(e) in grouped:
        return False
    cols = list(e.find_all(exp.Column)) if not isinstance(e, exp.Column) else [e]
    if not cols:
        return False
    # MySQL accepts an expression of grouped columns only (YEAR(d.date_key) when d.date_key is grouped)
    return not all(_col_key(c) in grouped_cols or c.name.lower() in grouped_names for c in cols)


def add_missing_group_by(sql: str) -> Optional[str]:
    """The query with the missing GROUP BY expressions added, or None when nothing could be added."""
    try:
        tree = sqlglot.parse_one(sql, read="mysql")
    except Exception:
        return None
    changed = False
    for sel in tree.find_all(exp.Select):
        group = sel.args.get("group")
        if not group:
            continue
        aliases = {e.alias.lower(): e.this for e in sel.expressions if isinstance(e, exp.Alias) and e.alias}
        grouped, grouped_cols, grouped_names = set(), set(), set()
        for g in group.expressions:
            target = aliases.get(g.name.lower()) if isinstance(g, exp.Column) and not g.table else None
            for x in (g, target):
                if x is None:
                    continue
                grouped.add(_norm(x))
                if isinstance(x, exp.Column):
                    grouped_cols.add(_col_key(x))
                    if not x.table:
                        grouped_names.add(x.name.lower())
        candidates = []
        for e in sel.expressions:
            candidates.append(e.this if isinstance(e, exp.Alias) else e)
        order = sel.args.get("order")
        for o in (order.expressions if order else []):
            x = o.this if isinstance(o, exp.Ordered) else o
            if isinstance(x, exp.Column) and not x.table and x.name.lower() in aliases:
                continue                                  # ORDER BY an output name
            if isinstance(x, exp.Literal):
                continue                                  # ORDER BY 1
            candidates.append(x)
        for c in candidates:
            if _needs_group(c, grouped, grouped_cols, grouped_names):
                group.append("expressions", c.copy())
                grouped.add(_norm(c))
                changed = True
    return tree.sql(dialect="mysql") if changed else None


def is_group_by_error(error: str) -> bool:
    e = (error or "").lower()
    return "1055" in e or "only_full_group_by" in e
