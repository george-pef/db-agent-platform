"""
Deterministic semantic checks on a generated SQL query — Project 2.

Runs BEFORE execution, without an LLM. Each check reads the column metadata of
the documentation (data_type, business_name), not the raw column names, so it
works the same on the real schema (Condition A) and on the anonymized one
(Condition B2: `column_N`). If a check fires, the refiner sends the message back
to the SQL fixer as if it were a database error (grounded correction).

Checks
  1. DATE-TYPE   an INTEGER date key compared with a 'YYYY-MM-DD' string
                 (MySQL turns '2026-01-01' into 2026 -> filter matches nothing).
  2. SEMI-ADDITIVE  SUM() over an account-balance column although the question
                 is not about balances (Kimball: balances are semi-additive —
                 summing them over transactions/dates is meaningless).
  3. FISCAL      a fiscal-year/quarter column used although the question does
                 not say "fiscal" (calendar year is the default reading).
  4. CHASM-TRAP  two tables on the MANY side of the same table are joined
                 through it (or directly on their shared foreign key), e.g.
                 fact_post_aspect -> dim_brand <- fact_post. Every row of one
                 is repeated for every row of the other, so COUNT/SUM/AVG are
                 inflated. Fix: drill-across (aggregate each fact separately)
                 or join them on their own documented key.
  5. FAN-TRAP    an additive aggregate (SUM/AVG/COUNT of a column, not DISTINCT)
                 over a column of a table that is on the ONE side of a joined
                 table, e.g. AVG(fact_post.sentiment_score) after joining
                 fact_post_aspect: posts with 3 aspects count 3 times.
  6. DOC-AGGREGATION  AVG() over a column whose documentation states how it must
                 be aggregated ("do NOT average", "recompute ...", "weighted ...",
                 e.g. a daily percentage or a daily average): the documented rule
                 is sent back to the fixer (Kimball: non-additive facts).
  7. MONTH-WITHOUT-YEAR  a monthly trend grouped by month name/number only, which
                 merges the same month of different years.
  Checks 4-5 follow Snowflake Cortex Analyst's granularity graph (additive aggregates
  only at the lowest-granularity node; converging many->one edges = chasm).
  Cardinality comes from the documented relationships (source = many,
  target = one), so the checks also work on Condition B2.
"""
import re
from typing import Dict, Iterable, List, Optional, Tuple

_IDENT = r"`?[A-Za-z_][A-Za-z0-9_]*`?"
_COLREF = rf"(?:{_IDENT}\s*\.\s*)?{_IDENT}"
_DATE_LIT = r"'\d{4}-\d{2}(?:-\d{2})?(?:[ T][0-9:.]+)?'"
_SQL_WORDS = {"on", "where", "join", "inner", "left", "right", "full", "cross", "group",
              "order", "limit", "having", "union", "as", "using", "natural", "straight_join"}
# An alias can never be one of these words ("FROM a JOIN b" must not read JOIN as a's alias).
_KEYWORD_LOOKAHEAD = r"(?:" + "|".join(sorted(_SQL_WORDS, key=len, reverse=True)) + r")\b"


def _clean(name: str) -> str:
    return name.replace("`", "").strip()


def _aliases(sql: str) -> Dict[str, str]:
    """alias/table name (lower) -> real table name, from FROM/JOIN clauses."""
    out = {}
    for m in re.finditer(rf"\b(?:FROM|JOIN)\s+({_IDENT})(?:\s+(?:AS\s+)?(?!{_KEYWORD_LOOKAHEAD})({_IDENT}))?", sql, re.I):
        table = _clean(m.group(1))
        out[table.lower()] = table
        alias = m.group(2)
        if alias and _clean(alias).lower() not in _SQL_WORDS:
            out[_clean(alias).lower()] = table
    return out


class _Columns:
    """Lookup of documented columns by (table, column)."""

    def __init__(self, columns: Iterable):
        self.by_key = {}
        self.by_name = {}
        for c in columns:
            self.by_key[(c.table_name.lower(), c.column_name.lower())] = c
            self.by_name.setdefault(c.column_name.lower(), []).append(c)

    def resolve(self, ref: str, aliases: Dict[str, str]):
        ref = _clean(re.sub(r"\s+", "", ref))
        if "." in ref:
            qual, col = ref.split(".", 1)
            table = aliases.get(qual.lower(), qual)
            return self.by_key.get((table.lower(), col.lower()))
        # bare column: pick the one that belongs to a table used in the query
        tables = {t.lower() for t in aliases.values()}
        cands = [c for c in self.by_name.get(ref.lower(), []) if c.table_name.lower() in tables]
        return cands[0] if len(cands) == 1 else None


def _label(c) -> str:
    return f"{c.table_name}.{c.column_name}" + (f" [{c.business_name}]" if c.business_name else "")


def _is_integer(c) -> bool:
    return "INT" in (c.data_type or "").upper()


def _text(c) -> str:
    return f"{c.column_name} {c.business_name}".lower()


def _date_dimension(col, relationships) -> Optional[Tuple[str, str]]:
    for r in relationships or []:
        if (r.source_table.lower() == col.table_name.lower()
                and r.source_column.lower() == col.column_name.lower()):
            return r.target_table, r.target_column
    return None


