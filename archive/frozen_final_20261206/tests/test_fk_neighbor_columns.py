"""
Schema linking, one-hop expansion along documented foreign keys (live 29/11, schema_1_updated): "branches per city"
retrieved dim_branch.geography_key and dim_law_firm.city but not dim_geography.city, so the SQL joined branches to
law firms. fk_neighbor_columns adds an attribute of the table a retrieved foreign key refers to when the question
names it; keys, codes and numbers of that table are never added. No LLM, no API (retrieval is given by hand).

Run:  PYTHONPATH=. python3proj tests/test_fk_neighbor_columns.py
"""
import pickle
import sys

from qa.agents.schema_linker import fk_neighbor_columns
from qa.indexing.index_cache import _cache_path

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   ({detail})" if detail and not cond else ""))


def bundle(doc):
    return pickle.load(open(_cache_path(doc), "rb"))


def cols(b, *refs):
    by = {(e.column.table_name, e.column.column_name): e.column for e in b.catalog.entries}
    return [by[tuple(r.split("."))] for r in refs]


def added(b, q, *refs):
    return [f"{c.table_name}.{c.column_name}" for c in fk_neighbor_columns(q, cols(b, *refs), b.catalog, b.doc.relationships)]


U = bundle("generated_docs/schema_1_updated_documentation.json")
B2 = bundle("generated_docs/crm_dw_anonymized_2_documentation.json")
live = ["dim_branch.branch_key", "dim_branch.geography_key", "dim_branch.branch_name", "dim_law_firm.city"]
r = added(U, "How many branches do we have per city?", *live)
check("live case: dim_geography.city added", r == ["dim_geography.city"], r)
r = added(U, "How many customers do we have in each region?", "dim_customer.customer_key", "dim_customer.geography_key")
check("region of the customer's geography", r == ["dim_geography.region"], r)
r = added(U, "How many accounts do we have per product?", "dim_account.account_key", "dim_account.product_key")
check("no code/number/key of the referenced table ('per product')", r == [], r)
r = added(U, "How many branches do we have per city?", "dim_branch.branch_key", "dim_branch.branch_name")
check("no foreign key retrieved -> nothing added", r == [], r)
r = added(U, "How many branches per city?", "dim_geography.geography_key")
check("primary key retrieved (one side) -> nothing added from the many side", r == [], r)
r = added(B2, "What percentage of loan payments were late each year?", "fact_loan_payment_2.column_3")
check("B2 (column_N names): business names are used", r == [] or all(x.startswith("dim_") for x in r), r)
r = fk_neighbor_columns("per city", cols(U, *live), U.catalog, None)
check("no relationships given (server /api/qa, insights) -> unchanged behaviour", r == [], r)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
