"""
Declared database FKs are carried into the documentation deterministically (agents/doc_merger._ensure_database_fks,
03/12). Reproduces the Condition C run: the LLM kept 37 of 45 FKs, dropping those of the large fact tables to the
small dimensions. Missing ones must be added with the entity names the agents gave, existing ones must not be
duplicated (case-insensitive), and FKs to tables outside the documentation must be ignored.

Run:  PYTHONPATH=. python3proj tests/test_database_fks.py
"""
import sys

from agents.doc_merger import _ensure_database_fks
from models.schemas import DocumentationOutput, ForeignKeyRelationship, TableDocumentation

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + cond, fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def table(name, entity):
    return TableDocumentation(table_name=name, inferred_business_entity=entity, table_description="", columns=[])


def doc(rels):
    return DocumentationOutput(
        tables=[table("T_TRX", "Transaction"), table("M_ACCT", "Account"), table("M_CHNL", "Channel"),
                table("M_BRNCH", "Branch")],
        overall_summary="", requires_human_feedback=False, relationships=rels)


fks = {"T_TRX": [{"source_table": "T_TRX", "source_column": "ACCT_NO", "target_table": "M_ACCT", "target_column": "ACCT_NO"},
                 {"source_table": "T_TRX", "source_column": "CHNL_NO", "target_table": "M_CHNL", "target_column": "CHNL_NO"},
                 {"source_table": "T_TRX", "source_column": "BRNCH_NO", "target_table": "M_BRNCH", "target_column": "BRNCH_NO"},
                 {"source_table": "T_TRX", "source_column": "CURR_NO", "target_table": "M_CURR", "target_column": "CURR_NO"}]}
kept = ForeignKeyRelationship(source_table="t_trx", source_column="acct_no", target_table="m_acct",
                              target_column="acct_no", relationship_label="Transaction belongs to Account")

res, added = _ensure_database_fks(doc([kept]), fks)
keys = [(r.source_table, r.source_column, r.target_table) for r in res.relationships]
check("missing FKs added (channel, branch)", sorted(added) == ["T_TRX.BRNCH_NO -> M_BRNCH.BRNCH_NO",
                                                             "T_TRX.CHNL_NO -> M_CHNL.CHNL_NO"])
check("existing FK not duplicated (case-insensitive)", len(res.relationships) == 3)
check("LLM label kept", res.relationships[0].relationship_label == "Transaction belongs to Account")
check("FK to an undocumented table ignored", not any(t == "M_CURR" for _, _, t in keys))
new = [r for r in res.relationships if r.source_column == "CHNL_NO"][0]
check("label from entity names", new.relationship_label == "Transaction references Channel")
check("marked as database_fk", new.relationship_source == "database_fk")

res2, added2 = _ensure_database_fks(res, fks)
check("idempotent", added2 == [] and len(res2.relationships) == 3)
res3, added3 = _ensure_database_fks(doc([]), {})
check("no declared FKs -> nothing added", added3 == [] and res3.relationships == [])

print(f"\n{ok}/{ok + fail} passed")
sys.exit(1 if fail else 0)
