"""
Semantic aliasing (06/12, idea of Georgios): the SQL generator writes its query against a virtual schema named after
the documentation of Project 1 (T_TRX.AMT -> transaction.transaction_amount), and the query is translated back to
the physical names before it is linted, executed or shown. Cryptic or anonymised names then cost the generator
nothing: it reads and writes the business vocabulary it reasons in, the way a semantic layer (dbt, LookML,
Cortex Analyst) exposes business names over the physical tables.

Names: a table takes its business entity, a column its business name, in snake_case. Every alias is unique in its
scope, is never an SQL reserved word and never equals the physical name of another table / column of the same
table, so the translation back is unambiguous. Identifiers that are not aliases (physical names, CTE names,
SQL aliases, output names) are left as they are, so a query that mixes both vocabularies still translates.

Translation works on the parsed query (sqlglot), not on text: qualified columns follow their table or SQL alias;
an unqualified column is renamed only when exactly one table of the query has it and it is not an output name
(ORDER BY total keeps referring to 'AS total').

On by default since 06/12; QA_ALIAS=0 switches it off (qa/graph/qa_workflow.py).
"""
import json
import re
from typing import Dict, Optional, Tuple

import sqlglot
from sqlglot import exp

_RESERVED = {
    "accessible", "add", "all", "alter", "analyze", "and", "as", "asc", "before", "between", "bigint", "binary",
    "blob", "both", "by", "call", "cascade", "case", "change", "char", "character", "check", "collate", "column",
    "condition", "constraint", "continue", "convert", "create", "cross", "cube", "cume_dist", "current_date",
    "current_time", "current_timestamp", "current_user", "cursor", "database", "databases", "day_hour",
    "decimal", "declare", "default", "delete", "dense_rank", "desc", "describe", "distinct", "div", "double",
    "drop", "each", "else", "elseif", "empty", "enclosed", "escaped", "except", "exists", "exit", "explain",
    "false", "fetch", "first_value", "float", "for", "force", "foreign", "from", "fulltext", "function", "generated",
    "get", "grant", "group", "grouping", "groups", "having", "if", "ignore", "in", "index", "inner", "inout",
    "insert", "int", "integer", "interval", "into", "is", "iterate", "join", "json_table", "key", "keys", "kill",
    "lag", "last_value", "lead", "leading", "leave", "left", "like", "limit", "lines", "load", "localtime",
    "lock", "long", "loop", "match", "mod", "natural", "not", "nth_value", "ntile", "null", "numeric", "of", "on",
    "optimize", "option", "or", "order", "out", "outer", "over", "partition", "percent_rank", "precision",
    "primary", "procedure", "range", "rank", "read", "real", "recursive", "references", "regexp", "release",
    "rename", "repeat", "replace", "require", "restrict", "return", "revoke", "right", "rlike", "row", "rows",
    "row_number", "schema", "select", "set", "show", "signal", "smallint", "spatial", "sql", "ssl", "starting",
    "system", "table", "terminated", "then", "to", "trailing", "trigger", "true", "undo", "union", "unique",
    "unlock", "unsigned", "update", "usage", "use", "using", "values", "varchar", "when", "where", "while",
    "window", "with", "write", "xor", "year_month", "zerofill", "any", "some", "end",
}   # MySQL reserved words + words sqlglot does not read as a column; date/year/status/type... are allowed names
_UNRESOLVED = {"", "unknown", "unresolved", "(unresolved)", "n/a"}


def _snake(text: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^0-9a-z]+", "_", (text or "").lower())).strip("_")


def _in_order_by(col) -> bool:
    """
    True for a column inside an ORDER BY (not a window's). MySQL resolves an unqualified name there to an output
    name first; in SELECT, WHERE, GROUP BY and HAVING it resolves to a table column first ('SELECT customer_id AS
    customer_id ... GROUP BY customer_id' names the column everywhere).
    """
    node = col.parent
    while node is not None:
        if isinstance(node, exp.Window):
            return False
        if isinstance(node, exp.Order):
            return True
        if isinstance(node, (exp.Select, exp.Subquery)):
            return False
        node = node.parent
    return False


def _unique(name: str, taken: set, suffix: str) -> str:
    if name[:1].isdigit():
        name = "c_" + name
    if name in _RESERVED:
        name = f"{name}_{suffix}"
    base, n = name, 2
    while name in taken:
        name = f"{base}_{n}"
        n += 1
    return name


