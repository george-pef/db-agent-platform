import re
from dataclasses import dataclass
from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from qa.agents.candidate_selector import SelectionOutcome
from qa.agents.sql_executor import ExecutionResult

# Max rows fed into the synthesis prompt. Large result sets are truncated —
# the model summarizes the shape, it doesn't need every row.
MAX_ROWS_IN_PROMPT = 50


class SynthesizedAnswer(BaseModel):
    """Natural-language answer grounded in an executed query's result set."""
    answer: str = Field(
        description="A clear, concise natural-language answer to the user's question, "
                    "stating ONLY facts present in the result rows. 2-4 sentences."
    )
    confidence_note: str = Field(
        default="",
        description="If the result is empty, partial, or the query may not fully capture "
                    "the question's intent, a short caveat. Empty string if fully confident."
    )


@dataclass
class FinalAnswer:
    """The complete, user-facing output of the Q&A pipeline."""
    answer: str
    sql: str
    result: ExecutionResult
    confidence_note: str = ""
    grounding_passed: bool = True
    grounding_issues: List[str] = None

    def __post_init__(self):
        if self.grounding_issues is None:
            self.grounding_issues = []


def _rounded(v):
    """
    Values as the answer should state them (22/11): whole numbers without '.0' and long decimals rounded
    (-0.318 instead of -0.3180645). Execution accuracy is computed on the rows, not on this text, and the
    grounding check accepts rounded numbers.
    """
    from decimal import Decimal
    if isinstance(v, bool) or not isinstance(v, (int, float, Decimal)):
        return v
    f = float(v)
    if f.is_integer():
        return int(f)
    return round(f, 2) if abs(f) >= 1 else round(f, 3)


def _format_result_for_prompt(result: ExecutionResult) -> str:
    """Renders the result set as a compact table for the synthesis prompt."""
    if result.is_empty():
        return "[The query returned 0 rows.]"

    lines = [" | ".join(result.columns)]
    lines.append("-" * 40)
    for row in result.rows[:MAX_ROWS_IN_PROMPT]:
        lines.append(" | ".join(str(_rounded(v)) for v in row))
    if result.row_count > MAX_ROWS_IN_PROMPT:
        lines.append(f"... [{result.row_count - MAX_ROWS_IN_PROMPT} more rows not shown]")
    return "\n".join(lines)


def _extract_numbers(text: str) -> List[str]:
    """
    Extracts numeric tokens from a piece of text, normalized for comparison.
    Used by the grounding check to verify that every number in the generated
    answer actually appears in the executed result set.
    """
    # Match integers and decimals, optionally with thousands separators.
    raw = re.findall(r"\d[\d,]*\.?\d*", text)
    normalized = []
    for n in raw:
        cleaned = n.replace(",", "").rstrip(".")
        if cleaned:
            normalized.append(cleaned)
    return normalized


