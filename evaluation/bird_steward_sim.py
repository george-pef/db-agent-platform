"""
Human-in-the-loop on the unseen BIRD bank (06/12): what the new opaque-column rule sends to the data steward, and
what Q&A gains when a steward answers only those questions.

  1. generated_docs/bird_financial_flagged_documentation.json  - Project 1's documentation as the pipeline now
     produces it: the opaque columns (A4..A16) flagged and marked unconfirmed (agents/doc_merger._flag_opaque_columns).
  2. generated_docs/bird_financial_steward_documentation.json  - the same after a steward answered ONLY the flagged
     columns. The steward's answers are BIRD's own human column descriptions (database_description/*.csv), applied
     as persistent overrides (core/overrides.apply). Every other column keeps Project 1's text; coded values
     (POPLATEK..., A/B/C/D) stay unexplained, since no question was asked about them.

  PYTHONPATH=. python3proj evaluation/bird_steward_sim.py
"""
import copy
import csv
import glob
import json
import os

from agents.doc_merger import _flag_opaque_columns
from core import overrides
from models.schemas import DocumentationOutput

SRC = "generated_docs/bird_financial_documentation.json"
DESC = "benchmarks/bird_download/extracted/minidev/MINIDEV/dev_databases/financial/database_description"
OUT_FLAGGED = "generated_docs/bird_financial_flagged_documentation.json"
OUT_STEWARD = "generated_docs/bird_financial_steward_documentation.json"


def main():
    doc = DocumentationOutput.model_validate(json.load(open(SRC, encoding="utf-8")))
    doc, flagged = _flag_opaque_columns(doc)
    open(OUT_FLAGGED, "w", encoding="utf-8").write(doc.model_dump_json(indent=2))
    human = {}
    for f in glob.glob(os.path.join(DESC, "*.csv")):
        t = os.path.basename(f)[:-4]
        for r in csv.DictReader(open(f, encoding="utf-8-sig", errors="replace")):
            human[f"{t}.{r['original_column_name'].strip()}"] = r
    answers = []
    for k in flagged:
        t, c = k.split(".", 1)
        h = human.get(k, {})
        name = (h.get("column_name") or "").strip() or (h.get("column_description") or "").strip()
        desc = " ".join(x.strip() for x in (h.get("column_description"), h.get("value_description")) if x and x.strip())
        if not name:                                   # BIRD itself: "not useful"
            name, desc = f"Unused attribute {c}", "Not used; its meaning is not documented by the bank."
        answers.append({"table": t, "column": c, "business_name": name[:1].upper() + name[1:], "description": desc,
                        "source": "steward (BIRD human description)"})
    d = json.loads(doc.model_dump_json())
    applied = overrides.apply(d, answers)
    open(OUT_STEWARD, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=2))
    print(f"{len(flagged)} opaque columns flagged -> {OUT_FLAGGED}")
    print(f"{len(applied)} steward answers applied -> {OUT_STEWARD}")
    for a in answers:
        print(f"  {a['table']}.{a['column']}: {a['business_name']}")


if __name__ == "__main__":
    main()