def check_date_types(sql, cols: _Columns, aliases, relationships=None) -> List[str]:
    issues, seen = [], set()
    patterns = [
        rf"({_COLREF})\s*(?:=|<>|!=|<=|>=|<|>)\s*{_DATE_LIT}",
        rf"({_COLREF})\s+(?:NOT\s+)?BETWEEN\s+{_DATE_LIT}",
        rf"{_DATE_LIT}\s*(?:=|<>|!=|<=|>=|<|>)\s*({_COLREF})",
    ]
    for p in patterns:
        for m in re.finditer(p, sql, re.I):
            c = cols.resolve(m.group(1), aliases)
            if c is None or not _is_integer(c) or (c.table_name, c.column_name) in seen:
                continue
            seen.add((c.table_name, c.column_name))
            hint = ""
            dim = _date_dimension(c, relationships)
            if dim:
                hint = (f" Join {dim[0]} on {c.table_name}.{c.column_name} = {dim[0]}.{dim[1]} "
                        f"and filter on its year / quarter / month columns.")
            issues.append(
                f"DATE-TYPE: {_label(c)} is an INTEGER key ({c.data_type}, e.g. 20260101), but the "
                f"query compares it with a 'YYYY-MM-DD' string. MySQL converts that string to a "
                f"number like 2026, so the filter silently matches nothing.{hint} "
                f"Alternatively compare with integers such as 20260101 AND 20261231.")
    return issues


_BALANCE = re.compile(r"\bbalance")
_AMOUNT = re.compile(r"amount|\bvalue\b")


# one snapshot per entity, or one value per period: summing balances is then legitimate
_ONE_SNAPSHOT = re.compile(r"\bMAX\s*\(|\bROW_NUMBER\b|\bRANK\s*\(|_key\s*=\s*\d{6,8}\b|"
                           r"\b(date|day)\w*\s*=\s*'?\d{4}-?\d{2}-?\d{2}", re.I)
_TIME_GROUP = re.compile(r"\bGROUP\s+BY\b[^;]*\b(date|month|year|quarter|period|week|day)\w*", re.I)


def check_semi_additive_over_time(sql, cols: _Columns, aliases) -> List[str]:
    """
    The user asks about balances, but SUM adds the balance of every snapshot or payment over time
    (Phase 7, 22/11: "total outstanding balance" summed the balance after each of 42,277 loan payments:
    4,018M instead of 252M for the latest balance of each loan). Kimball: balances add up across accounts
    at ONE point in time, never across time.
    """
    if _ONE_SNAPSHOT.search(sql) or _TIME_GROUP.search(sql):
        return []
    issues = []
    for m in re.finditer(rf"\bSUM\s*\(\s*(?:DISTINCT\s+)?({_COLREF})\s*\)", sql, re.I):
        c = cols.resolve(m.group(1), aliases)
        if c is not None and _BALANCE.search(_text(c)):
            issues.append(
                f"SEMI-ADDITIVE OVER TIME: SUM({c.table_name}.{c.column_name}) adds the balance "
                f"[{c.business_name}] of EVERY row over time, so the same money is counted once per "
                f"snapshot/payment. Add balances at ONE point in time only: keep the latest row per account "
                f"(e.g. join to SELECT account_key, MAX(<date or sequence>) ... GROUP BY account_key), or "
                f"report the balance per period (GROUP BY the period) or as an AVG.")
    return issues


def check_semi_additive(sql, question, cols: _Columns, aliases) -> List[str]:
    if _BALANCE.search(question.lower()):
        # the user asks about balances: summing across accounts is fine, summing across time is not
        return check_semi_additive_over_time(sql, cols, aliases)
    issues = []
    for m in re.finditer(rf"\bSUM\s*\(\s*(?:DISTINCT\s+)?({_COLREF})\s*\)", sql, re.I):
        c = cols.resolve(m.group(1), aliases)
        if c is not None and _BALANCE.search(_text(c)):
            amounts = sorted(f"{o.table_name}.{o.column_name} [{o.business_name}]"
                             for o in cols.by_key.values()
                             if o.table_name == c.table_name and _AMOUNT.search(_text(o))
                             and not _BALANCE.search(_text(o)))
            issues.append(
                f"SEMI-ADDITIVE: SUM({c.table_name}.{c.column_name}) adds up an account BALANCE "
                f"[{c.business_name}]. A balance is a snapshot, not an amount that flowed; summing it "
                f"over transactions or dates measures nothing. The question does not ask about "
                f"balances. 'Volume' / 'total' / 'value' of events = SUM of the money amount of each "
                f"event (not COUNT)."
                + (f" Money amount column(s) in the same table: {', '.join(amounts)}." if amounts else ""))
    return issues


_FISCAL = re.compile(r"\bfiscal")


def check_fiscal(sql, question, cols: _Columns, aliases) -> List[str]:
    if _FISCAL.search(question.lower()):
        return []
    issues, seen = [], set()
    for m in re.finditer(_COLREF, sql):
        c = cols.resolve(m.group(0), aliases)
        if c is None or not _FISCAL.search(_text(c)) or (c.table_name, c.column_name) in seen:
            continue
        seen.add((c.table_name, c.column_name))
        calendar = [o for o in cols.by_key.values()
                    if o.table_name == c.table_name and not _FISCAL.search(_text(o))
                    and re.search(r"\b(year|quarter)\b", _text(o))]
        alt = ", ".join(sorted(f"{o.table_name}.{o.column_name} [{o.business_name}]" for o in calendar))
        issues.append(
            f"FISCAL: {_label(c)} is a FISCAL period, but the question does not mention 'fiscal'. "
            f"'In 2025', 'Q1', 'each year' mean the CALENDAR period."
            + (f" Use the calendar column(s): {alt}." if alt else ""))
    return issues


