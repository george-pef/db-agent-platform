"""
Semantic model for dashboards — built deterministically from the Project 1
documentation (no LLM, no hardcoded domain terms).

Why: the dashboard planner must know WHAT can be measured, BY WHAT it can be
sliced and OVER WHICH time axis — in business terms — before it asks any
question. The previous planner only saw table names and a few values and
copied social-media examples into every schema ("risk score per brand name").

Modelled after the semantic models of BI semantic layers (Snowflake Cortex
Analyst, dbt MetricFlow, Cube): logical tables with a grain, measures with an
aggregation rule, dimensions, time dimensions, and many->one relationships.
Every decision reads only documented metadata (data_type, business_name,
business_description, relationships, sample values), so it works on any
documented schema, including the anonymized Condition B2 (`column_N`).

Column roles
  key        surrogate / foreign key (never aggregated, never displayed)
  time       DATE/DATETIME/TIMESTAMP column, or a key into a date dimension
  time_part  year / quarter / month / week / day attributes of a date dimension
  measure    numeric column that can be aggregated (aggregation: sum | avg)
  flag       boolean 0/1 column (share of rows = AVG(flag) * 100)
  category   low-cardinality text/enum column (a dimension to group by)
  text       free text / identifiers (not for grouping)
  technical  processing timestamps, model names, synthetic-data flags, SCD fields
  constant   a category/flag with a single value in the data (nothing to compare)
  unusable   documented as always NULL/0 — must not be used
"""
import re
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

_NUMERIC = ("INT", "DECIMAL", "NUMERIC", "FLOAT", "DOUBLE", "REAL")
_TIME_TYPES = ("DATE", "TIMESTAMP")          # DATETIME contains DATE
_STRING = ("CHAR", "TEXT", "ENUM")

_UNUSABLE = re.compile(r"do not use|not collected|not computed|\(empty\)|\(unused\)", re.I)
_TECHNICAL = re.compile(r"\btechnical\b|not a business date|data-quality indicator|synthetic|"
                        r"slowly changing|\bscd\b|record version|current record|record effective|"
                        r"effective date of (the )?record|end date of (the )?record", re.I)
# identifiers / contact data: valid text, but never a useful grouping dimension
# "X is overdue when A > B", "counts as late if A is after B": a defined business condition
_DEFINITION = re.compile(r"\b(?:is|are|counts? as|considered)\b[^.;]*\b(?:when|if)\b[^.;]*(?:[<>]=?|\bafter\b|\bbefore\b|\bexceeds?\b)", re.I)
# long free text (post body, description, comment): never an identifier the planner may rank
_FREE_TEXT = re.compile(r"\b(text|description|comment|body|content|message|notes?|summary|subject|title|url|link)\b", re.I)
_IDENTIFIER = re.compile(r"\b(code|url|link|phone|e-?mail|handle|address|symbol|description|iban|number)\b", re.I)
_KEY_NAME = re.compile(r"(?:^|[\s_])(key|id|identifier)$|\bprimary key\b|surrogate key", re.I)
_KEY_COLUMN = re.compile(r"_(key|id)$", re.I)
_ORDINAL = re.compile(r"(\bnumber|\bno\.?|\bsequence|\border)\s*$", re.I)
_ALL_SAME = re.compile(r"\ball \w+(?: \w+)? (?:are|have|is) [01]\b", re.I)
_TIME_PART = re.compile(r"\b(year|quarter|month|week|day|weekday|day of week|day name|month name)\b", re.I)
_AVG_HINT = re.compile(r"score|rating|confidence|percent|pct|share|ratio|rate\b|average|avg|balance|"
                       r"satisfaction|age\b|probability|index", re.I)
_PCT_HINT = re.compile(r"percent|pct|share %|\(0-100|0-100\)", re.I)
_GRAIN = re.compile(r"one row per ([^.;(]+)", re.I)
_PRE_AGG = re.compile(r"pre-?aggregated|daily summary|summary of", re.I)


COUNTABLE_MIN_ROWS = 50        # a dimension this large is an entity worth counting (customers, accounts, branches)


