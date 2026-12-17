"""
Self-consistency voting of Project 1 (agents/self_consistency.py) matches tables and columns by NAME (25/11).
Reproduces the B2 failure: three drafts in different orders, one of them skipping a table and one skipping a
column; nothing may be lost, and the majority meaning must win. Embeddings are faked (no API call).

Run:  PYTHONPATH=. python3proj tests/test_self_consistency_names.py
"""
import sys

import numpy as np

import agents.self_consistency as SC
from models.schemas import ColumnAnalysis, DocumentationOutput, TableDocumentation


def fake_embed(texts):                              # identical texts -> identical vectors, others far apart
    out = []
    for t in texts:
        v = np.zeros(64)
        v[hash(t.lower()) % 64] = 1.0
        out.append(v)
    return out


SC.get_embeddings_batch = fake_embed
col = lambda n, name: ColumnAnalysis(column_name=n, inferred_business_name=name, data_type="INT",
                                     business_description=f"{name}.", needs_human_feedback=False)
tab = lambda n, cols: TableDocumentation(table_name=n, inferred_business_entity=n.title(), table_description="d", columns=cols)
doc = lambda tables: DocumentationOutput(tables=tables, overall_summary="s", requires_human_feedback=False, relationships=[])

branch = lambda order: tab("dim_branch_2", [col(c, {"column_1": "Branch Key", "column_2": "Branch Code", "column_3": "Branch Name"}[c]) for c in order])
acct = tab("dim_account_2", [col("column_1", "Account Key")])
s1 = doc([acct, branch(["column_1", "column_2", "column_3"])])
s2 = doc([branch(["column_2", "column_1", "column_3"]), acct])        # other table and column order
s3 = doc([acct])                                                      # skipped the branch table entirely
s3b = doc([acct, tab("dim_branch_2", [col("column_1", "Branch Key"), col("column_3", "Shop Title")])])  # skipped a column

passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


out = SC.apply_self_consistency([s3, s1, s2])                         # the skipping draft first (worst case)
names = [t.table_name for t in out.tables]
check("table skipped by the FIRST draft is kept", "dim_branch_2" in names, names)
b = next(t for t in out.tables if t.table_name == "dim_branch_2")
check("all its columns kept despite different column orders", sorted(c.column_name for c in b.columns) == ["column_1", "column_2", "column_3"],
      [c.column_name for c in b.columns])
out = SC.apply_self_consistency([s1, s2, s3b])
b = next(t for t in out.tables if t.table_name == "dim_branch_2")
check("column skipped by one draft is kept (voted by the other two)", "column_2" in [c.column_name for c in b.columns])
c3 = next(c for c in b.columns if c.column_name == "column_3")
check("majority meaning wins (2x 'Branch Name' vs 1x 'Shop Title')", c3.inferred_business_name == "Branch Name", c3.inferred_business_name)
check("single sample returned unchanged", SC.apply_self_consistency([s1]).tables[1].table_name == "dim_branch_2")
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