def _scopes(sql: str) -> List[str]:
    """
    Splits a query into its SELECT scopes: every parenthesised sub-SELECT (also
    CTE bodies) becomes its own scope and is replaced by a placeholder in the
    enclosing one. Joins are only meaningful inside one scope — joining two
    already-aggregated subqueries is exactly the correct drill-across pattern.
    """
    scopes, text = [], sql
    while True:
        m = None
        for m_ in re.finditer(r"\(\s*SELECT\b", text, re.I):
            m = m_                       # innermost-last: take the last opening
        if m is None:
            break
        depth, end = 0, None
        for i in range(m.start(), len(text)):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end is None:
            break
        scopes.append(text[m.start() + 1:end])
        text = text[:m.start()] + " __subquery__ " + text[end + 1:]
    scopes.append(text)
    return scopes


def _scope_aliases(scope: str) -> Dict[str, str]:
    """alias (lower) -> table, keeping each alias as its own node (role-playing dims)."""
    out = {}
    for m in re.finditer(rf"\b(?:FROM|JOIN)\s+({_IDENT})(?:\s+(?:AS\s+)?(?!{_KEYWORD_LOOKAHEAD})({_IDENT}))?", scope, re.I):
        table = _clean(m.group(1))
        alias = m.group(2)
        if alias and _clean(alias).lower() not in _SQL_WORDS:
            out[_clean(alias).lower()] = table
        else:
            out[table.lower()] = table
    return out


def _summary_of(cols: _Columns, ta: str, tb: str):
    """(summary_table, detailed_table) when the documentation describes one as aggregated from the other."""
    for s_, d_ in ((ta, tb), (tb, ta)):
        text_ = " ".join(getattr(c, "description", "") or getattr(c, "business_description", "") or ""
                         for (t, _), c in cols.by_key.items() if t == s_.lower())
        if re.search(rf"(pre-?aggregated|aggregated|summary)\b[^.]{{0,40}}\b(from|of)\s+{re.escape(d_)}\b", text_, re.I):
            return s_, d_
    return None


def check_join_traps(sql, cols: _Columns, relationships) -> List[str]:
    if not relationships:
        return []
    # documented many -> one edges: (many_table, many_col, one_table, one_col)
    rels = {(r.source_table.lower(), r.source_column.lower(),
             r.target_table.lower(), r.target_column.lower()): r for r in relationships}
    fk_target = {(r.source_table.lower(), r.source_column.lower()): r.target_table.lower()
                 for r in relationships}
    direct = {}
    for r in relationships:
        for a, b in ((r.source_table, r.target_table), (r.target_table, r.source_table)):
            direct.setdefault((a.lower(), b.lower()), r)

    issues, seen = [], set()
    eq = re.compile(rf"(?<![\w.`])({_IDENT})\s*\.\s*({_IDENT})\s*=\s*({_IDENT})\s*\.\s*({_IDENT})")
    for scope in _scopes(sql):
        aliases = _scope_aliases(scope)
        if len(aliases) < 2:
            continue
        many_to_one = {}                 # alias -> set(aliases it points to, many->one)
        pairs = []                       # (many_alias_1, many_alias_2, via_label)
        for m in eq.finditer(scope):
            qa_, ca, qb, cb = (_clean(g).lower() for g in m.groups())
            if qa_ not in aliases or qb not in aliases or qa_ == qb:
                continue
            ta, tb = aliases[qa_].lower(), aliases[qb].lower()
            if (ta, ca, tb, cb) in rels:
                many_to_one.setdefault(qa_, set()).add(qb)
            elif (tb, cb, ta, ca) in rels:
                many_to_one.setdefault(qb, set()).add(qa_)
            elif ((ta, ca) in fk_target and fk_target[(ta, ca)] == fk_target.get((tb, cb))):
                # joined directly on a shared foreign key (e.g. both brand_key)
                pairs.append((qa_, qb, f"their shared key {aliases[qa_]}.{ca} = {aliases[qb]}.{cb}"))

        def reaches(a, b, seen_=None):
            seen_ = seen_ or set()
            for nxt in many_to_one.get(a, ()):
                if nxt == b or (nxt not in seen_ and reaches(nxt, b, seen_ | {nxt})):
                    return True
            return False

        incoming = {}
        for src, targets in many_to_one.items():
            for t in targets:
                incoming.setdefault(t, set()).add(src)
        for one, srcs in incoming.items():
            srcs = sorted(srcs)
            for i in range(len(srcs)):
                for j in range(i + 1, len(srcs)):
                    pairs.append((srcs[i], srcs[j], f"{aliases[one]}"))

        for a, b, via in pairs:
            if reaches(a, b) or reaches(b, a):
                continue                 # a chain (many->one->...), not a fan
            ta, tb = aliases[a], aliases[b]
            key = tuple(sorted((ta.lower(), tb.lower())))
            if key in seen:
                continue
            seen.add(key)
            r = direct.get((ta.lower(), tb.lower()))
            summary = _summary_of(cols, ta, tb)
            if summary:
                # live 22/11: the fixer kept both tables and wrote a convoluted join that returned no rows
                fix = (f" {summary[0]} is a pre-aggregated summary of {summary[1]}: never combine the two. "
                       f"Compute the answer from {summary[1]} alone (counts with COUNT(*), shares as "
                       f"100 * SUM(<condition>) / COUNT(*)), grouped by the requested dimensions.")
            elif r is not None:
                fix = (f" These two tables have their OWN documented relationship: join them directly on "
                       f"{r.source_table}.{r.source_column} = {r.target_table}.{r.target_column}.")
            else:
                fix = (f" If the question needs only one of them, use only that one. If it needs both, "
                       f"aggregate each one in its own subquery grouped by the shared dimension, then "
                       f"join the aggregated subqueries (drill-across).")
            issues.append(
                f"CHASM-TRAP: {ta} and {tb} are both on the MANY side and are joined only through {via}. "
                f"Every {ta} row is repeated for every {tb} row with the same key, so COUNT/SUM/AVG "
                f"are multiplied and wrong.{fix}")

        # FAN-TRAP: additive aggregate over a column of a coarser (ONE-side) table
        for m in re.finditer(rf"\b(SUM|AVG|COUNT)\s*\(\s*(?!DISTINCT\b)({_COLREF})\s*\)", scope, re.I):
            ref = _clean(re.sub(r"\s+", "", m.group(2)))
            if "." in ref:
                qual, colname = ref.split(".", 1)
                qual = qual.lower()
            else:
                owners = [a for a, t in aliases.items() if (t.lower(), ref.lower()) in cols.by_key]
                if len(owners) != 1:
                    continue
                qual, colname = owners[0], ref
            if qual not in incoming or qual not in aliases:
                continue
            finer = sorted(aliases[a] for a in incoming[qual])
            key = ("fan", aliases[qual].lower(), colname.lower())
            if key in seen:
                continue
            seen.add(key)
            agg = m.group(1).upper()
            issues.append(
                f"FAN-TRAP: {agg}({aliases[qual]}.{colname}) aggregates a column of {aliases[qual]}, but "
                f"{aliases[qual]} is joined to the finer-grained table(s) {', '.join(finer)} (many rows per "
                f"{aliases[qual]} row), so each {aliases[qual]} value is repeated and the {agg} is weighted "
                f"wrongly. Aggregate {aliases[qual]} on its own (subquery / no join to {', '.join(finer)}), "
                f"use COUNT(DISTINCT ...) for counting {aliases[qual]} rows, or aggregate a column of the "
                f"finest table instead.")
    return issues


