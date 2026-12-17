"""
Same-pipeline documentation for the final Q&A comparison (05/12, option β): the deterministic completion steps that
Project 1 runs since 03–05/12 (database FKs and profiler samples the LLM left out) are applied to the documentation
of every condition, so A, C and B2 differ only in what the agents wrote. The originals are NOT modified; completed
copies go to generated_docs/eval_v2/. No LLM: only the profiler queries of the database.

  PYTHONPATH=. python3proj evaluation/complete_docs_v2.py
"""
import json
import os

from dotenv import load_dotenv

load_dotenv(".env")
from agents.db_profiler import _profile_table_cluster
from agents.doc_merger import _ensure_database_fks, _ensure_profile_samples, _inject_fk_hints_into_profile
from core.database import get_schema_name
from models.schemas import DocumentationOutput

DOCS = {"A": "generated_docs/schema_1_documentation.json",
        "C": "generated_docs/crm_dw_cryptic_documentation.json",
        "B2": "generated_docs/crm_dw_anonymized_2_documentation.json"}
OUT = "generated_docs/eval_v2"


def main():
    os.makedirs(OUT, exist_ok=True)
    for cond, path in DOCS.items():
        doc = DocumentationOutput.model_validate(json.load(open(path, encoding="utf-8")))
        prof, fks = _profile_table_cluster([t.table_name for t in doc.tables], get_schema_name())
        if "error" in prof:
            raise SystemExit(f"{cond}: profiler error {prof['error']}")
        doc, added = _ensure_database_fks(doc, fks)
        doc, filled = _ensure_profile_samples(doc, _inject_fk_hints_into_profile(prof, fks))
        out = os.path.join(OUT, os.path.basename(path))
        open(out, "w", encoding="utf-8").write(doc.model_dump_json(indent=2))
        empty = sum(1 for t in doc.tables for c in t.columns if not c.sample_values)
        print(f"{cond}: {len(doc.relationships)} relationships (+{len(added)}), {len(filled)} columns got samples, "
              f"{empty} still empty -> {out}")


if __name__ == "__main__":
    main()