def _matches_rounding(n: str, value: float) -> bool:
    """
    True if the answer number `n` is a faithful rounding/truncation of `value`
    AT THE PRECISION THE ANSWER ITSELF USES:
      - '15.63'      ← 15.6268      (rounded to 2 decimals)
      - '17,489'     ← 17488.76     (rounded to integer)
      - '17,334'     ← 17334.95     (truncated to integer)
      - '85,758,000' ← 85757951.68  (rounded to thousands: 3 trailing zeros)
    but NOT '99,789,645' ← 99788645.08: no trailing zeros, so the answer claims
    unit precision and must match to the unit — a wrong digit stays an error.
    """
    x = float(n)
    v = abs(value)
    if "." in n:
        d = len(n.split(".")[1])
        return abs(round(v, d) - x) < 1e-9 * max(1.0, x)
    if abs(round(v) - x) < 1e-9 or int(v) == int(x):
        return True
    zeros = len(n) - len(n.rstrip("0"))
    if zeros == 0:
        return False
    step = 10 ** zeros
    # rounded ('85,644,000') to the stated precision; truncation ('85,643,000')
    # only up to thousands — truncating 99,788,645 to '99,700,000' would mislead.
    if abs(round(v, -zeros) - x) < 1e-6:
        return True
    return zeros <= 3 and (int(v) // step) * step == int(x)


def _check_grounding(answer: str, result: ExecutionResult, question: str = "") -> List[str]:
    """
    Deterministic grounding check (NO LLM): verifies that every number stated
    in the natural-language answer actually appears in the executed result
    set. This enforces Principle 2 — numbers come from execution, never from
    the model's imagination.

    Accepted (legitimate) forms — added after the 18/10 evaluation, where these
    produced false 'Failed' verdicts (Q7, Q23, Q29, Q31, Q35, Q36):
      - roundings at the precision the answer uses (see _matches_rounding)
      - percentages of ratio values: '8.73%' ← 0.0873, '5.31%' ← 0.05314
      - numbers the USER wrote in the question: '2025', 'Q1', 'top 5'
      - small integers ≤ number of rows (ordinals, 'the 3 segments')
    Still rejected: any number with no basis in the data — including a wrong
    digit at full precision (Q14: '99,789,645' vs 99,788,645.08; Q29).
    """
    issues = []

    values = []
    for row in result.rows:
        for value in row:
            for n in _extract_numbers(str(value)):
                try:
                    values.append(float(n))
                except ValueError:
                    pass
    values.append(float(result.row_count))
    candidates = values + [v * 100 for v in values if abs(v) <= 1.0]   # ratio → percent

    question_numbers = set(_extract_numbers(question or ""))

    for n in _extract_numbers(answer):
        if n in question_numbers:
            continue
        try:
            x = float(n)
        except ValueError:
            continue
        # Small integers: ordinals/counts of listed items, not data values.
        if x == int(x) and x <= len(result.rows):
            continue
        if any(_matches_rounding(n, v) for v in candidates):
            continue
        issues.append(
            f"The answer states the number '{n}', which does not appear in the "
            f"query result set. Numbers must come from executed data only."
        )

    return issues


def synthesize_answer(question: str, outcome: SelectionOutcome) -> FinalAnswer:
    """
    Stage 6 — synthesizes a natural-language answer from the winning query's
    result set, then runs a deterministic grounding check.

    Guardrails (per Opus Principle 2 and the 'never invent an answer' rule):
      - If no candidate executed, we say so rather than answering.
      - If the result is empty, we say so rather than inventing data.
      - The LLM is instructed to use ONLY facts present in the rows.
      - A post-hoc grounding check verifies every number in the answer
        actually appears in the result set (deterministic, no LLM).
    """
    if outcome.winner is None:
        return FinalAnswer(
            answer="I couldn't answer this question — no valid query could be executed "
                   "against the database. Try rephrasing, or ask about different data.",
            sql="",
            result=ExecutionResult(success=False, columns=[], rows=[], row_count=0),
            grounding_passed=False,
            grounding_issues=["No executable query."],
        )

    result = outcome.winner.result

    # The generator returns this sentinel when no column represents the concept
    # (NO PROXY RULE) — refuse honestly instead of narrating a substitute (Q44).
    if (result.success and result.row_count == 1 and result.rows
            and str(result.rows[0][0]).strip().upper() == "NOT_ANSWERABLE"):
        return FinalAnswer(
            answer="I can't answer that from this database — none of its fields "
                   "represents what the question asks about.",
            sql=outcome.winner.sql,
            result=result,
            confidence_note="No column represents the requested concept.",
            grounding_passed=True,
        )

    if result.is_empty():
        return FinalAnswer(
            answer="The query ran successfully but returned no matching rows. "
                   "There may be no data satisfying these conditions.",
            sql=outcome.winner.sql,
            result=result,
            confidence_note="Empty result set.",
            grounding_passed=True,
        )

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(SynthesizedAnswer)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You answer business questions using ONLY the rows returned by an
        executed SQL query. This is a hard constraint.

        STRICT RULES:
        - Every number, name, and fact in your answer MUST come from the result rows below.
          Never estimate, extrapolate, or add outside knowledge.
        - If the result doesn't fully answer the question, say what it DOES show and note
          the gap in confidence_note. Do not fill gaps with assumptions.
        - Be concise: 2-4 sentences. Lead with the direct answer to the question.
        - Copy numbers DIGIT-FOR-DIGIT from the rows. You may only drop or round the
          decimals (e.g. 17334.15 -> '17,334', 0.0873 -> '8.73%'). Never change or re-type
          the integer digits (99788645.08 must be '99,788,645', NOT '99,789,645') and do
          not use words like 'million'/'billion'. You may compare/rank values in the rows.
        - Do not describe the SQL or the query mechanics — answer the business question."""),
        ("human", """Question: {question}

Executed query:
{sql}

Result rows:
{rows}

Answer the question using only these rows.""")
    ])

    chain = prompt | structured_llm
    synthesized: SynthesizedAnswer = chain.invoke({
        "question": question,
        "sql": outcome.winner.sql,
        "rows": _format_result_for_prompt(result),
    })

    # Deterministic grounding check.
    grounding_issues = _check_grounding(synthesized.answer, result, question)
    grounding_passed = len(grounding_issues) == 0

    if not grounding_passed:
        print(f"  [answer_synthesizer] GROUNDING CHECK FAILED ({len(grounding_issues)} issue(s)):")
        for issue in grounding_issues:
            print(f"    - {issue}")
    else:
        print("  [answer_synthesizer] Grounding check passed — all numbers traced to data.")

    return FinalAnswer(
        answer=synthesized.answer,
        sql=outcome.winner.sql,
        result=result,
        confidence_note=synthesized.confidence_note,
        grounding_passed=grounding_passed,
        grounding_issues=grounding_issues,
    )