_AGG_RULE = re.compile(r"do not average|weight(?:ed)? by|recompute|over a period (?:do not|use|recompute)", re.I)


def check_doc_aggregation(sql, cols: _Columns, aliases) -> List[str]:
    issues, seen = [], set()
    for m in re.finditer(rf"\bAVG\s*\(\s*(?:DISTINCT\s+)?({_COLREF})\s*\)", sql, re.I):
        c = cols.resolve(m.group(1), aliases)
        if c is None or (c.table_name, c.column_name) in seen:
            continue
        desc = c.business_description or ""
        if not _AGG_RULE.search(desc):
            continue
        seen.add((c.table_name, c.column_name))
        issues.append(
            f"DOC-AGGREGATION: AVG({c.table_name}.{c.column_name}) [{c.business_name}] averages a value that "
            f"is already a ratio/average per row, and its documentation says how to aggregate it: "
            f"\"{desc}\" Follow that rule (e.g. recompute the ratio from the summed counts, or weight by the "
            f"row count), or compute it from the detailed table instead.")
    return issues


_TREND_Q = re.compile(r"\b(trend|over time|per month|monthly|each month|by month|month by month|evolv|changed)\b", re.I)
_SEASONAL_Q = re.compile(r"\b(season|month of (the )?year|which month|typical month|calendar month)\b", re.I)


def check_month_without_year(sql, question, cols: _Columns, aliases) -> List[str]:
    if not _TREND_Q.search(question or "") or _SEASONAL_Q.search(question or ""):
        return []
    g = re.search(r"\bGROUP\s+BY\b(.*?)(?:\bORDER\s+BY\b|\bHAVING\b|\bLIMIT\b|\)\s*$|$)", sql, re.I | re.S)
    if not g:
        return []
    group = g.group(1)
    # aliases of SELECT expressions that already carry the year ("DATE_FORMAT(d, '%Y-%m') AS month")
    for m in re.finditer(r"(DATE_FORMAT\s*\([^)]*%Y[^)]*\)|YEAR\s*\([^)]*\)|YEARWEEK\s*\([^)]*\)|"
                         r"EXTRACT\s*\(\s*YEAR_MONTH[^)]*\)|CONCAT\s*\([^)]*YEAR[^)]*\))\s+AS\s+`?(\w+)`?", sql, re.I):
        if re.search(rf"\b{re.escape(m.group(2))}\b", group, re.I):
            return []
    if re.search(r"\byear\b|%Y|YEAR\s*\(|YEARWEEK|EXTRACT\s*\(\s*YEAR_MONTH|date_key\b|full_date\b", group, re.I):
        return []
    for ref in re.findall(_COLREF, group):
        c = cols.resolve(ref, aliases)
        label = f"{ref} {c.business_name if c else ''}".lower()
        if re.search(r"month", label) or re.search(r"\bMONTH\s*\(", group, re.I):
            return [("MONTH-WITHOUT-YEAR: the question asks for a trend over time, but the query groups by the "
                     "month only (name or number) without the year, so the same month of different years is "
                     "merged into one point. Group by year AND month (e.g. DATE_FORMAT(date, '%Y-%m'), or the "
                     "date dimension's year and month number) and order chronologically.")]
    if re.search(r"\bMONTH\s*\(|MONTHNAME\s*\(", group, re.I):
        return [("MONTH-WITHOUT-YEAR: the question asks for a trend over time, but the query groups by MONTH() "
                 "without the year. Group by year AND month (DATE_FORMAT(date, '%Y-%m')) and order chronologically.")]
    return []


