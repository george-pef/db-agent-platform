import re
from dataclasses import dataclass
from typing import List, Optional, Any
from sqlalchemy import text
from core.database import get_db_engine

# Keywords that indicate a write/DDL operation. The Q&A system must only
# ever READ. Even though we'll eventually use a read-only DB user, blocking
# these at the application layer too is defense-in-depth (and protects
# during development while still on the read-write dbagent user).
_FORBIDDEN_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "TRUNCATE", "ALTER", "CREATE",
    "REPLACE", "GRANT", "REVOKE", "MERGE", "CALL", "EXECUTE", "LOCK",
    "INTO OUTFILE", "LOAD DATA", "SET",
]
# 06/12: 'SET ' was matched as a substring, so 'LIMIT 1 OFFSET 1' was refused (BIRD gold B138); every keyword is now
# a whole word, and REPLACE(...) the string function stays allowed (a REPLACE statement cannot start with SELECT).

# Hard cap on rows returned, always injected if the query has no LIMIT.
DEFAULT_ROW_LIMIT = 1000

# Statement execution timeout (seconds) — prevents a full scan of the
# 500k-row transaction table from hanging the app.
QUERY_TIMEOUT_SECONDS = 15


@dataclass
class ExecutionResult:
    """Outcome of running one SQL candidate against the database."""
    success: bool
    columns: List[str]
    rows: List[tuple]
    row_count: int
    error: Optional[str] = None
    executed_sql: str = ""

    def is_empty(self) -> bool:
        return self.row_count == 0

    def preview(self, max_rows: int = 10) -> str:
        """Human-readable preview of the result set for prompts/logging."""
        if not self.success:
            return f"[ERROR] {self.error}"
        if self.is_empty():
            return "[EMPTY RESULT — 0 rows]"
        lines = [" | ".join(self.columns)]
        for row in self.rows[:max_rows]:
            lines.append(" | ".join(str(v) for v in row))
        if self.row_count > max_rows:
            lines.append(f"... ({self.row_count - max_rows} more rows)")
        return "\n".join(lines)


def _is_safe_select(sql: str) -> Optional[str]:
    """
    Validates that the SQL is a single read-only SELECT statement. Returns
    an error string if unsafe, or None if safe.
    """
    stripped = sql.strip().rstrip(";").strip()

    if not stripped:
        return "Empty query."

    # Must start with SELECT or WITH (CTE).
    lowered = stripped.lower()
    if not (lowered.startswith("select") or lowered.startswith("with")):
        return "Only SELECT/WITH (read-only) queries are allowed."

    # No stacked statements (defense against '; DROP TABLE ...').
    # Allow a single trailing semicolon only (already stripped above).
    if ";" in stripped:
        return "Multiple statements are not allowed."

    # Block forbidden keywords (word-boundary matched, case-insensitive).
    upper = stripped.upper()
    for kw in _FORBIDDEN_KEYWORDS:
        # Use word boundaries for single words; substring for phrases.
        if " " in kw:
            if kw in upper:
                return f"Forbidden operation detected: {kw.strip()}"
        else:
            pattern = rf"\b{kw}\b(?!\s*\()" if kw == "REPLACE" else rf"\b{kw}\b"
            if re.search(pattern, upper):
                return f"Forbidden operation detected: {kw}"

    return None


def _escape_colons(sql: str) -> str:
    """
    A colon before a word is a bind parameter for SQLAlchemy's text(); generated SQL has no parameters, so every such
    colon is literal (06/12: BIRD gold B990, LIKE '_:%:__.___' -> "a value is required for bind parameter '__'").
    """
    return re.sub(r"(?<![\w\\]):(?=\w)", r"\:", sql)


def _inject_limit(sql: str, limit: int) -> str:
    """
    Ensures the query has a LIMIT clause. If it already has one, leaves it
    alone; otherwise appends LIMIT. Aggregation-only queries (single-row
    results) are unaffected in practice.
    """
    stripped = sql.strip().rstrip(";").strip()
    if re.search(r"\blimit\s+\d+", stripped, re.IGNORECASE):
        return stripped
    return f"{stripped} LIMIT {limit}"


def execute_sql(sql: str, row_limit: int = DEFAULT_ROW_LIMIT) -> ExecutionResult:
    """
    Safely executes a read-only SQL query and returns an ExecutionResult.

    Safety layers (defense-in-depth, independent of DB-user privileges):
      1. Validates the statement is a single read-only SELECT/WITH.
      2. Blocks DDL/DML keywords and stacked statements.
      3. Injects a LIMIT if none is present (caps result size).
      4. Applies a statement timeout so a heavy scan can't hang the app.

    Errors (syntax, unknown column, timeout, etc.) are captured and returned
    in the result rather than raised — the SQL generator's Refiner stage uses
    these error strings as execution feedback to fix the query.
    """
    safety_error = _is_safe_select(sql)
    if safety_error:
        return ExecutionResult(
            success=False, columns=[], rows=[], row_count=0,
            error=f"Safety check failed: {safety_error}", executed_sql=sql,
        )

    safe_sql = _inject_limit(sql, row_limit)
    engine = get_db_engine()

    try:
        with engine.connect() as conn:
            # Per-statement timeout (MySQL-specific: max execution time in ms).
            try:
                conn.execute(text(f"SET SESSION MAX_EXECUTION_TIME={QUERY_TIMEOUT_SECONDS * 1000}"))
            except Exception:
                pass  # not fatal if the DB doesn't support it

            result = conn.execute(text(_escape_colons(safe_sql)))
            columns = list(result.keys())
            rows = [tuple(r) for r in result.fetchall()]

        return ExecutionResult(
            success=True, columns=columns, rows=rows,
            row_count=len(rows), executed_sql=safe_sql,
        )

    except Exception as e:
        # Return the DB error message — this is the external, checkable
        # signal the Refiner uses to correct the query.
        return ExecutionResult(
            success=False, columns=[], rows=[], row_count=0,
            error=str(e), executed_sql=safe_sql,
        )