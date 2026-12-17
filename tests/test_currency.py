"""
Invented currencies (dashboard/narrator.strip_unstated_currency, 07/12): held-out 2 key findings wrote
'$300,342,984.20' and '$360,143,116.01' for a Greek bank whose documentation names no currency for these amounts.
A currency named by the question / columns / labels (e.g. 'Legal Cost (EUR)') is kept. Fake LLM, no API.

Run:  PYTHONPATH=. python3proj tests/test_currency.py
"""
import sys

from langchain_core.runnables import RunnableLambda

from dashboard.chart_spec import build_chart_spec
from dashboard.narrator import Narration, ExecutiveSummary, narrate, strip_unstated_currency, summarize_dashboard
from dashboard.pipeline import DashboardItem

passed = failed = 0


def check(name, cond, info=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))


s = strip_unstated_currency
check("'$' with no currency in the context removed",
      s("The total amount reached $300,342,984.20 in 2025.", "transaction amount 2025") ==
      "The total amount reached 300,342,984.20 in 2025.")
check("'EUR' kept when the question names it",
      s("The highest cost is 554.98 EUR.", "What is the average Legal Cost (EUR) per Law Firm Name?") ==
      "The highest cost is 554.98 EUR.")
check("'€' removed, 'euros' in the context keeps it",
      s("Average €1,015.", "amount") == "Average 1,015." and s("Average €1,015.", "amount in euros") == "Average €1,015.")
check("'USD 50' removed without a USD in the context", s("Fees of USD 50 per month.", "fee") == "Fees of 50 per month.")
check("negative amount '$-12.5' -> '-12.5'", s("Net $-12.5.", "net") == "Net -12.5.")
check("'Europe' in the context does not count as euro", s("€20", "region Europe") == "20")
check("text without currency unchanged", s("Company 1 has 76% negative posts.", "x") == "Company 1 has 76% negative posts.")


class FakeLLM:
    def __init__(self, out):
        self.out = out

    def with_structured_output(self, schema):
        return RunnableLambda(lambda pv: self.out)


spec = build_chart_spec(["month", "total_amount"], [["2025-01", 25402.5], ["2025-02", 22874.25]], "trend")
n, ok, issues = narrate("transactions in 2025", "What is the total Transaction Amount per month in 2025?", "trend", spec,
                        ["month", "total_amount"], [["2025-01", 25402.5], ["2025-02", 22874.25]],
                        llm=FakeLLM(Narration(title="Monthly amount", insight="January reached $25,402.5.")))
check("narrator insight: invented '$' removed", ok and n.insight == "January reached 25,402.5.", (ok, n.insight, issues))

items = [DashboardItem("q1", "trend", False, "answered", "", columns=["m", "amount"], rows=[["2025-01", 25402.5]],
                       title="Amount", insight="January 25,402.5."),
         DashboardItem("q2", "kpi", True, "answered", "", columns=["total"], rows=[[300342984.2]],
                       title="Total", insight="300,342,984.2 in total.")]
bullets, grounded = summarize_dashboard("transactions in 2025", items, llm=FakeLLM(ExecutiveSummary(
    bullets=["The total reached $300,342,984.2.", "January had $25,402.5."])))
check("summary bullets: invented '$' removed", bullets == ["The total reached 300,342,984.2.", "January had 25,402.5."], bullets)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