# ---------------------------------------------------------------- held-out checks (24/11)
# Error types found on the held-out questions (none of them raises a database error):
_JOIN_CLAUSE = re.compile(
    rf"(?P<kind>\b(?:INNER\s+|LEFT\s+(?:OUTER\s+)?|RIGHT\s+(?:OUTER\s+)?|CROSS\s+)?JOIN)\s+(?P<table>{_IDENT})"
    rf"(?:\s+(?:AS\s+)?(?!{_KEYWORD_LOOKAHEAD})(?P<alias>{_IDENT}))?\s+ON\s+(?P<on>.*?)"
    r"(?=\b(?:INNER\s+|LEFT\s+|RIGHT\s+|FULL\s+|CROSS\s+)?JOIN\b|\bWHERE\b|\bGROUP\s+BY\b|\bORDER\s+BY\b|\bHAVING\b|\bLIMIT\b|\bUNION\b|$)",
    re.I | re.S)
_AGG_CALL = re.compile(r"^\s*(?:COUNT|SUM|AVG|MIN|MAX|ROUND|COALESCE|IFNULL|CAST)\s*\(", re.I)
_BREAKDOWN_Q = re.compile(r"\b(per|each|every)\b", re.I)
_RATIO_Q = re.compile(r"\b(average|avg|mean|ratio|rate|share|percent(?:age)?)\b[^?]{0,40}\bper\b|\bper\s+(cent|capita)\b", re.I)
_WHICH_Q = re.compile(r"\b(which|who|whose|what)\b", re.I)


def check_unused_joins(sql, cols: _Columns, relationships=None) -> List[str]:
    """
    UNUSED-JOIN: an INNER JOIN whose table is never used outside its own ON clause. It adds nothing to the
    answer, but it removes every row without a match (held-out H10: a join to branches dropped the 60% of
    transactions that have no branch, and the 'share of digital transactions' was computed on the rest).
    """
    issues = []
    for scope in _scopes(sql):
        for m in _JOIN_CLAUSE.finditer(scope):
            if re.match(r"(LEFT|RIGHT|CROSS)", m.group("kind").strip(), re.I):
                continue
            table = _clean(m.group("table"))
            alias = _clean(m.group("alias") or table)
            tables_in_scope = [v.lower() for v in _scope_aliases(scope).values()]
            if tables_in_scope.count(table.lower()) > 1:
                continue                    # self-join: usually the filter itself ("managers who manage someone")
            # only a dimension reached on the ONE side of a documented relationship: joining a table on the MANY
            # side without using it is usually a deliberate existence filter
            one_side = {(r.target_table.lower(), r.target_column.lower()) for r in (relationships or [])}
            on_cols = re.findall(rf"(?<![\w.]){re.escape(alias)}\s*\.\s*({_IDENT})", m.group("on"), re.I)
            if relationships and not any((table.lower(), _clean(c).lower()) in one_side for c in on_cols):
                continue
            rest = scope[:m.start("on")] + scope[m.end("on"):]
            rest = rest.replace(m.group(0)[:m.start("on") - m.start()], " ", 1)   # drop "JOIN t AS a ON"
            if re.search(rf"(?<![\w.]){re.escape(alias)}\s*\.", rest, re.I):
                continue
            own_cols = {c for (t, c) in cols.by_key if t == table.lower()}
            others = {c for (t, c) in cols.by_key if t != table.lower()
                      and t in {v.lower() for v in _scope_aliases(scope).values()}}
            bare = {w.lower() for w in re.findall(r"(?<![\w.])([A-Za-z_][A-Za-z0-9_]*)(?![\w.(])", rest)}
            if bare & (own_cols - others):
                continue                    # an unqualified column of this table is used
            issues.append(
                f"UNUSED-JOIN: {table} is joined but none of its columns is used. An INNER JOIN also removes every "
                f"row that has no matching {table} row, so the result silently loses rows. Remove this join "
                f"(keep only the tables the answer needs).")
    return issues


def _select_list(scope: str) -> List[str]:
    m = re.search(r"\bSELECT\s+(?:DISTINCT\s+)?(.*?)\bFROM\b", scope, re.I | re.S)
    if not m:
        return []
    items, depth, cur = [], 0, ""
    for ch in m.group(1):
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth == 0:
            items.append(cur); cur = ""
        else:
            cur += ch
    return [i.strip() for i in items + [cur] if i.strip()]


def check_unlabeled_groups(sql) -> List[str]:
    """
    UNLABELED-GROUPS: the outer query groups rows but selects only aggregates, so it returns one unlabeled row
    per group (held-out H13: 'customers with more than one account' returned 1,000 rows of '1', and the answer
    reported the row count).
    """
    outer = _scopes(sql)[-1]
    if not re.search(r"\bGROUP\s+BY\b", outer, re.I):
        return []
    items = _select_list(outer)
    if items and all(_AGG_CALL.match(i) for i in items):
        return ["UNLABELED-GROUPS: the query groups the rows (GROUP BY) but selects only aggregates, so it returns "
                "one unlabeled row per group. If the question asks for ONE number (e.g. how many customers have "
                "more than one account), count the groups in an outer query: SELECT COUNT(*) FROM (SELECT ... "
                "GROUP BY ... HAVING ...) t. If it asks for a breakdown, also select the grouping column."]
    return []


_UNWANTED_Q = re.compile(r"\b(?:not|no|without)\s+(?:per|by|broken down by|grouped by)\s+(\w+)", re.I)


def check_breakdown_unwanted(sql, question) -> List[str]:
    """
    BREAKDOWN-UNWANTED: the question rules a grouping out ("want total, not per city", a correction after
    'Wrong', 30/11) but the query still groups by it.
    """
    m = _UNWANTED_Q.search(question)
    g = re.search(r"\bGROUP\s+BY\b(.*?)(\bORDER\b|\bHAVING\b|\bLIMIT\b|$)", sql, re.I | re.S)
    if m and g and re.search(rf"{re.escape(m.group(1)[:5])}", g.group(1), re.I):
        return [f"BREAKDOWN-UNWANTED: the question says not per {m.group(1)}, but the query groups by it. Remove that "
                f"GROUP BY and return the single total."]
    return []