@dataclass
class SemanticColumn:
    table: str
    column: str
    business_name: str
    data_type: str
    description: str
    role: str
    aggregation: Optional[str] = None      # measures: 'sum' | 'avg'
    is_percent: bool = False
    values: List[str] = field(default_factory=list)

    @property
    def ref(self) -> str:
        return f"{self.table}.{self.column}"

    @property
    def label(self) -> str:
        return self.business_name or self.column


@dataclass
class SemanticTable:
    name: str
    kind: str                               # 'fact' | 'dimension'
    entity: str                             # business name of one row
    grain: str
    row_count: Optional[int]
    columns: List[SemanticColumn] = field(default_factory=list)
    reachable: List[str] = field(default_factory=list)    # dimension tables via many->one
    pre_aggregated: bool = False            # a summary table (e.g. one row per brand per day)

    def by_role(self, *roles) -> List[SemanticColumn]:
        return [c for c in self.columns if c.role in roles]


@dataclass
class SemanticModel:
    tables: Dict[str, SemanticTable]
    relationships: list

    # ------------------------------------------------------------ lookups
    def column(self, table: str, column: str) -> Optional[SemanticColumn]:
        t = self.tables.get(table)
        if not t:
            return None
        return next((c for c in t.columns if c.column.lower() == column.lower()), None)

    def find(self, column: str, tables: Optional[List[str]] = None) -> Optional[SemanticColumn]:
        """A result column name -> its semantic column (first match in the given tables)."""
        names = tables or list(self.tables)
        for t in names:
            c = self.column(t, column)
            if c:
                return c
        return None

    def entity_attributes(self) -> Dict[str, str]:
        """
        dimension entity name -> its main attribute ('Brand' -> 'Brand Name'): the
        category whose label contains 'name' (or the entity), else the first category.
        Used to make "per Brand" unambiguous ("per Brand Name", not the brand handle).
        """
        out = {}
        for t in self.tables.values():
            cats = t.by_role("category")
            if t.kind != "dimension" or not cats:
                continue
            ent = t.entity.lower()
            best = (next((c for c in cats if "name" in c.label.lower() and ent.split()[0] in c.label.lower()), None)
                    or next((c for c in cats if "name" in c.label.lower()), None)
                    or next((c for c in cats if ent in c.label.lower()), None)
                    or cats[0])
            out[t.entity] = best.label
        return out

    def attribute(self, label: str) -> Optional[Tuple["SemanticColumn", "SemanticTable"]]:
        """Business attribute label ('Region') -> (category column, its table)."""
        want = (label or "").strip().lower()
        for t in self.tables.values():
            for c in t.by_role("category"):
                if c.label.lower() == want:
                    return c, t
        return None

    def facts(self) -> List[SemanticTable]:
        return [t for t in self.tables.values() if t.kind == "fact"]

    def unusable(self) -> List[SemanticColumn]:
        return [c for t in self.tables.values() for c in t.columns if c.role == "unusable"]

    # ------------------------------------------------------------ prompt
    def to_prompt(self, max_values: int = 6) -> str:
        """Business-level description for the dashboard planner (no SQL needed)."""
        out = ["=== WHAT CAN BE ANALYSED (semantic model of the database) ==="]
        used_dims = set()
        facts = self.facts()
        detailed = [f for f in facts if not f.pre_aggregated]
        # a pre-aggregated summary adds nothing the planner can express better than the
        # detailed fact (and invites "average of daily percentages"); the Q&A layer may still use it
        shown = detailed if detailed else facts
        for f in shown:
            rows = f" — {f.row_count:,} rows" if f.row_count else ""
            pre = " — PRE-AGGREGATED summary of another fact" if f.pre_aggregated else ""
            out.append(f"\nFACT '{f.entity}' (one row per {f.grain}{rows}{pre})")
            out.append(f"  Measures:")
            out.append(f"    - number of {f.grain} (count)")
            for c in f.by_role("measure"):
                kind = "average" if c.aggregation == "avg" else "total or average"
                pct = ", percent 0-100" if c.is_percent else ""
                out.append(f"    - {c.label} ({kind}{pct})")
            for c in f.by_role("flag"):
                # "where 'Conversion Status'" read as a concept that does not exist (KPI refused, 30/11)
                out.append(f"    - share of {f.grain} where {c.label} = 1 (a rate, percent)")
            ids = [c for c in f.by_role("text") if not _FREE_TEXT.search(f"{c.label} {c.column}")
                   and not _ORDINAL.search(c.label)]            # "Step Number" is a sequence, not an identifier
            if ids:
                # live 22/11 (Phase 7): without this the planner declared "author names not available" although
                # author_handle exists. Identifiers are not chart axes with all values, but can be counted
                # distinct or ranked (top 10 by number of rows / by a measure).
                out.append("  Identifiers (count distinct, or rank the top 10 by a measure): "
                           + ", ".join(c.label for c in ids))
            own = f.by_role("category")
            if own:
                out.append("  Own attributes: " + "; ".join(self._cat(c, max_values) for c in own))
            dims = [d for d in f.reachable if self.tables[d].by_role("category")]
            if dims:
                out.append("  Can be sliced by the dimensions: " + ", ".join(self.tables[d].entity for d in dims))
                used_dims.update(dims)
            times = f.by_role("time") + [c for d in f.reachable for c in self.tables[d].by_role("time")
                                         if self.tables[d].by_role("time_part")]
            own_dates = f.by_role("time")
            if len(own_dates) > 1:
                # several dates on one fact (initiated / completed / deadline): name them, so a trend says
                # which date it follows and two dates can be compared (e.g. completed after the deadline)
                out.append("  Dates: " + ", ".join(c.label for c in own_dates)
                           + " (group by day / week / month / quarter / year of one named date; dates can be compared;"
                           + f" the days between two dates are a duration that can be averaged, e.g. from "
                           + f"{own_dates[0].label} to {own_dates[1].label})")
            elif times:
                out.append("  Time axis: yes (day / week / month / quarter / year)")
            defs = self.definitions(f)
            if defs:
                out.append("  Defined conditions (AVAILABLE, compute them exactly as defined): " + " ".join(defs))
        if used_dims:
            out.append("\nDIMENSIONS (attributes to group or filter by):")
            for d in sorted(used_dims, key=lambda x: self.tables[x].entity):
                t = self.tables[d]
                cats = t.by_role("category")
                # D6 (29/11): "customers by segment and region" counted the rows of a fact that references customers
                # (account relationships); an entity with its own table is counted there
                countable = ""
                # an entity references other dimensions (customer -> segment, geography); look-ups such as Date or
                # Geography reference nothing and are not counted
                if (t.row_count or 0) >= COUNTABLE_MIN_ROWS and t.reachable:
                    via = [self.tables[x].entity for x in t.reachable if self.tables[x].by_role("category")]
                    countable = (f" (one row per {t.entity.lower()}, {t.row_count:,} rows: 'number of {t.entity.lower()}' "
                                 f"is counted here" + (f"; by its own attributes or by {', '.join(via)}" if via else "") + ")")
                out.append(f"  - {t.entity}{countable}: " + "; ".join(self._cat(c, max_values) for c in cats))
        visible = {f.name for f in shown} | used_dims
        bad = [c for c in self.unusable() if c.table in visible]
        if bad:
            out.append("\nNOT AVAILABLE (columns exist but are always empty/0 — never use them):")
            out.append("  " + ", ".join(f"{c.label} ({self.tables[c.table].entity})" for c in bad))
        return "\n".join(out)

    def definitions(self, t: "SemanticTable", limit: int = 3) -> List[str]:
        """
        Business conditions the documentation defines on a fact ("A closed process is overdue when
        completed_date_key > deadline_date_key"), with column names replaced by business labels. Without
        them the planner sees three dates but not the concept, and reports it as unavailable.
        """
        out = []
        for c in t.columns:
            for sent in re.split(r"(?<=[.;])\s+", c.description or ""):
                if not _DEFINITION.search(sent):
                    continue
                for other in sorted(t.columns, key=lambda x: -len(x.column)):
                    sent = re.sub(rf"\b{re.escape(other.column)}\b", other.label, sent)
                sent = sent.strip()
                if sent and sent not in out:
                    out.append(sent)
        return out[:limit]

    @staticmethod
    def _cat(c, max_values):
        vals = c.values[:max_values]
        more = f" …(+{len(c.values) - max_values})" if len(c.values) > max_values else ""
        return f"{c.label} [{', '.join(vals)}{more}]" if vals else c.label


