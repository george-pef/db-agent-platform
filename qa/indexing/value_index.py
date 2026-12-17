from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from sqlalchemy import text, inspect
from sqlalchemy.sql.elements import quoted_name
from core.database import get_db_engine, get_schema_name
from qa.indexing.doc_loader import LoadedDocumentation, ColumnDoc
import re

# Only string-like columns are candidates for value linking. Numeric,
# date, and key columns don't need it — a user says "Athens" or "Verified",
# not a specific balance value they expect us to match literally.
_STRING_TYPE_HINTS = ("CHAR", "VARCHAR", "TEXT", "ENUM")

# Columns above this many distinct values are treated as high-cardinality
# (names, IDs, free text) and skipped — value linking targets categorical
# columns like status/type/city, not unique identifiers.
MAX_DISTINCT_FOR_CATEGORICAL = 100


@dataclass
class ValueMatch:
    """A literal from the user question matched to a real column value."""
    table_name: str
    column_name: str
    matched_value: str
    query_literal: str


@dataclass
class ValueIndex:
    """
    Maps categorical column values to their (table, column) location, so a
    literal in a user question ("Athens", "Verified") can be linked to the
    actual column it belongs to. Prevents the SQL generator from inventing
    WHERE-clause values that don't exist in the data.
    """
    # {lowercased_value: [(table, column, original_value), ...]}
    value_map: Dict[str, List[Tuple[str, str, str]]] = field(default_factory=dict)

    @classmethod
    def build(cls, doc: LoadedDocumentation) -> "ValueIndex":
        """
        Builds the value index by querying the live database for the distinct
        values of each low-cardinality string column. Runs once, offline.
        """
        engine = get_db_engine()
        schema = get_schema_name()
        value_map: Dict[str, List[Tuple[str, str, str]]] = {}

        candidates = cls._pick_candidate_columns(doc, engine, schema)
        print(f"  [value_index] Indexing {len(candidates)} categorical column(s)...")

        with engine.connect() as conn:
            for col in candidates:
                safe_col = quoted_name(col.column_name, quote=True)
                safe_table = quoted_name(col.table_name, quote=True)
                try:
                    query = text(
                        f"SELECT DISTINCT {safe_col} FROM {safe_table} "
                        f"WHERE {safe_col} IS NOT NULL LIMIT {MAX_DISTINCT_FOR_CATEGORICAL + 1}"
                    )
                    rows = conn.execute(query).fetchall()
                except Exception:
                    continue

                # Skip if it turned out to be high-cardinality after all
                if len(rows) > MAX_DISTINCT_FOR_CATEGORICAL:
                    continue

                for row in rows:
                    val = str(row[0]).strip()
                    if not val:
                        continue
                    key = val.lower()
                    value_map.setdefault(key, []).append(
                        (col.table_name, col.column_name, val)
                    )

        print(f"  [value_index] Indexed {len(value_map)} distinct value(s).")
        return cls(value_map=value_map)

    @staticmethod
    def _pick_candidate_columns(doc, engine, schema) -> List[ColumnDoc]:
        """
        Selects which columns to index: string-typed columns only. Uses the
        documented data_type to filter — we don't want to run DISTINCT on
        numeric/date/key columns.
        """
        candidates = []
        for col in doc.columns:
            dtype = col.data_type.upper()
            if any(hint in dtype for hint in _STRING_TYPE_HINTS):
                candidates.append(col)
        return candidates

    def link_values(self, question: str) -> List[ValueMatch]:
        """
        Scans a user question for literals that match indexed column values.

        Uses WORD-BOUNDARY matching, not naive substring matching. A plain
        substring check produces false positives that silently corrupt the
        generated SQL — e.g. the word 'highest' contains 'high', which would
        wrongly match the risk_profile value 'High' and inject a spurious
        WHERE risk_profile = 'High' filter into a query that never asked for it.

        Multi-word values are matched as whole phrases with boundaries on
        both sides.
        """
        matches: List[ValueMatch] = []
        q_lower = question.lower()

        for value_key, locations in self.value_map.items():
            if len(value_key) < 3:
                continue

            # Word-boundary match: the value must appear as a whole word/phrase,
            # not as a fragment inside a longer word. A plural suffix is
            # tolerated ('ATMs' → 'ATM', 'branches' → 'Branch'), still bounded,
            # so 'highest' does NOT match 'High'.
            pattern = r"(?<!\w)" + re.escape(value_key) + r"(?:s|es)?(?!\w)"
            if not re.search(pattern, q_lower):
                continue

            for table_name, column_name, original in locations:
                matches.append(ValueMatch(
                    table_name=table_name,
                    column_name=column_name,
                    matched_value=original,
                    query_literal=value_key,
                ))
        return matches

    def values_by_column(self, tables: Optional[List[str]] = None) -> Dict[Tuple[str, str], List[str]]:
        """
        Inverse view of the index: {(table, column): [distinct values]}, optionally
        restricted to some tables. Lets the SQL generator SEE the real categorical
        values (codes like 'WD', Greek values like 'Κρήτη') and map the user's words
        to them — exact-match linking alone cannot bridge 'withdrawals' → 'WD' or
        'Crete' → 'Κρήτη' (Q16, Q20 on 18/10).
        """
        wanted = set(tables) if tables else None
        out: Dict[Tuple[str, str], List[str]] = {}
        for locations in self.value_map.values():
            for table_name, column_name, original in locations:
                if wanted is not None and table_name not in wanted:
                    continue
                out.setdefault((table_name, column_name), []).append(original)
        for key in out:
            out[key] = sorted(set(out[key]))
        return out