def check_breakdown_missing(sql, question) -> List[str]:
    """BREAKDOWN-MISSING: 'per/each X' in the question but no grouping (held-out H7: one total of 10,000)."""
    if not _BREAKDOWN_Q.search(question) or _RATIO_Q.search(question) or _UNWANTED_Q.search(question):
        return []
    if re.search(r"\bGROUP\s+BY\b|\bPARTITION\s+BY\b", sql, re.I):
        return []
    return ["BREAKDOWN-MISSING: the question asks for a breakdown (per / each ...) but the query has no GROUP BY, "
            "so it returns a single total. Group by the requested attribute and select it."]


_YEAR_Q = re.compile(r"\b(19[5-9]\d|20\d\d)\b")


def check_year_missing(sql, question) -> List[str]:
    """
    YEAR-MISSING (05/12, development errors of Condition C: 'top 5 branches in 2025', 'fees in 2026' answered over all
    years): the question names a year but the year appears nowhere in the query. Any form counts as present:
    YEAR(...) = 2025, '2025-01-01', BETWEEN 20250101 AND 20251231.
    """
    if "NOT_ANSWERABLE" in sql:
        return []
    missing = [y for y in dict.fromkeys(_YEAR_Q.findall(question)) if y not in sql]
    if not missing:
        return []
    return [f"YEAR-MISSING: the question is about {', '.join(missing)} but the query never restricts to "
            f"{'that year' if len(missing) == 1 else 'those years'}, so it uses all years. Filter the rows through the "
            f"date of the fact table: join its date dimension and filter the year column, or compare the integer date key "
            f"with a range such as BETWEEN {missing[0]}0101 AND {missing[0]}1231."]


def _is_flag(c) -> bool:
    """A 0/1 column: boolean type, or an integer whose profile shows only 0 and 1."""
    t = (c.data_type or "").upper()
    if "TINYINT(1)" in t or "BOOL" in t or t == "BIT":
        return True
    if "INT" not in t:
        return False
    samples = [str(v) for v in (c.sample_values or [])]
    if any(re.search(r"Integer Stats: Min=0, Max=1\b", v) for v in samples):
        return True
    plain = {v for v in samples if not v.startswith("[")}
    return len(plain) == 2 and plain == {"0", "1"}


_COUNT_COL = re.compile(rf"\bCOUNT\s*\(\s*(?!DISTINCT\b)({_COLREF})\s*\)", re.I)


def check_flag_count(sql, cols: _Columns, aliases) -> List[str]:
    """
    FLAG-COUNT (05/12, development error of Condition C: 'conversion rate per campaign type' = COUNT(converted) /
    COUNT(*) = 1 everywhere): COUNT of a 0/1 column counts every row that has a value, the 0s included. Silent when
    the query filters that column to one value (then COUNT is the number of those rows).
    """
    issues, seen = [], set()
    for m in _COUNT_COL.finditer(sql):
        c = cols.resolve(m.group(1), aliases)
        if c is None or not _is_flag(c) or c.column_name.lower() in seen:
            continue
        if re.search(rf"\b{re.escape(c.column_name)}`?\s*(=|<>|!=)\s*'?[01]\b", sql, re.I):
            continue
        seen.add(c.column_name.lower())
        issues.append(f"FLAG-COUNT: COUNT({m.group(1)}) counts every row with a value, the 0s included, because "
                      f"{_label(c)} is a 0/1 flag. For how many rows have it use SUM({m.group(1)}); for a rate or "
                      f"share use AVG({m.group(1)}) (multiplied by 100 for a percentage).")
    return issues


_SHARE_Q = re.compile(r"\b(share|rate|percent(?:age)?|proportion|fraction)\b|%", re.I)
_WHOLE = (r"(?:\b\d+(?:\.\d+)?\s*\*\s*)?(?:CAST\s*\(\s*)?COUNT\s*\(\s*(?:\*|1)\s*\)"
          r"(?:\s+AS\s+\w+(?:\s*\([^)]*\))?\s*\))?(?:\s*\*\s*\d+(?:\.\d+)?)?")
_INVERTED = re.compile(_WHOLE + r"\s*/\s*(?:NULLIF\s*\(\s*)?(?:SUM|COUNT)\s*\(\s*(?:CASE\b|IF\s*\()", re.I)
_INVERTED_FLAG = re.compile(_WHOLE + rf"\s*/\s*(?:NULLIF\s*\(\s*)?SUM\s*\(\s*({_COLREF})\s*\)", re.I)


def check_inverted_ratio(sql, question, cols: _Columns, aliases) -> List[str]:
    """
    RATIO-INVERTED (07/12, held-out 2 dashboard 'overdue share per law firm' = COUNT(*) / SUM(CASE WHEN overdue ...):
    4.6 shown as 4.6%, the ranking reversed): a share is matching rows / all rows. Fires when a share / rate question
    divides the number of all rows by a conditional count (CASE / IF, or the SUM of a 0/1 flag), which gives the
    inverse (values >= 1). A ratio such as 'transactions per active customer' does not ask for a share and stays silent.
    """
    if "NOT_ANSWERABLE" in sql or not _SHARE_Q.search(question):
        return []
    hit = _INVERTED.search(sql)
    if not hit:
        for m in _INVERTED_FLAG.finditer(sql):
            c = cols.resolve(m.group(1), aliases)
            if c is not None and _is_flag(c):
                hit = m
                break
    if not hit:
        return []
    return ["RATIO-INVERTED: the question asks for a share / rate, but the query divides the number of ALL rows "
            "(COUNT(*)) by the number of MATCHING rows, which gives the inverse (values of 1 or more). A share is "
            "matching rows / all rows: SUM(CASE WHEN <condition> THEN 1 ELSE 0 END) / COUNT(*) "
            "(multiplied by 100 for a percentage)."]


