"""
Parallel SQL candidates (qa/agents/sql_generator, qa/agents/refiner): samples are requested in parallel and
identical SQL is executed once, with the outcome shared so the self-consistency vote is unchanged.
No LLM, no DB (both are faked).

Run:  PYTHONPATH=. python3proj tests/test_parallel_candidates.py
"""
import sys, threading, time

import qa.agents.refiner as R
import qa.agents.sql_generator as G
from qa.agents.candidate_selector import select_best_candidate
from qa.agents.sql_executor import ExecutionResult
from qa.agents.sql_generator import SQLCandidate

passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra and not cond else ""))


# generation: three samples, requested concurrently
active, peak = [0], [0]
lock = threading.Lock()


def fake_gen(question, linked, name, instr, temperature):
    with lock:
        active[0] += 1; peak[0] = max(peak[0], active[0])
    time.sleep(0.2)
    with lock:
        active[0] -= 1
    return SQLCandidate(sql="SELECT 1", strategy=name)


G._generate_with_strategy = fake_gen
t0 = time.time()
cands = G._strategy_direct("q", None)
check("3 candidates generated", len(cands) == 3)
check("generated in parallel (one round-trip, not three)", peak[0] == 3 and time.time() - t0 < 0.5, (peak[0], time.time() - t0))

# refinement: identical SQL executed once, the vote still sees three candidates
runs = []


def fake_refine(question, linked, c):
    runs.append(c.sql)
    return R.RefinedCandidate(sql=c.sql, strategy=c.strategy,
                              result=ExecutionResult(success=True, columns=["n"], rows=[(60,)], row_count=1))


R.refine_candidate = fake_refine
cands = [SQLCandidate("SELECT COUNT(*) FROM dim_branch", "direct"), SQLCandidate("select count(*)  from dim_branch;", "direct"),
         SQLCandidate("SELECT COUNT(DISTINCT branch_key) FROM dim_branch", "direct")]
refined = R.refine_all_candidates("How many branches?", None, cands)
check("duplicate SQL executed once (2 runs for 3 candidates)", len(runs) == 2, runs)
check("three refined candidates returned", len(refined) == 3)
win = select_best_candidate(refined)
check("selection still sees all three", win.winner is not None, win)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
