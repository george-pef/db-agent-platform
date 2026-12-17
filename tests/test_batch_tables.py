"""
Each batch of Project 1 documents only its own tables, and the merged documentation has one entry per table and
per relationship (agents/doc_merger._keep_batch_tables / _dedupe_tables_and_relationships, 06/12). Reproduces the
BIRD financial run: 13 table entries for 8 tables, district documented twice (once guessing A4..A16, once asking
the steward). No LLM.

Run:  PYTHONPATH=. python3proj tests/test_batch_tables.py
"""
import sys

from agents.doc_merger import _dedupe_tables_and_relationships, _keep_batch_tables
from models.schemas import ColumnAnalysis, DocumentationOutput, ForeignKeyRelationship, TableDocumentation

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


def table(name, colname="A4", meaning="x"):
    return TableDocumentation(table_name=name, inferred_business_entity=name.title(), table_description="",
                              columns=[ColumnAnalysis(column_name=colname, inferred_business_name=meaning, data_type="INT",
                                                      sample_values=[], business_description="", needs_human_feedback=False)])


def rel(s, t):
    return ForeignKeyRelationship(source_table=s, source_column=f"{t}_id", target_table=t, target_column=f"{t}_id",
                                  relationship_label=f"{s} references {t}")


batch1 = ["account", "district", "disp", "loan"]
out = DocumentationOutput(tables=[table(t) for t in batch1 + ["order", "trans"]], overall_summary="",
                          requires_human_feedback=False, relationships=[rel("account", "district"), rel("order", "account")])
out, extra = _keep_batch_tables(out, batch1)
check("tables of another batch dropped", [t.table_name for t in out.tables] == batch1 and extra == ["order", "trans"], extra)
check("relationships kept", len(out.relationships) == 2)
_, none = _keep_batch_tables(out, [b.upper() for b in batch1])
check("case-insensitive, nothing more dropped", none == [])

tables = [table("district", meaning="Postal Code"), table("account"), table("District", meaning="Attribute A4")]
rels = [rel("account", "district"), rel("account", "district"), rel("order", "account")]
t2, r2 = _dedupe_tables_and_relationships(tables, rels)
check("one entry per table, the first kept", [t.table_name for t in t2] == ["district", "account"]
      and t2[0].columns[0].inferred_business_name == "Postal Code")
check("one entry per relationship", len(r2) == 2)

print(f"\n{ok}/{ok + fail} passed")
sys.exit(1 if fail else 0)