_FLAG_GENERIC = {"flag", "value", "indicator", "status", "current", "scd", "base", "primary", "active", "account",
                 "customer", "record", "version", "the", "has", "was", "and"}


def _stems(text: str) -> set:
    return {w[:5] if len(w) >= 5 else w for w in re.findall(r"[a-z]{4,}", (text or "").lower())}


def check_flag_missing(sql, question, cols: _Columns, aliases) -> List[str]:
    """
    FLAG-MISSING (05/12, development error of Condition C: 'customers who responded to at least one campaign' counted
    every contact): the question uses the concept of a 0/1 flag of a table in the query (responded, converted, late,
    resolved...) but the query never uses that flag. Only participles of the question count, compared with the words
    of the flag by their first five letters (responded ~ Response Flag). Generic words (active, current, primary...)
    are left to the steward rules.
    """
    if "NOT_ANSWERABLE" in sql:
        return []
    # only participles describe the state a flag records (responded, converted, resolved); nouns such as
    # 'responses' or 'payments' name the entity of the table and must not trigger it
    q_stems = {w[:5] for w in re.findall(r"[a-z]{4,}ed\b", question.lower())}
    tables = {t.lower() for t in aliases.values()}
    issues = []
    for (t, cname), c in cols.by_key.items():
        if t not in tables or not _is_flag(c) or re.search(rf"\b{re.escape(c.column_name)}\b", sql, re.I):
            continue
        words = _stems(f"{c.business_name} {c.column_name.replace('_', ' ')}") - {w[:5] for w in _FLAG_GENERIC} - _FLAG_GENERIC
        hit = sorted(words & q_stems)
        if hit:
            issues.append(f"FLAG-MISSING: the question is about '{hit[0]}…', and {_label(c)} is the 0/1 flag for it, "
                          f"but the query does not use it. Filter on it (= 1) for counts of those rows, or AVG it for a rate.")
    return issues


def check_key_as_label(sql, question, cols: _Columns, relationships, aliases) -> List[str]:
    """
    KEY-AS-LABEL: a 'which/who' question answered with a surrogate key (held-out H14: 'employee 169') although
    the table has a name column. Keys are the documented relationship targets, so this works on anonymised
    schemas too.
    """
    if not relationships or not _WHICH_Q.search(question):
        return []
    keys = {(r.target_table.lower(), r.target_column.lower()) for r in relationships}
    issues = []
    for item in _select_list(_scopes(sql)[-1]):
        if _AGG_CALL.match(item):
            continue
        ref = re.sub(r"\s+AS\s+.*$", "", item, flags=re.I).strip()
        c = cols.resolve(ref, aliases) if re.fullmatch(_COLREF, ref) else None
        if c is None or (c.table_name.lower(), c.column_name.lower()) not in keys:
            continue
        names = [o for (t, _), o in cols.by_key.items()
                 if t == c.table_name.lower() and re.search(r"\bname\b", o.business_name or "", re.I)]
        if names:
            best = sorted(names, key=lambda o: ("full" not in (o.business_name or "").lower(), len(o.column_name)))[0]
            issues.append(
                f"KEY-AS-LABEL: the answer identifies {c.table_name} by its key {c.column_name}, which means nothing "
                f"to a reader. Select {best.table_name}.{best.column_name} [{best.business_name}] as well (and group "
                f"by it), so the answer names the {c.table_name}.")
    return issues


_PROFILE_MARK = re.compile(r"\b(preferred|registration|registered|default|home|primary|usual)\b", re.I)


def check_profile_attribute(sql, question, cols: _Columns, relationships, aliases) -> List[str]:
    """
    PROFILE-ATTRIBUTE: 'per channel' answered with the customer's PREFERRED channel (a profile attribute)
    although the event table has its own channel dimension (live 25/10 and held-out H6 under B2, where the
    documentation called it "Channel of Registration"). Generic: a column whose business name carries a profile
    marker (preferred / registration / default ...) while a table of the query has a documented relationship to
    a dimension named after the same concept.
    """
    if not relationships or _PROFILE_MARK.search(question):
        return []
    used = {t.lower() for t in aliases.values()}
    issues, seen = [], set()
    for m in re.finditer(_COLREF, sql):
        c = cols.resolve(m.group(0), aliases)
        if c is None or not _PROFILE_MARK.search(c.business_name or "") or c.column_name in seen:
            continue
        concept = [w.lower() for w in re.findall(r"[A-Za-z]+", c.business_name)
                   if not _PROFILE_MARK.search(w) and w.lower() not in ("of", "the", "code", "name", "type")]
        for r in relationships:
            if r.source_table.lower() in used and r.source_table.lower() != c.table_name.lower() \
                    and any(w in r.target_table.lower() for w in concept if len(w) > 3):
                seen.add(c.column_name)
                issues.append(
                    f"PROFILE-ATTRIBUTE: {c.table_name}.{c.column_name} [{c.business_name}] is a profile attribute, "
                    f"not the {' '.join(concept)} of the event itself. {r.source_table} has its own "
                    f"{' '.join(concept)}: join {r.source_table}.{r.source_column} = {r.target_table}.{r.target_column} "
                    f"and use that dimension, unless the question asks for the preferred/registered one.")
                break
    return issues


_INCLUDE_INACTIVE_Q = re.compile(
    r"\b(inactive|in-active|not active|non-active|deactivated|disabled)\b|\bactive (and|or|&) (not|non|in)"
    r"|\bregardless of (their |the )?(status|activity)\b|\bboth active\b", re.I)


