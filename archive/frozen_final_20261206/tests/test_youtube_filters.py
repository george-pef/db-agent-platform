"""
Filters of the real-comment collector (evaluation/absa_youtube.py): Greek comments about hair care / products only,
no Greeklish, no health information, no @handles or links. No API call.

Run:  PYTHONPATH=. python3proj tests/test_youtube_filters.py
"""
import sys

from evaluation.absa_youtube import clean, keep

passed = failed = 0


def check(name, cond):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


check("Greek opinion about a shampoo is kept", keep("Το σαμπουάν μου λάδωσε τα μαλλιά και δεν μου άρεσε καθόλου"))
check("Greek comment not about hair or products is dropped", not keep("Πολύ ωραίο βίντεο, καλή συνέχεια σε όλους σας"))
check("Greeklish is dropped", not keep("To sampouan auto einai poly kalo gia ta mallia mou"))
check("too short is dropped", not keep("Ωραίο σαμπουάν"))
check("health information is dropped", not keep("Θέλω το λάδι γιατί πέφτουν τα μαλλιά μου μετά από ακτινοβολίες"))
check("@handle replaced by @user", clean("@maria_k το σαμπουάν είναι τέλειο") == "@user το σαμπουάν είναι τέλειο")
check("links removed", "http" not in clean("Δείτε εδώ https://example.com/x το λάδι μαλλιών"))
check("brand comment kept", keep("Το σαμπουάν της Company 1 μυρίζει υπέροχα αλλά είναι ακριβό για την ποσότητα"))
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
