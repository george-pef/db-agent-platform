"""
Isolated test for dashboard/narrator.py critic loop with a FAKE LLM (no API, no DB).

Run:  PYTHONPATH=. python3proj tests/test_narrator_critic.py
"""
from langchain_core.runnables import RunnableLambda

from dashboard.chart_spec import build_chart_spec
from dashboard.narrator import Narration, narrate

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"   ({detail})" if not cond else ""))
    passed += bool(cond)
    failed += not cond


class FakeLLM:
    """Mimics llm.with_structured_output(Narration): returns the scripted answers in order."""
    def __init__(self, answers):
        self.answers, self.calls = list(answers), []

    def with_structured_output(self, schema):
        def run(prompt_value):
            self.calls.append(prompt_value.to_string())
            return self.answers.pop(0)
        return RunnableLambda(run)


cols = ["brand_name", "negative_share"]
rows = [["Company 1", 76.129], ["Company 4", 68.1818], ["Company 3", 57.9545]]
spec = build_chart_spec(cols, rows, "comparison")

# 1) grounded at first try
llm = FakeLLM([Narration(title="Negative share by brand", insight="Company 1 has the highest negative share at 76.13%, Company 3 the lowest at 57.95%.")])
n, ok, issues = narrate("compare brands", "negative share per brand", "comparison", spec, cols, rows, llm=llm)
check("grounded insight accepted at first try", ok and len(llm.calls) == 1, issues)

# 2) invented number → retry with feedback → fixed
llm = FakeLLM([Narration(title="t", insight="Company 1 is 18 points worse than Company 3 (76.13% vs 57.95%)."),
               Narration(title="t", insight="Company 1 has 76.13% negative posts versus 57.95% for Company 3.")])
n, ok, issues = narrate("compare brands", "negative share per brand", "comparison", spec, cols, rows, llm=llm)
check("invented difference triggers one retry", len(llm.calls) == 2)
check("retry prompt lists the rejected number", "'18'" in llm.calls[1], llm.calls[1][-300:])
check("retry accepted", ok and "76.13" in n.insight)

# 3) still wrong after retry → neutral insight, flagged
llm = FakeLLM([Narration(title="t", insight="Sentiment fell by 12.5%."), Narration(title="t", insight="It fell by 12.5%.")])
n, ok, issues = narrate("compare brands", "negative share per brand", "comparison", spec, cols, rows, llm=llm)
check("persistent hallucination → grounding_passed False", not ok and issues)
check("persistent hallucination → number-free insight", not any(ch.isdigit() for ch in n.insight), n.insight)

# 4) score written as a percentage (screenshot 25/10: "0.23%", "-61.51%") → rejected
sc_cols, sc_rows = ["topic_name", "avg_sentiment_score"], [["Quality", 0.0023], ["Pricing", -0.6151]]
sc_spec = build_chart_spec(sc_cols, sc_rows, "comparison")
llm = FakeLLM([Narration(title="t", insight="Quality is 0.23% while Pricing is -61.51%."),
               Narration(title="t", insight="Quality scores 0.00 while Pricing scores -0.62.")])
n, ok, issues = narrate("r", "q", "comparison", sc_spec, sc_cols, sc_rows, llm=llm)
check("score as % rejected, then plain decimals accepted", ok and len(llm.calls) == 2 and "%" not in n.insight, n.insight)

# 5) executive summary: grounded bullets kept, invented numbers rejected then dropped
from types import SimpleNamespace
from dashboard.narrator import ExecutiveSummary, summarize_dashboard
items = [SimpleNamespace(status="answered", title="Complaints by region", insight="Θεσσαλία has 159, Αττική 45.",
                         rows=[["Θεσσαλία", 159], ["Αττική", 45]]),
         SimpleNamespace(status="answered", title="Satisfaction by region", insight="Αττική 5.71, Δυτική Ελλάδα 5.04.",
                         rows=[["Αττική", 5.71], ["Δυτική Ελλάδα", 5.04]])]
llm = FakeLLM([ExecutiveSummary(bullets=["Θεσσαλία leads complaints with 159.", "Complaints rose 35% in 2025."]),
               ExecutiveSummary(bullets=["Θεσσαλία leads complaints with 159.", "Αττική has the fewest (45) but the best satisfaction (5.71)."])])
b, ok = summarize_dashboard("complaints by region", items, llm=llm)
check("summary: invented '35%' triggers retry, grounded result kept", ok and len(llm.calls) == 2 and len(b) == 2, b)
llm = FakeLLM([ExecutiveSummary(bullets=["Θεσσαλία leads with 159.", "Up 35%."]), ExecutiveSummary(bullets=["Θεσσαλία leads with 159.", "Up 35%."])])
b, ok = summarize_dashboard("r", items, llm=llm)
check("summary: persistent invented bullet dropped", not ok and b == ["Θεσσαλία leads with 159."], b)

# 29/11: counts called "score" (D5) and titles ending in "KPI" (D2)
_cs = build_chart_spec(["brand", "negative_mentions"], [["Company 3", 124], ["Company 1", 122], ["Company 5", 78]], "comparison")
llm = FakeLLM([Narration(title="Negative mentions KPI", insight="Company 3 has the highest negative sentiment score at 124."),
               Narration(title="Negative mentions KPI", insight="Company 3 has the most negative mentions (124).")])
n, ok, _ = narrate("r", "number of negative mentions per brand", "comparison", _cs,
                   ["brand", "negative_mentions"], [["Company 3", 124], ["Company 1", 122], ["Company 5", 78]], llm=llm)
check("a count called 'score' is rejected, retried, fixed", ok and len(llm.calls) == 2 and "score" not in n.insight, n.insight)
check("title cleaned: no 'KPI'", n.title == "Negative mentions", n.title)

print(f"\n{passed}/{passed + failed} passed")
raise SystemExit(1 if failed else 0)
