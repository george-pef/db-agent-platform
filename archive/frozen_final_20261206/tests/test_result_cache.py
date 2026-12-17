"""
Result cache in dashboard/pipeline._ask: the same question on the same documentation and database is not run
again within the TTL; refusals are not cached; another database or a changed question misses. Fake Q&A.

Run:  PYTHONPATH=. python3proj tests/test_result_cache.py
"""
import os, sys

import dashboard.pipeline as P
from dashboard.planner import PlanItem

calls = []


def fake(question, request, item, doc_path):
    calls.append(question)
    return {"status": "refused" if "unknown" in question else "answered", "sql": "SELECT 1", "final": None}


P._ask_uncached = fake
item = PlanItem(question="q", purpose="comparison", measure="", dimensions=[], time_grain=None, rationale="")
doc = "generated_docs/schema_1_updated_documentation.json"
passed = failed = 0


def check(name, cond):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


os.environ["DB_NAME"] = "crm_dw"
P._ask("How many processes per law firm?", "r", item, doc)
P._ask("How many  processes per LAW firm? ", "r", item, doc)
check("same question (spacing/case) → run once", len(calls) == 1)
P._ask("What is the total cost per law firm?", "r", item, doc)
check("different question → runs", len(calls) == 2)
os.environ["DB_NAME"] = "social_db"
P._ask("How many processes per law firm?", "r", item, doc)
check("another database → runs", len(calls) == 3)
P._ask("unknown metric per firm", "r", item, doc); P._ask("unknown metric per firm", "r", item, doc)
check("refusals are not cached", len(calls) == 5)
P._cache.clear(); os.environ["DB_NAME"] = "crm_dw"
k = P._cache_key("x", doc); P._cache[k] = (0, {"status": "answered"})
P._ask("x", "r", item, doc)
check("expired entry → runs again", len(calls) == 6)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
