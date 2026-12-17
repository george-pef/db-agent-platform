"""
Golden examples (qa/golden.py, qa/runner.py, qa/agents/sql_generator.py): store, exact-match cache in ask(),
few-shot formatting, suggestions from wrong answers, result signature. Temporary store; DB and LLM faked.

Run:  PYTHONPATH=. python3proj tests/test_golden.py
"""
import sys
import tempfile

import qa.golden as G

G.DIR = tempfile.mkdtemp()
DOC = "generated_docs/test_doc_documentation.json"
passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


G.add(DOC, "How many branches does the bank have?", "SELECT COUNT(*) FROM dim_branch", "correct", result_sig="abc")
check("normalised exact match (case, punctuation, spaces)", G.exact_match(DOC, "how many  branches does the bank have") is not None)
check("different question -> no match", G.exact_match(DOC, "How many branches per city?") is None)
G.add(DOC, "How many branches does the bank have?", "SELECT 1", "wrong", reason="counts inactive branches too")
check("a new verdict replaces the old one", G.exact_match(DOC, "How many branches does the bank have?") is None and len(G.load(DOC)) == 1)
sug = G.suggestions(DOC)
check("wrong answer becomes a suggestion with its reason", sug and sug[0]["reason"] == "counts inactive branches too")
G.add(DOC, "Total amount per channel?", "SELECT ch.channel_name, SUM(t.amount) FROM fact_transaction t JOIN dim_channel ch ON t.channel_key = ch.channel_key GROUP BY ch.channel_name", "correct")
txt = G.format_examples(G.verified(DOC))
check("few-shot block lists verified question and SQL", "VERIFIED EXAMPLES" in txt and "SUM(t.amount)" in txt)
check("signature ignores row order and float noise", G.signature(["a", "n"], [("x", 1.0), ("y", 2.00001)]) == G.signature(["a", "n"], [("y", 2.0), ("x", 1)]))
check("signature differs on different values", G.signature(["n"], [(1,)]) != G.signature(["n"], [(2,)]))
check("no verified examples -> no embedding call", G.similar_examples("generated_docs/empty_documentation.json", "q") == [])

# runner: a verified question is answered with its SQL, without the workflow
import qa.runner as R
from qa.agents.sql_executor import ExecutionResult
import qa.agents.sql_executor as X
import qa.agents.answer_synthesizer as A
X.execute_sql = lambda sql, *a, **k: ExecutionResult(success=True, columns=["n"], rows=[(60,)], row_count=1)
A.synthesize_answer = lambda q, o: A.FinalAnswer(answer="The bank has 60 branches.", sql=o.winner.sql, result=o.winner.result)
G.add(DOC, "How many branches does the bank have?", "SELECT COUNT(*) FROM dim_branch", "correct")


class NoGraph:
    def invoke(self, *a, **k):
        raise AssertionError("the workflow must not run for a verified question")


out = R.ask(NoGraph(), "How many branches does the bank have?", DOC)
check("verified question answered from the cache", out["status"] == "answered" and out.get("source") == "verified"
      and out["sql"] == "SELECT COUNT(*) FROM dim_branch", out)
try:
    R.ask(NoGraph(), "How many branches does the bank have?", DOC, use_golden=False)
    check("use_golden=False runs the workflow (regression)", False)
except AssertionError:
    check("use_golden=False runs the workflow (regression)", True)
import os
os.environ["QA_NO_GOLDEN"] = "1"
check("evaluation mode: no cache, no examples", G.exact_match(DOC, "How many branches does the bank have?") is None and not G.verified(DOC))
os.environ.pop("QA_NO_GOLDEN")
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