# ---------------------------------------------------------------- builder
def _upper(t: str) -> str:
    return (t or "").upper()


def _is_numeric(dt):
    u = _upper(dt)
    return any(h in u for h in _NUMERIC) and not _is_flag(dt)


_FLAG_DESC = re.compile(r"\(1\)\s*or\s*not\s*\(0\)|\b1\s*=\s*[^;.]+?\b0\s*=|\b1 if\b[^.]*\b0 (if|otherwise)\b|"
                        r"\b0\s*/\s*1\b|\b(1|one)\s+or\s+(0|zero)\b", re.I)


def _is_integer_type(dt):
    u = _upper(dt)
    return any(k in u for k in ("TINYINT", "SMALLINT", "INT", "BIT")) and not any(k in u for k in ("BIGINT",))


def _is_flag(dt):
    u = _upper(dt).replace(" ", "")
    return "TINYINT(1)" in u or "BOOL" in u or u == "BIT" or u.startswith("BIT(1)")


def _is_time_type(dt):
    u = _upper(dt)
    return any(h in u for h in _TIME_TYPES)


def build_semantic_model(doc, values_by_column: Optional[Dict[Tuple[str, str], List[str]]] = None,
                         table_stats: Optional[Dict[str, int]] = None) -> SemanticModel:
    """
    doc               LoadedDocumentation (qa/indexing/doc_loader.py)
    values_by_column  {(table, column): [distinct values]} for low-cardinality text
                      columns (ValueIndex.values_by_column()); falls back to the
                      documented sample values.
    table_stats       {table: row_count}
    """
    values_by_column = values_by_column or {}
    table_stats = table_stats or {}
    rels = list(doc.relationships)
    key_cols = set()
    out_deg, in_deg = {}, {}
    for r in rels:
        key_cols.add((r.source_table, r.source_column))
        key_cols.add((r.target_table, r.target_column))
        out_deg[r.source_table] = out_deg.get(r.source_table, 0) + 1
        in_deg[r.target_table] = in_deg.get(r.target_table, 0) + 1

    # date dimensions: tables with a DATE column + year/month attributes, or a DATE primary key
    date_dims = set()
    for t in doc.tables:
        cols = doc.columns_for_table(t)
        has_date = any(_is_time_type(c.data_type) for c in cols)
        parts = sum(1 for c in cols if _TIME_PART.search(c.business_name or ""))
        if has_date and parts >= 2:
            date_dims.add(t)
    date_fk = {(r.source_table, r.source_column) for r in rels if r.target_table in date_dims}

    tables: Dict[str, SemanticTable] = {}
    for t in doc.tables:
        cols = doc.columns_for_table(t)
        sem_cols = []
        for c in cols:
            text = f"{c.business_name} {c.business_description}"
            dt = c.data_type
            vals = list(values_by_column.get((t, c.column_name), [])) or [str(v) for v in (c.sample_values or [])]
            if _UNUSABLE.search(text):
                role = "unusable"
            elif (t, c.column_name) in date_fk:
                role = "time"
            elif (t, c.column_name) in key_cols or ((_KEY_NAME.search(c.business_name or "") or _KEY_COLUMN.search(c.column_name))
                                                   and not _is_time_type(dt) and not _is_flag(dt)):
                role = "key"
            elif _TECHNICAL.search(text):
                role = "technical"
            elif _is_time_type(dt):
                role = "time"
            elif t in date_dims and _TIME_PART.search(c.business_name or ""):
                role = "time_part"
            elif _is_flag(dt) or (_is_integer_type(dt) and _FLAG_DESC.search(c.business_description or "")):
                # an integer documented as 1/0 is a flag too (30/11: 'Conversion Status' SMALLINT "conversion (1)
                # or not (0)" was offered as a summable measure and the planner asked for "the overall
                # Conversion Status"); samples are not exhaustive: only trust an explicit "all X are 1" in the doc
                role = "constant" if _ALL_SAME.search(c.business_description or "") else "flag"
            elif _is_numeric(dt) and _ORDINAL.search(c.business_name or ""):
                role = "text"                  # a sequence number ("Step Number") is not summed
            elif _is_numeric(dt):
                role = "measure"
            elif any(h in _upper(dt) for h in _STRING):
                distinct = values_by_column.get((t, c.column_name))
                if (not distinct or _IDENTIFIER.search(c.business_name or "")
                        or "unresolved" in (c.business_name or "").lower()):
                    role = "text"
                elif len(set(distinct)) <= 1:
                    role = "constant"          # one value only: nothing to compare
                else:
                    role = "category"
            else:
                role = "text"
            agg = None
            if role == "measure":
                # the business NAME decides (descriptions often mention both SUM and AVG)
                agg = "avg" if _AVG_HINT.search(c.business_name or c.column_name) else "sum"
            sem_cols.append(SemanticColumn(
                table=t, column=c.column_name, business_name=c.business_name or c.column_name,
                data_type=dt, description=c.business_description or "", role=role, aggregation=agg,
                is_percent=bool(role == "measure" and _PCT_HINT.search(c.business_name or c.column_name)), values=vals))

        low = t.lower()
        if low.startswith(("fact_", "fct_", "f_")):
            kind = "fact"
        elif low.startswith(("dim_", "d_")) or t in date_dims:
            kind = "dimension"
        else:
            kind = "fact" if out_deg.get(t, 0) >= 2 and in_deg.get(t, 0) == 0 else "dimension"

        grain, entity = None, None
        for c in cols:
            m = _GRAIN.search(c.business_description or "")
            if m:
                grain = re.sub(r"\s+with .*$", "", m.group(1).strip())
                break
        tables[t] = SemanticTable(name=t, kind=kind, entity=t, grain=grain or "",
                                  row_count=table_stats.get(t), columns=sem_cols)

    # business entity names (from the loaded doc we only have columns; use the
    # grain phrase or a cleaned table name)
    for t in tables.values():
        base = re.sub(r"^(fact|fct|dim|d|f)_", "", t.name, flags=re.I).replace("_", " ").strip()
        t.entity = re.sub(r"\s+\d+$", "", base.title()) if base else t.name   # B2: 'Transaction 2'
        if not t.grain:
            t.grain = t.entity.lower()
        t.grain = re.sub(r"\s+(extracted|derived|computed|produced)\b.*$", "", t.grain)
        # "campaign contact of a customer" -> "campaign contact": as a count label the tail read as a breakdown
        # ("total number of campaign contact of a customer" was answered per customer, 30/11)
        _short = re.sub(r"\s+(of|for|by|from|with)\s+(a|an|the|each|one)\s+[\w-]+(\s+[\w-]+)?$", "", t.grain)
        if len(_short.split()) >= 2:                     # "step of a legal process" stays (a lone "step" says nothing)
            t.grain = _short
        docs = " ".join(c.description for c in t.columns)
        t.pre_aggregated = bool(t.kind == "fact" and (_PRE_AGG.search(docs) or re.search(r"\bper\b", t.grain)))

    # dimensions reachable from each fact via many->one edges (BFS)
    many_to_one = {}
    for r in rels:
        many_to_one.setdefault(r.source_table, set()).add(r.target_table)
    for f in tables.values():                            # dimensions too: Customer -> Customer Segment, Geography
        seen, q = set(), deque([f.name])
        while q:
            cur = q.popleft()
            for nxt in many_to_one.get(cur, ()):
                # many->one only, so it may pass through a coarser fact (step -> process -> action):
                # each hop keeps one row per row, no fan-out
                if nxt not in seen and nxt in tables and nxt != f.name:
                    seen.add(nxt)
                    q.append(nxt)
        f.reachable = sorted(d for d in seen if tables[d].kind == "dimension")

    return SemanticModel(tables=tables, relationships=rels)
