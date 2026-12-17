"""
Best-practice questions for the data steward (feedback of the work supervisor, 25/11): besides flagging the columns
it could not interpret, the system asks the business questions that decide how the data must be analysed.

Generated deterministically from the documentation (and, for contradictions, from the data):
  DATES        a fact with several dates: which one do reports use by default?
  SNAPSHOT     balances / outstanding amounts / limits: snapshot values that must not be summed over time?
  ACTIVE       'active' / 'current' flags: what counts as active, should inactive rows be excluded by default?
  CURRENCY     amounts next to a currency: transaction currency or a converted base currency?
  FISCAL       fiscal year / quarter columns: when does the fiscal year start?
  CONFLICT     a flag and a text column that describe the same thing and disagree in the data
               (e.g. is_resolved = 1 while the outcome says 'Pending'): which one is authoritative?
The answers are stored with tools/steward.py as persistent overrides.
"""
import re
from typing import Dict, List

_DATE = re.compile(r"\b(date|day|timestamp)\b|_date$|_dt$|date_key$", re.I)
_SNAPSHOT = re.compile(r"\b(balance|outstanding|stock|inventory|limit)\b", re.I)
_ACTIVE = re.compile(r"\b(active|current|valid|enabled)\b", re.I)
_AMOUNT = re.compile(r"\b(amount|value|cost|revenue|fee|price|budget|balance)\b", re.I)
_FISCAL = re.compile(r"\bfiscal\b", re.I)
_CONFLICT_MIN = 0.05            # share of rows where the two columns disagree


def _label(c) -> str:
    return c.get("inferred_business_name") or c["column_name"]


def _text(c) -> str:
    """Column name and business name, once with underscores as spaces (agents sometimes answer in snake_case:
    'is_active' must match the word 'active') and once as they are (for patterns such as '_dt$')."""
    raw = f"{c['column_name']} {_label(c)}"
    return f"{raw.replace('_', ' ')} {raw}"


def generate(doc: Dict, conn=None) -> List[Dict]:
    """[{rule, table, columns, question}]; conn (SQLAlchemy connection) enables the CONFLICT check."""
    out = []
    for t in doc.get("tables", []):
        cols, name = t.get("columns", []), t["table_name"]
        text_of = lambda c: _text(c)
        dates = [c for c in cols if _DATE.search(text_of(c)) and not re.search(r"scd|effective|end_date|valid", text_of(c), re.I)]
        if len(dates) >= 2 and name.lower().startswith(("fact", "t_")):
            out.append({"rule": "DATES", "table": name, "columns": [c["column_name"] for c in dates],
                        "question": f"{t.get('inferred_business_entity', name)} has several dates ("
                                    + ", ".join(_label(c) for c in dates) + "). Which one should reports use by default?"})
        for c in cols:
            if (_SNAPSHOT.search(text_of(c)) and re.search(r"DEC|NUM|FLOAT|DOUBLE", c.get("data_type", ""), re.I)
                    and name.lower().startswith(("fact", "t_"))):          # attributes of dimensions are not summed
                out.append({"rule": "SNAPSHOT", "table": name, "columns": [c["column_name"]],
                            "question": f"Is '{_label(c)}' ({name}.{c['column_name']}) a snapshot value that must not be "
                                        f"summed over time? If so, which date gives its current value?"})
            if _ACTIVE.search(text_of(c)) and "TINYINT" in c.get("data_type", "").upper() and not re.search(r"scd", c["column_name"], re.I):
                out.append({"rule": "ACTIVE", "table": name, "columns": [c["column_name"]],
                            "question": f"What exactly counts as '{_label(c)}' in {t.get('inferred_business_entity', name)}, "
                                        f"and should reports exclude the other rows by default?"})
        amounts = [c for c in cols if _AMOUNT.search(text_of(c)) and re.search(r"DEC", c.get("data_type", ""), re.I)]
        if amounts and any(re.search(r"currency", text_of(c), re.I) for c in cols):
            out.append({"rule": "CURRENCY", "table": name, "columns": [c["column_name"] for c in amounts],
                        "question": f"Are the amounts of {t.get('inferred_business_entity', name)} ("
                                    + ", ".join(_label(c) for c in amounts[:4]) + ") in the currency of each record or "
                                    "converted to a base currency? Which one should totals use?"})
        if any(_FISCAL.search(text_of(c)) for c in cols):
            out.append({"rule": "FISCAL", "table": name, "columns": [c["column_name"] for c in cols if _FISCAL.search(text_of(c))],
                        "question": "When does the fiscal year start, and should 'year' in a question mean the calendar or the fiscal year?"})
        if conn is not None:
            out += _conflicts(name, cols, conn)
    return out


def _conflicts(table: str, cols: List[Dict], conn) -> List[Dict]:
    """A 0/1 flag and a text column whose values contain the flag's word ('resolved'), compared in the data."""
    from sqlalchemy import text
    out = []
    flags = [c for c in cols if c.get("data_type", "").upper().startswith("TINYINT(1)")]
    texts = [c for c in cols if re.search(r"CHAR|TEXT", c.get("data_type", ""), re.I)]
    for f in flags:
        # the flag's word from its column name or, for anonymised names (column_14), from its business name
        words = []
        for src in (f["column_name"], _label(f)):
            w = re.split(r"[_ ]", re.sub(r"^(is|has)[_ ]", "", src.strip(), flags=re.I))[0].lower()
            if len(w) >= 4 and w not in words:
                words.append(w)
        for tcol in texts:
            try:
                rows = conn.execute(text(
                    f"SELECT `{tcol['column_name']}`, SUM(`{f['column_name']}` = 1), COUNT(*) FROM `{table}` "
                    f"GROUP BY `{tcol['column_name']}` LIMIT 50")).all()
            except Exception:
                continue
            labels = [str(r[0] or "") for r in rows]
            word = next((w for w in words if any(w in l.lower() for l in labels)), None)
            if word is None:
                continue
            total = sum(int(r[2]) for r in rows)
            # disagreement: text says <word> but flag 0, or text says something else but flag 1
            bad = sum((int(r[2]) - int(r[1] or 0)) if word in str(r[0] or "").lower() else int(r[1] or 0) for r in rows)
            share = bad / total if total else 0
            if share >= _CONFLICT_MIN:
                example = next((str(r[0]) for r in rows if word not in str(r[0] or "").lower() and int(r[1] or 0) > 0), "")
                out.append({"rule": "CONFLICT", "table": table, "columns": [f["column_name"], tcol["column_name"]],
                            "question": f"'{_label(f)}' and '{_label(tcol)}' disagree in {100 * share:.0f}% of the rows of "
                                        f"{table}" + (f" (e.g. {f['column_name']} = 1 while {tcol['column_name']} = "
                                                     f"'{example}')" if example else "")
                                        + ". Which one is authoritative for reporting?"})
    return out
