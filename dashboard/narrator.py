"""
Narrator + Critic for dashboard items.

Narrator (LLM): writes the title and a one/two-sentence insight for a chart or
KPI from the ALREADY decided chart spec and the real rows. It never picks the
chart type (chart_spec.py does) — it only names and explains.

Critic (deterministic, then one LLM retry): every number in the insight must
come from the executed rows — the same grounding check as the Q&A answer
synthesizer (qa/agents/answer_synthesizer._check_grounding), reused so that
charts and text answers follow one rule. A failing insight is regenerated once
with the problems listed; if it still fails, the insight is replaced by a
neutral, number-free sentence and the item is marked grounding_passed=False.

NL2Dashboard (2601.06126) reports that one critic round captures most of the
gain; Huang et al. (2024) show that LLM self-review without an external signal
does not help — hence a deterministic signal (numbers vs data) drives the retry.
"""
import re
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from qa.agents.answer_synthesizer import _check_grounding
from qa.agents.sql_executor import ExecutionResult
from dashboard.chart_spec import summarize_spec


class Narration(BaseModel):
    title: str = Field(description="Chart title, max 8 words, business language, no snake_case, no SQL terms.")
    insight: str = Field(description="1-2 sentences: the key business finding, using numbers copied from the data.")


SYSTEM = """You write the title and the key insight of ONE dashboard element.
The chart type is already decided — do not discuss it. Rules:
- Title: max 8 words, business language (e.g. 'Negative share by brand'), no underscores, never the words
  'KPI', 'Overview' or 'Chart'.
- Name the measure for what it is: a count is a number of posts / mentions / complaints, never a 'score';
  say 'score' only when the value format is 'score'.
- Insight: 1-2 sentences answering the question, for a business reader.
- Every number you write must be copied from the DATA below (you may round to 2 decimals or to a
  whole percent, and write ratios 0-1 as percentages). Do NOT compute new numbers (no differences,
  growth rates or sums that are not in the data).
- Value format of this chart: {value_format}. Write scores as plain decimals (e.g. -0.62), NEVER as
  percentages; write a percentage only when the format is 'percent'.
- For any highest/lowest/best/worst claim use ONLY the COMPUTED FACTS lines of the DATA; never work it
  out yourself.
- Mention the most important comparison (highest vs lowest, change over time, the focus entity).
- If a Note says the last period is incomplete, never describe that period as a drop, low or peak.
- Never add a currency symbol or code ($, €, EUR...) that the DATA or the question does not name.
- If the data cannot answer the question, say so plainly."""

HUMAN = """Dashboard request: {request}
Question of this element: {question}
Purpose: {purpose}

DATA (as plotted):
{data}
{feedback}"""


def clean_title(title: str) -> str:
    """'Total Retweets KPI' -> 'Total Retweets'; 'Average Aspect Sentiment Score Overview' -> '... Score' (29/11)."""
    t = re.sub(r"\s*[:\-–]?\s*\b(KPI|KPIs|Overview|Chart)\s*$", "", (title or "").strip(), flags=re.I)
    t = re.sub(r"^\s*(KPI|Chart)\s*[:\-–]\s*", "", t, flags=re.I)
    return t.strip() or (title or "").strip()


_CURRENCIES = (("$", r"\$|\busd\b|\bdollars?\b", "USD"), ("€", r"€|\beur\b|\beuros?\b", "EUR"),
               ("£", r"£|\bgbp\b|\bpounds?\b", "GBP"))


def strip_unstated_currency(text: str, context: str) -> str:
    """
    Removes a currency the data never name (07/12, held-out 2: '$300,342,984.20' for transactions of a Greek bank whose
    documentation gives no currency). The grounding check only sees the digits, so an invented '$' passed it.
    A currency named in the context (question, request, columns, labels, e.g. 'Legal Cost (EUR)') is kept.
    """
    ctx = (context or "").lower()
    for sym, named, code in _CURRENCIES:
        if re.search(named, ctx):
            continue
        text = re.sub(rf"{re.escape(sym)}\s?(?=[-\d])", "", text)
        text = re.sub(rf"(?<=\d)\s?{code}\b|\b{code}\s?(?=\d)", "", text)
    return text


def _result(columns: List[str], rows: List[list]) -> ExecutionResult:
    return ExecutionResult(success=True, columns=list(columns), rows=[tuple(r) for r in rows], row_count=len(rows))


