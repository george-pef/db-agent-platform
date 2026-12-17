from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from insights.agents.insight_runner import InsightBundle, InsightResult


class ChartSpec(BaseModel):
    """
    Full chart specification decided autonomously by the LLM.
    The UI executes this spec without any hardcoded logic.
    Follows the LIDA (Microsoft, ACL 2023) philosophy: the LLM sees
    the actual data and decides HOW to visualize it, not just what type.
    """
    chart_type: str = Field(
        description="Chart type. One of: 'bar', 'line', 'doughnut', 'scatter'. "
                    "Use 'bar' for comparisons across categories, 'line' for trends over time, "
                    "'doughnut' for part-to-whole distributions, 'scatter' for correlations."
    )
    title: str = Field(description="Short chart title (max 8 words)")
    x_column: str = Field(
        description="The EXACT column name from the data rows to use as the x-axis / labels. "
                    "Must match one of the column names in the data."
    )
    y_column: str = Field(
        description="The EXACT column name from the data rows to use as the y-axis / values. "
                    "Must be a numeric column."
    )
    x_label: str = Field(description="Human-readable label for the x axis (2-4 words)")
    y_label: str = Field(description="Human-readable label for the y axis (2-4 words)")
    color_by_value: bool = Field(
        default=False,
        description="If True, color each bar/point green if positive, red if negative. "
                    "Use for sentiment scores or any metric where sign matters."
    )
    reasoning: str = Field(
        description="One sentence explaining why this chart type and these axes best communicate the insight."
    )


class RankedInsight(BaseModel):
    """A single insight, ranked and refined by the synthesizer."""
    title: str = Field(description="A concise 5-10 word headline for this insight")
    finding: str = Field(
        description="2-3 sentences: what the data shows, using specific numbers from the executed results"
    )
    business_impact: str = Field(
        description="1-2 sentences: why this matters for business decisions"
    )
    category: str = Field(
        description="One of: 'opportunity', 'risk', 'trend', 'anomaly', 'kpi'"
    )
    importance: int = Field(description="1 (most important) to N (least). No ties.")
    source_question: str = Field(
        description="The original analytical question that produced this insight"
    )
    chart_spec: Optional[ChartSpec] = Field(
        default=None,
        description="Full chart specification for visualizing this insight. "
                    "Set to null only if the data cannot be meaningfully charted "
                    "(e.g. a single number, or free-text result)."
    )


class ExecutiveSummary(BaseModel):
    """The final, synthesized output of the insights pipeline."""
    headline: str = Field(
        description="One bold sentence summarizing the most critical finding across all insights"
    )
    summary: str = Field(
        description="A 3-5 sentence executive summary of all findings, suitable for a C-level audience"
    )
    insights: List[RankedInsight] = Field(
        description="All insights ranked by importance, most important first"
    )
    recommended_actions: List[str] = Field(
        description="2-4 concrete, actionable recommendations based on the findings"
    )


def _format_results_for_synthesis(bundle: InsightBundle) -> str:
    """
    Formats all successful insight results into a compact text for the synthesizer.
    Includes the ACTUAL column names and sample rows so the LLM can write
    a concrete ChartSpec that references real column names.
    """
    lines = []
    for i, r in enumerate(bundle.successful, 1):
        lines.append(f"--- Insight {i} ---")
        lines.append(f"Question: {r.goal.question}")
        lines.append(f"Perspective: {r.goal.perspective}")
        lines.append(f"Priority: {r.goal.priority}")
        lines.append(f"Answer: {r.answer.answer}")

        if r.answer.result and r.answer.result.rows:
            # Include column names explicitly — the LLM must use these in ChartSpec
            lines.append(f"Columns: {', '.join(r.answer.result.columns)}")
            lines.append(f"Data preview:")
            lines.append(r.answer.result.preview(max_rows=8))

        lines.append(f"SQL: {r.answer.sql}")
        lines.append("")
    return "\n".join(lines)


def synthesize_insights(bundle: InsightBundle) -> ExecutiveSummary:
    """
    Stage 4-5 of the insights pipeline: Synthesis + Self-reflection.

    Takes all successfully executed insights and asks an LLM to:
      1. RANK them by business importance
      2. SYNTHESIZE them into a coherent executive summary
      3. Generate ACTIONABLE RECOMMENDATIONS
      4. For each insight, produce a full ChartSpec — the LLM sees the actual
         column names and rows, and autonomously decides chart type, axes,
         and coloring. No hardcoded chart logic on the UI side.

    The chart specification follows the LIDA framework (Dibia, ACL 2023):
    the model generates a visualization goal grounded in the actual data,
    rather than picking a generic chart type without seeing the data.
    """
    if not bundle.successful:
        return ExecutiveSummary(
            headline="No insights could be generated from the available data.",
            summary="All analytical goals failed during execution.",
            insights=[],
            recommended_actions=[
                "Review the data schema and ensure tables contain data.",
                "Try different analytical focus areas.",
            ],
        )

    formatted = _format_results_for_synthesis(bundle)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(ExecutiveSummary)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior business intelligence consultant preparing an
        executive briefing AND a data dashboard. You are given analytical findings —
        each with the original question, the answer from REAL data, the column names,
        and the actual data rows.

        Your job:
        1. RANK the insights by business importance.
        2. Write a HEADLINE — one bold sentence capturing the single most critical finding.
        3. Write an EXECUTIVE SUMMARY — 3-5 sentences, a coherent narrative not a list.
        4. For each insight, write TITLE, FINDING (with real numbers), BUSINESS IMPACT,
           and a CHART SPEC.
        5. Generate 2-4 ACTIONABLE RECOMMENDATIONS.

        HOW TO WRITE A CHART SPEC:
        - Look at the actual column names and data rows provided for each insight.
        - Decide the best chart type based on the data shape:
            * 'bar'      → comparing values across named categories
            * 'line'     → values changing over time (when x axis is a date/period)
            * 'doughnut' → parts of a whole (percentages, distributions)
            * 'scatter'  → relationship between two numeric variables
        - Set x_column and y_column to EXACT column names from the data (copy precisely).
        - Set color_by_value=True when the y values represent a score where
          positive=good and negative=bad (e.g. sentiment scores, deltas).
        - Set chart_spec=null only when the result is a single scalar value
          or cannot be meaningfully charted.

        STRICT RULES:
        - Every number you cite MUST come from the executed results. Never invent numbers.
        - Use the exact column names as they appear in the "Columns:" line of each insight.
        - Focus on ACTIONABLE insights, not obvious facts.
        - Domain: {domain} — {domain_context}
        - Focus area: {focus}"""),
        ("human", """Here are the executed analytical findings with their data:

{findings}

Synthesize into an executive briefing with autonomous chart specifications.""")
    ])

    chain = prompt | structured_llm
    result: ExecutiveSummary = chain.invoke({
        "domain": bundle.domain,
        "domain_context": bundle.domain_context,
        "focus": bundle.focus or "general overview",
        "findings": formatted,
    })

    print(f"  [insight_synthesizer] Headline: {result.headline}")
    print(f"  [insight_synthesizer] {len(result.insights)} insight(s) ranked, "
          f"{len(result.recommended_actions)} recommendation(s)")

    charts_generated = sum(1 for i in result.insights if i.chart_spec is not None)
    print(f"  [insight_synthesizer] Chart specs generated: {charts_generated}/{len(result.insights)}")

    return result