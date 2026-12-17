"""
Privacy mode of the Project 1 profiler (agents/db_profiler.py, P1_PRIVACY=mask): personal / high-cardinality
values are replaced by their shape; business codes are kept. No DB, no LLM.

Run:  PYTHONPATH=. python3proj tests/test_privacy_mask.py
"""
import os
import sys

from agents.db_profiler import privacy_enabled, privacy_mask, shape

passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   {extra}" if extra and not cond else ""))


check("shape keeps structure, hides letters/digits", shape("Γιώργος Παπ.") == "Aaaaaaa Aaa." and shape("2104567890") == "9999999999")
check("long values are cut", shape("Λεωφόρος Κηφισίας 123, Μαρούσι 15123").endswith("…"))
names = privacy_mask(["Γιώργος Παπαδόπουλος", "Μαρία Κ."], 9800)
check("names (many distinct values) masked", names[0] == "Aaaaaaa Aaaaaaaaaaaa" and "Masked" in names[-1] and "9800" in names[-1], names)
m = privacy_mask(["giorgos.p@x.gr"], 3)
check("e-mail masked even with few values (shape only)", m[0] == "aaaaaaa.a@a.aa" and "Masked" in m[-1], m)
check("IBAN masked", "Masked" in privacy_mask(["GR1601101250000000012300695"], 5)[-1])
check("business codes kept", privacy_mask(["ATM", "BR", "WEB"], 6) == ["ATM", "BR", "WEB"])
check("marital status kept", privacy_mask(["Married", "Single"], 4) == ["Married", "Single"])
os.environ["P1_PRIVACY"] = "mask"
check("enabled by P1_PRIVACY=mask", privacy_enabled())
os.environ.pop("P1_PRIVACY")
check("disabled by default", not privacy_enabled())
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