def check_active_filter(sql, question, cols: _Columns, aliases) -> List[str]:
    """
    CONTRADICTING-FILTER: '<active flag> = 1' when the question explicitly asks for inactive rows too
    ("I want active and inactive branches", UI test 29/11). Only explicit requests trigger it: whether a plain
    "how many branches" means active ones is a business rule for the data steward (ACTIVE question), not for the lint.
    Version flags of slowly changing dimensions (scd_is_current) are a separate rule and are not touched.
    """
    if not _INCLUDE_INACTIVE_Q.search(question):
        return []
    issues = []
    for m in re.finditer(rf"({_COLREF})\s*=\s*'?(1|TRUE)'?", sql, re.I):
        c = cols.resolve(m.group(1), aliases)
        if c is None or re.search(r"scd|version", f"{c.column_name} {c.business_name}", re.I):
            continue
        if re.search(r"\b(active|enabled)\b", c.business_name or "", re.I) \
                or re.search(r"(^|_)(is_)?active$", c.column_name, re.I):
            issues.append(f"CONTRADICTING-FILTER: the query keeps only rows with {c.table_name}.{c.column_name} = 1 "
                          f"[{c.business_name}], but the question asks to include the inactive ones too. Remove this "
                          f"filter (show the flag as a breakdown if the question compares active and inactive).")
    return issues


def check_wrong_join_target(sql, relationships) -> List[str]:
    """
    WRONG-JOIN-TARGET: a documented foreign key joined to a table it does not refer to (live 29/11, schema with law
    firms: "branches per city" -> dim_branch.geography_key = dim_law_firm.law_firm_key, because dim_law_firm has a
    City column). The database accepts it (both are integers) and returns nonsense. Joins of two foreign keys to the
    same table are left to the chasm-trap check.
    """
    if not relationships:
        return []
    fk = {}
    for r in relationships:
        fk.setdefault((r.source_table.lower(), r.source_column.lower()), []).append(r)
    pk = {(r.target_table.lower(), r.target_column.lower()) for r in relationships}
    issues, seen = [], set()
    eq = re.compile(rf"(?<![\w.`])({_IDENT})\s*\.\s*({_IDENT})\s*=\s*({_IDENT})\s*\.\s*({_IDENT})")
    for scope in _scopes(sql):
        aliases = _scope_aliases(scope)
        for m in eq.finditer(scope):
            qa_, ca, qb, cb = (_clean(g).lower() for g in m.groups())
            if qa_ not in aliases or qb not in aliases or qa_ == qb:
                continue
            ta, tb = aliases[qa_].lower(), aliases[qb].lower()
            if ((ta, ca) in pk and (tb, cb) in pk and ta != tb and (ta, ca) not in fk and (tb, cb) not in fk
                    and (ta, ca, tb) not in seen):
                # the primary keys of two different tables: two unrelated numbering sequences
                seen.add((ta, ca, tb))
                issues.append(f"WRONG-JOIN-TARGET: {aliases[qa_]}.{ca} = {aliases[qb]}.{cb} joins the identifiers of two "
                              f"different tables; no documented relationship connects them. Use the documented join path.")
                continue
            for (t1, c1, t2, c2) in ((ta, ca, tb, cb), (tb, cb, ta, ca)):
                refs = fk.get((t1, c1))
                if not refs or any(r.target_table.lower() == t2 for r in refs):
                    continue
                if any(r.target_table.lower() == r2.target_table.lower() for r in refs for r2 in fk.get((t2, c2), [])):
                    continue                 # two foreign keys to the same table: chasm-trap check
                if any(r.target_table.lower() == t1 for r in fk.get((t2, c2), [])):
                    continue                 # the other side refers to this table (documented the other way round)
                key = (t1, c1, t2)
                if key in seen:
                    continue
                seen.add(key)
                r = refs[0]
                issues.append(f"WRONG-JOIN-TARGET: {r.source_table}.{r.source_column} is joined to {aliases[qb if t2 == tb else qa_]}"
                              f".{c2}, but the documentation says it refers to {r.target_table}.{r.target_column}. "
                              f"Join it to {r.target_table} (the table it refers to) and take the attribute from there.")
    return issues


def lint_sql(sql: str, question: str, columns: Iterable, relationships=None) -> List[str]:
    """Returns a list of problems (empty = nothing found). Never raises."""
    try:
        cols = _Columns(columns)
        aliases = _aliases(sql)
        return (check_date_types(sql, cols, aliases, relationships)
                + check_semi_additive(sql, question, cols, aliases)
                + check_fiscal(sql, question, cols, aliases)
                + check_join_traps(sql, cols, relationships)
                + check_doc_aggregation(sql, cols, aliases)
                + check_month_without_year(sql, question, cols, aliases)
                + check_unused_joins(sql, cols, relationships)
                + check_unlabeled_groups(sql)
                + check_breakdown_missing(sql, question)
                + check_breakdown_unwanted(sql, question)
                + check_year_missing(sql, question)
                + check_flag_count(sql, cols, aliases)
                + check_inverted_ratio(sql, question, cols, aliases)
                + check_flag_missing(sql, question, cols, aliases)
                + check_key_as_label(sql, question, cols, relationships, aliases)
                + check_profile_attribute(sql, question, cols, relationships, aliases)
                + check_active_filter(sql, question, cols, aliases)
                + check_wrong_join_target(sql, relationships))
    except Exception as e:                       # a linter bug must never break a run
        print(f"    [sql_lint] skipped ({type(e).__name__}: {e})")
        return []