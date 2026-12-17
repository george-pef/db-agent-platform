"""
Isolated test for qa/agents/schema_linker.mask_attribute_names (no LLM, no DB:
cached index bundles). The word 'brand' inside "per Brand Name" must not become
the filter topic_category = 'brand'; explicit values must still be linked; the
45 gold questions of the P2 evaluation must link exactly the same values.

Run:  PYTHONPATH=. python3proj tests/test_value_masking.py
"""
import json
import pickle

from qa.agents.schema_linker import mask_attribute_names
from qa.indexing.index_cache import _cache_path

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   ({detail})" if not cond else ""))
    passed += bool(cond)
    failed += not cond


def matches(b, q, mask=True):
    return {(m.table_name, m.column_name, m.matched_value)
            for m in b.value_index.link_values(mask_attribute_names(q, b.catalog) if mask else q)}


S = pickle.load(open(_cache_path("generated_docs/social_db_documentation.json"), "rb"))
BRAND = ("dim_topic", "topic_category", "brand")
check("'per Brand Name' no longer links topic_category='brand'",
      BRAND not in matches(S, "What is the total number of Retweets per Brand Name per month?"))
check("explicit topic category 'brand' still linked",
      BRAND in matches(S, "How many aspect mentions are in the topic category 'brand'?"))
# brands anonymised on 22/11 (real names -> Company 1 to 5)
check("brand values still linked ('Company 1')",
      any(m[2] == "Company 1" for m in matches(S, "Average sentiment per Brand Name for Company 1")))

for doc in ("generated_docs/schema_1_documentation.json", "generated_docs/crm_dw_anonymized_2_documentation.json"):
    b = pickle.load(open(_cache_path(doc), "rb"))
    gold = [g["question"] for g in json.load(open("evaluation/qa_gold_crm_dw.json", encoding="utf-8"))]
    diff = [q for q in gold if matches(b, q) != matches(b, q, mask=False)]
    check(f"gold questions unchanged ({doc.split('/')[-1]})", not diff, diff[:3])

# explicit table.column references (critic retry notes) are recognised
from qa.agents.schema_linker import explicit_columns
A = pickle.load(open(_cache_path("generated_docs/schema_1_documentation.json"), "rb"))
cols = explicit_columns("Share of complaints per Channel Name\n(Note: Group by dim_channel.channel_name and show its values. "
                        "Join it with: fact_customer_interaction.channel_key = dim_channel.channel_key.)", A.catalog)
keys = {(c.table_name, c.column_name) for c in cols}
check("explicit refs found (channel_name + both join keys)",
      {("dim_channel", "channel_name"), ("dim_channel", "channel_key"), ("fact_customer_interaction", "channel_key")} <= keys, keys)
check("no explicit refs in plain questions", explicit_columns("How many branches does the bank have?", A.catalog) == [])
gold = [g["question"] for g in json.load(open("evaluation/qa_gold_crm_dw.json", encoding="utf-8"))]
check("no gold question contains table.column refs (P2 unaffected)", all(not explicit_columns(q, A.catalog) for q in gold))

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
