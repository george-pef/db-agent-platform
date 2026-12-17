"""
Follow-up detection (social_orchestrator.is_followup): the conversation history is used only when a message
refers to the previous answer; a new request starts a new topic. No LLM, no DB.

Run:  PYTHONPATH=. python3proj tests/test_followup.py
"""
import sys

from social.pipeline.social_orchestrator import is_followup

H = [{"role": "user", "content": "Give me a dashboard of overdue legal processes"}, {"role": "assistant", "content": "..."}]
FOLLOW = [
    "show me the second chart as a line chart", "Show me that as a bar chart", "what about Company 3?", "and for 2025?",
    "make it a pie chart", "turn this into a table", "the first KPI per month", "chart 3 per region",
    "do the same for Company 2", "same but per quarter", "compare that with last year", "Now show it by region",
    "and Company 3?", "per quarter",
    "I want active and inactive branches", "include the closed accounts", "only for 2025", "but per region",
    "without the online channel", "I meant the number of accounts",
]
NEW = [
    "Give me a dashboard comparing law firms on number of processes, total legal cost and average cost per process",
    "Show me a line chart of the monthly average sentiment score per brand",
    "Give me a dashboard of customer complaints by region and channel",
    "How many customers do we have per segment?",
    "Which topics drive negative sentiment for each brand in the last month?",
    "Show me a bar chart of the first quarter revenue per branch",
    "Give me a dashboard of how sentiment evolved for each brand, highlighting Company 1",
    "Including all regions, give me a dashboard of complaints by channel and segment over the last two years",
]
passed = failed = 0
for t in FOLLOW:
    ok = is_followup(t, H); passed += ok; failed += not ok
    print(("PASS " if ok else "FAIL ") + "follow-up: " + t)
for t in NEW:
    ok = not is_followup(t, H); passed += ok; failed += not ok
    print(("PASS " if ok else "FAIL ") + "new request: " + t)
ok = not is_followup("show me that as a bar chart", []); passed += ok; failed += not ok
print(("PASS " if ok else "FAIL ") + "no history → never a follow-up")
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