def narrate(request: str, question: str, purpose: str, spec: Dict, columns: List[str], rows: List[list],
            llm=None) -> Tuple[Narration, bool, List[str]]:
    """Returns (narration, grounding_passed, grounding_issues)."""
    from langchain_core.prompts import ChatPromptTemplate
    if llm is None:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
    chain = ChatPromptTemplate.from_messages([("system", SYSTEM), ("human", HUMAN)]) | llm.with_structured_output(Narration)
    data = summarize_spec(spec)
    result = _result(columns, rows)

    feedback = ""
    issues: List[str] = []
    for attempt in range(2):
        n: Narration = chain.invoke({"request": request, "question": question, "purpose": purpose,
                                     "data": data, "feedback": feedback,
                                     "value_format": spec.get("value_format", "decimal")})
        issues = _check_grounding(n.insight, result, question + " " + request)
        if spec.get("value_format") == "score" and "%" in n.insight:
            issues.append("The values are scores (e.g. -0.62), not percentages: do not write them with '%'.")
        if (spec.get("value_format") == "integer" and re.search(r"\bscores?\b", n.insight, re.I)
                and not re.search(r"\bscores?\b", question, re.I)):
            # D5 (29/11): "a strong positive sentiment with a score of 106" for a count of 106 mentions
            issues.append("These values are counts, not scores: call them the number of posts / mentions, not a score.")
        n.title = clean_title(n.title)
        n.insight = strip_unstated_currency(n.insight, " ".join([request, question, data, *map(str, columns)]))
        if not issues:
            return n, True, []
        feedback = ("\nYOUR PREVIOUS INSIGHT WAS REJECTED — these numbers are not in the data:\n- "
                    + "\n- ".join(issues) + "\nRewrite it using only numbers that appear in the DATA.")
        print(f"    [critic] insight not grounded (attempt {attempt + 1}): {issues[0][:90]}")
    n.insight = "The chart shows the values for this question; see the data for details."
    return n, False, issues


# ------------------------------------------------------------------ executive summary
class ExecutiveSummary(BaseModel):
    bullets: List[str] = Field(description="2-3 short bullet points: the most important findings across the dashboard.")


SUMMARY_SYSTEM = """You write the executive summary of a business dashboard: 2-3 bullet points, each one
sentence, for a manager. Combine the findings of the elements below into the key messages that answer
the request (biggest differences, the focus entity, notable trends). Rules:
- Every number must be copied from the element findings/data below (rounding allowed). No new numbers.
- Keep each number attached to EXACTLY what its element says: a total over all entities is never the
  figure of one entity. If an element is not about the focus entity, do not attribute its number to it.
- Only state highest/lowest if the element itself says so.
- No recommendations that the data cannot support; no technical words (SQL, table, column).
- Scores are written as decimals, percentages only for shares."""

SUMMARY_HUMAN = """Dashboard request: {request}

ELEMENTS:
{elements}
{feedback}"""


def summarize_dashboard(request: str, items, llm=None) -> Tuple[List[str], bool]:
    """
    items: answered DashboardItems (title, insight, columns, rows). Returns (bullets, grounded).
    Bullets whose numbers are not in ANY item's rows are dropped after one retry.
    """
    from langchain_core.prompts import ChatPromptTemplate
    # only verified elements: a flagged chart (⚠) must not leak into the headline findings
    answered = [i for i in items if getattr(i, "status", "") == "answered" and i.rows
                and getattr(i, "grounding_passed", True) is not False]
    if len(answered) < 2:
        return [], True
    if llm is None:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
    chain = (ChatPromptTemplate.from_messages([("system", SUMMARY_SYSTEM), ("human", SUMMARY_HUMAN)])
             | llm.with_structured_output(ExecutiveSummary))
    elements = "\n".join(f"- {i.title}: {i.insight}" for i in answered)
    all_rows = [tuple(r) for i in answered for r in i.rows]
    pool = ExecutionResult(success=True, columns=[], rows=all_rows, row_count=len(all_rows))
    feedback = ""
    for attempt in range(2):
        out: ExecutiveSummary = chain.invoke({"request": request, "elements": elements, "feedback": feedback})
        context = " ".join([request, elements, *(str(c) for i in answered for c in (getattr(i, "columns", None) or []))])
        out.bullets = [strip_unstated_currency(b, context) for b in out.bullets]
        bad = [(b, _check_grounding(b, pool, request)) for b in out.bullets]
        if not any(iss for _, iss in bad):
            return out.bullets[:3], True
        feedback = ("\nREJECTED — these bullets contain numbers that are not in the data:\n"
                    + "\n".join(f"- {b}" for b, iss in bad if iss) + "\nRewrite them with numbers from the data only.")
    kept = [b for b, iss in bad if not iss]
    return kept[:3], False
