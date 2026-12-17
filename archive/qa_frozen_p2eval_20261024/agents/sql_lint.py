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
"""
import re
from typing import Dict, Iterable, List, Optional, Tuple

_IDENT = r"`?[A-Za-z_][A-Za-z0-9_]*`?"
_COLREF = rf"(?:{_IDENT}\s*\.\s*)?{_IDENT}"
_DATE_LIT = r"'\d{4}-\d{2}(?:-\d{2})?(?:[ T][0-9:.]+)?'"
_SQL_WORDS = {"on", "where", "join", "inner", "left", "right", "full", "cross", "group",
              "order", "limit", "having", "union", "as", "using", "natural", "straight_join"}


def _clean(name: str) -> str:
    return name.replace("`", "").strip()


def _aliases(sql: str) -> Dict[str, str]:
    """alias/table name (lower) -> real table name, from FROM/JOIN clauses."""
    out = {}
    for m in re.finditer(rf"\b(?:FROM|JOIN)\s+({_IDENT})(?:\s+(?:AS\s+)?({_IDENT}))?", sql, re.I):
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


def check_semi_additive(sql, question, cols: _Columns, aliases) -> List[str]:
    if _BALANCE.search(question.lower()):
        return []                       # the user asks about balances: their call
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


def lint_sql(sql: str, question: str, columns: Iterable, relationships=None) -> List[str]:
    """Returns a list of problems (empty = nothing found). Never raises."""
    try:
        cols = _Columns(columns)
        aliases = _aliases(sql)
        return (check_date_types(sql, cols, aliases, relationships)
                + check_semi_additive(sql, question, cols, aliases)
                + check_fiscal(sql, question, cols, aliases))
    except Exception as e:                       # a linter bug must never break a run
        print(f"    [sql_lint] skipped ({type(e).__name__}: {e})")
        return []