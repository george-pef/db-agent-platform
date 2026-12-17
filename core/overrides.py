"""
Persistent data-steward overrides for the generated documentation (feedback of the work supervisor, 25/11):
corrections made by a person must survive when the documentation is generated again, otherwise every rerun
erases the steward's work.

Store: generated_docs/overrides/<schema>_overrides.json
  {"schema": "...", "overrides": [{"table": "M_CUST", "column": "ATTR2", "business_name": "Customer Type",
     "description": "...", "entity": null, "table_description": null, "source": "steward|human feedback|qa feedback",
     "reason": "...", "date": "2026-11-25"}]}
A column override sets the business name/description (fields left empty are kept) and clears the human-feedback
flag; a table override (column = null) sets the entity and/or the table description.
"""
import json
import os
import re
from datetime import date
from typing import Dict, List, Optional

DIR = "generated_docs/overrides"


def path_for(schema: str) -> str:
    return os.path.join(DIR, f"{schema}_overrides.json")


def load(schema: str) -> List[Dict]:
    p = path_for(schema)
    if not os.path.exists(p):
        return []
    return json.load(open(p, encoding="utf-8")).get("overrides", [])


def save(schema: str, overrides: List[Dict]) -> None:
    os.makedirs(DIR, exist_ok=True)
    json.dump({"schema": schema, "overrides": overrides}, open(path_for(schema), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


def upsert(schema: str, table: str, column: Optional[str] = None, business_name: str = "", description: str = "",
           entity: str = "", table_description: str = "", source: str = "steward", reason: str = "") -> Dict:
    """Adds or replaces the override of one column (or of the table when column is None)."""
    items = [o for o in load(schema) if not (o["table"] == table and o.get("column") == column)]
    o = {"table": table, "column": column, "business_name": business_name or None, "description": description or None,
         "entity": entity or None, "table_description": table_description or None, "source": source,
         "reason": reason, "date": date.today().isoformat()}
    items.append(o)
    save(schema, items)
    return o


def apply(doc: Dict, overrides: List[Dict]) -> List[str]:
    """Applies overrides to a documentation dict in place. Returns 'table.column' of what was applied."""
    applied = []
    tables = {t["table_name"]: t for t in doc.get("tables", [])}
    for o in overrides:
        t = tables.get(o["table"])
        if t is None:
            continue
        if not o.get("column"):
            if o.get("entity"):
                t["inferred_business_entity"] = o["entity"]
            if o.get("table_description"):
                t["table_description"] = o["table_description"]
            applied.append(o["table"])
            continue
        c = next((c for c in t.get("columns", []) if c["column_name"] == o["column"]), None)
        if c is None:
            continue
        if o.get("business_name"):
            c["inferred_business_name"] = o["business_name"]
        if o.get("description"):
            c["business_description"] = o["description"]
        # an answered opaque column is no longer unconfirmed (agents/doc_merger._flag_opaque_columns, 06/12)
        c["business_description"] = re.sub(r"\s*\(Unconfirmed:.*?data steward\.\)", "", c.get("business_description") or "")
        c["needs_human_feedback"] = False
        c["feedback_question"] = None
        applied.append(f"{o['table']}.{o['column']}")
    if applied:
        doc["requires_human_feedback"] = any(c.get("needs_human_feedback") for t in doc.get("tables", [])
                                             for c in t.get("columns", []))
    return applied


_QUESTION = re.compile(r"Table '([^']+)', Column '([^']+)'")


def capture_feedback(schema: str, doc: Dict, previous_questions: List[str], human_input: str) -> List[str]:
    """
    After the documentation writer has used the steward's answers, the columns that were asked about and are now
    resolved are stored as overrides, so the answers are not lost on the next regeneration.
    """
    if not human_input or not previous_questions:
        return []
    asked = {m.groups() for q in previous_questions for m in [_QUESTION.search(q)] if m}
    saved = []
    for t in doc.get("tables", []):
        for c in t.get("columns", []):
            if (t["table_name"], c["column_name"]) in asked and not c.get("needs_human_feedback") \
                    and "unresolved" not in (c.get("inferred_business_name") or "").lower():
                upsert(schema, t["table_name"], c["column_name"], c["inferred_business_name"], c["business_description"],
                       source="human feedback", reason=human_input[:300])
                saved.append(f"{t['table_name']}.{c['column_name']}")
    return saved