class AliasMap:
    """Physical <-> business-name aliases for one documentation."""

    def __init__(self, doc: dict):
        tables = doc.get("tables", [])
        self.phys_tables: Dict[str, str] = {t["table_name"].lower(): t["table_name"] for t in tables}
        self.t2a: Dict[str, str] = {}        # physical table (lower) -> alias
        self.a2t: Dict[str, str] = {}        # alias -> physical table (lower)
        self.c2a: Dict[Tuple[str, str], str] = {}   # (physical table lower, physical column lower) -> alias
        self.a2c: Dict[Tuple[str, str], str] = {}   # (physical table lower, alias) -> physical column (original case)
        self.phys_cols: Dict[str, Dict[str, str]] = {}
        taken = set(self.phys_tables)
        for t in tables:
            pt = t["table_name"].lower()
            entity = t.get("inferred_business_entity") or ""
            alias = _snake(entity) if _snake(entity) not in _UNRESOLVED else pt
            alias = pt if alias == pt else _unique(alias, taken, "table")
            taken.add(alias)
            self.t2a[pt], self.a2t[alias] = alias, pt
        for t in tables:
            pt = t["table_name"].lower()
            cols = t.get("columns", [])
            self.phys_cols[pt] = {c["column_name"].lower(): c["column_name"] for c in cols}
            taken = set(self.phys_cols[pt])
            for c in cols:
                pc = c["column_name"].lower()
                alias = _snake(c.get("inferred_business_name") or "")
                if alias in _UNRESOLVED or "unresolved" in alias:
                    alias = pc
                alias = pc if alias == pc else _unique(alias, taken, "value")
                taken.add(alias)
                self.c2a[(pt, pc)], self.a2c[(pt, alias)] = alias, c["column_name"]

    @classmethod
    def from_path(cls, path: str) -> "AliasMap":
        return cls(json.load(open(path, encoding="utf-8")))

    # ---- names
    def table(self, physical: str) -> str:
        return self.t2a.get(physical.lower(), physical)

    def column(self, table: str, column: str) -> str:
        return self.c2a.get((table.lower(), column.lower()), column)

    # ---- query translation
    def to_physical(self, sql: str) -> str:
        return self._translate(sql, to_physical=True)

    def to_alias(self, sql: str) -> str:
        return self._translate(sql, to_physical=False)

    def _table_of(self, name: str, to_physical: bool) -> Optional[str]:
        low = name.lower()
        if low in self.a2t and to_physical:
            return self.a2t[low]
        return low if low in self.phys_tables else None

    def _column(self, pt: str, name: str, to_physical: bool) -> Optional[str]:
        low = name.lower()
        if to_physical:
            return self.a2c.get((pt, low))
        if low in self.phys_cols.get(pt, {}):
            return self.c2a.get((pt, low))
        return None

    def _translate(self, sql: str, to_physical: bool) -> str:
        if not sql or "NOT_ANSWERABLE" in sql:
            return sql
        try:
            tree = sqlglot.parse_one(sql, read="mysql")
        except Exception:
            return sql
        refs: Dict[str, str] = {}             # qualifier used in the query (lower) -> physical table (lower)
        sql_aliases = set()
        for tb in tree.find_all(exp.Table):
            pt = self._table_of(tb.name, to_physical)
            if pt is None:
                continue
            refs[tb.name.lower()] = pt
            new = self.phys_tables[pt] if to_physical else self.t2a[pt]
            tb.set("this", exp.to_identifier(new))
            refs[pt] = refs[self.t2a[pt]] = pt       # either vocabulary may qualify its columns
            if tb.alias:
                refs[tb.alias.lower()] = pt
                sql_aliases.add(tb.alias.lower())
        outputs = {a.alias.lower() for a in tree.find_all(exp.Alias) if a.alias}
        in_query = set(refs.values())
        # bare columns of a SELECT list keep the output name the generator gave them ('SELECT c.month_number' ->
        # 'c.MON_NUM AS month_number'): an outer query or ORDER BY may refer to that name, and answers and charts read it
        # (in both directions: the fixer may receive a query whose outer part still uses the physical output name)
        bare = [(e, e.name) for sel in tree.find_all(exp.Select) for e in sel.expressions
                if isinstance(e, exp.Column) and not isinstance(e.this, exp.Star) and e.name]
        for col in tree.find_all(exp.Column):
            if isinstance(col.this, exp.Star) or not col.name:
                continue
            q = col.table.lower() if col.table else ""
            if q:
                pt = refs.get(q)
                if pt is None:
                    continue
                new = self._column(pt, col.name, to_physical)
                if new:
                    col.set("this", exp.to_identifier(new))
                if q not in sql_aliases:              # qualified by the table's own name: rename the qualifier too
                    col.set("table", exp.to_identifier(self.phys_tables[pt] if to_physical else self.t2a[pt]))
            elif not (col.name.lower() in outputs and _in_order_by(col)):
                found = {self._column(pt, col.name, to_physical) for pt in in_query} - {None}
                if len(found) == 1:
                    col.set("this", exp.to_identifier(found.pop()))
        for col, name in bare:
            if col.name.lower() != name.lower():
                col.replace(exp.alias_(col.copy(), name))
        return tree.sql(dialect="mysql")

    def text_to_alias(self, text: str) -> str:
        """Physical 'table.column' and table names inside a message (lint, DB error) -> aliases."""
        if not text:
            return text

        def qualified(m):
            pt, pc = m.group(1).lower(), m.group(2).lower()
            if pt in self.phys_tables and pc in self.phys_cols.get(pt, {}):
                return f"{self.t2a[pt]}.{self.c2a[(pt, pc)]}"
            return m.group(0)

        text = re.sub(r"`?\b([A-Za-z_][A-Za-z0-9_]*)`?\.`?([A-Za-z_][A-Za-z0-9_]*)\b`?", qualified, text)
        for pt, alias in sorted(self.t2a.items(), key=lambda kv: -len(kv[0])):
            if alias != pt:
                text = re.sub(rf"(?<![\w.]){re.escape(self.phys_tables[pt])}(?!\w)", alias, text)
        return text


_MAPS: Dict[str, AliasMap] = {}


def get_alias_map(doc_path: str) -> Optional[AliasMap]:
    """One map per documentation file. The graph state keeps only the path (it must stay serialisable)."""
    if not doc_path:
        return None
    if doc_path not in _MAPS:
        _MAPS[doc_path] = AliasMap.from_path(doc_path)
    return _MAPS[doc_path]
