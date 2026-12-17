"""
Analyst Agent — Visualization Decision Maker.

Receives executed SQL results (real data) and decides HOW to visualize
them. Follows the LIDA framework (Dibia, ACL 2023): grounded
visualization recommendation based on actual data properties.

Key principle: sees REAL DATA before deciding chart type.
If Intent Planner detected explicit chart type, MUST respect it.

References:
  LIDA: Dibia (2023), ACL 2023
  Grammar of Graphics: Wilkinson (1999)
  Visualization Recommendation: Moritz et al. (2019), IEEE VIS
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


CHART_PALETTE = {
    "bar":          "Horizontal bar — comparing values across named categories",
    "bar_vertical": "Vertical bar — short category names or chronological order",
    "stacked_bar":  "Stacked bar — composition breakdown (e.g. pos+neg+neutral per entity)",
    "line":         "Line — ONLY when x-axis is time (date, month, year)",
    "scatter":      "Scatter — ONLY when both x and y are numeric (correlation)",
    "heatmap":      "Heatmap — ONLY for matrix data (entity × attribute grid)",
    "waterfall":    "Waterfall — cumulative changes, how total builds up or down",
    "doughnut":     "Doughnut — part-to-whole with <= 6 categories",
    "pie":          "Pie — same as doughnut, use when user explicitly requests it",
}


class ChartDecision(BaseModel):
    """
    The analyst's visualization decision, grounded in actual data.
    Follows Grammar of Graphics: geometry + aesthetic mapping.
    """
    chart_type: str = Field(
        description=f"One of: {', '.join(CHART_PALETTE.keys())}"
    )
    x_column: str = Field(
        description="EXACT column name for x-axis. Must exist in the data columns."
    )
    y_column: str = Field(
        description="EXACT column name for primary y-axis. Must be numeric."
    )
    y2_column: Optional[str] = Field(
        default=None,
        description="Second y column for stacked_bar. Null otherwise."
    )
    y3_column: Optional[str] = Field(
        default=None,
        description="Third y column for stacked_bar. Null otherwise."
    )
    title: str = Field(description="Concise chart title, max 8 words")
    x_label: str = Field(description="X-axis label, 2-4 words")
    y_label: str = Field(description="Y-axis label, 2-4 words")
    color_by_value: bool = Field(
        default=False,
        description="True for sentiment scores or any ± metric where sign matters."
    )
    insight: str = Field(
        description="One sentence: key business insight this chart reveals (use real numbers)."
    )
    reasoning: str = Field(
        description="One sentence: why this chart type fits this data shape."
    )


def _format_sample(rows: List[List], columns: List[str], max_rows: int = 15) -> str:
    lines = [f"Columns: {' | '.join(columns)}"]
    lines.append("Data:")
    for row in rows[:max_rows]:
        lines.append("  " + " | ".join(str(v) for v in row))
    if len(rows) > max_rows:
        lines.append(f"  ... ({len(rows) - max_rows} more rows)")
    lines.append(f"Total rows: {len(rows)}")
    return "\n".join(lines)


def _detect_chart_type_from_data(
    rows: list, columns: list, explicit_chart_type: str = None
) -> str:
    """
    Deterministic chart type detection based on data shape.
    Grammar of Graphics rules (Wilkinson, 1999).
    Runs BEFORE the LLM to catch obvious cases.
    """
    if explicit_chart_type:
        return explicit_chart_type

    col_names = [c.lower() for c in columns]

    # TIME SERIES → line
    time_signals = ['month', 'date', 'week', 'year', 'quarter', 'day']
    if any(sig in col_names[0] for sig in time_signals):
        return 'line'

    # COMPOSITION (positive + negative + neutral) → stacked_bar
    has_pos = any('positive' in c for c in col_names)
    has_neg = any('negative' in c for c in col_names)
    if has_pos and has_neg:
        return 'stacked_bar'

    # MATRIX (2 categorical + 1 numeric) → heatmap
    if len(columns) >= 3 and rows:
        numeric_count = 0
        cat_count = 0
        for i in range(min(3, len(columns))):
            try:
                float(str(rows[0][i]))
                numeric_count += 1
            except (ValueError, TypeError):
                cat_count += 1
        if cat_count >= 2 and numeric_count == 1 and len(rows) > 4:
            return 'heatmap'

    # DISTRIBUTION (few categories, percentages) → doughnut
    if len(rows) <= 6 and any(
        'pct' in c or 'percent' in c or 'dist' in c
        for c in col_names
    ):
        return 'doughnut'

    return 'bar'


def decide_visualization(
    rows: List[List],
    columns: List[str],
    user_question: str,
    focus: str,
    explicit_chart_type: Optional[str] = None,
) -> Optional[ChartDecision]:
    """
    Visualization decision grounded in real data.

    Args:
        rows: Real SQL results
        columns: Column names
        user_question: Original user request
        focus: Analytical focus from Intent Planner
        explicit_chart_type: If set, MUST use this type (user override)

    Returns:
        ChartDecision or None if data not chartable.
    """
    if not rows or not columns:
        return None
    if len(rows) == 1 and len(columns) == 1:
        return None  # single scalar → display as text

    # Pre-check: deterministic rules before LLM
    detected_type = _detect_chart_type_from_data(rows, columns, explicit_chart_type)
    
    # If deterministically detected (not just 'bar'), use it directly
    if detected_type != 'bar' or explicit_chart_type:
        chart_instruction = (
            f"MANDATORY: Based on data shape analysis, use chart_type='{detected_type}'. "
            f"{'User explicitly requested this.' if explicit_chart_type else 'This was determined by Grammar of Graphics rules.'} "
            f"Adapt axes accordingly."
        )
    else:
        chart_instruction = (
            f"Choose the best chart from this palette:\n"
            + "\n".join(f"  {k}: {v}" for k, v in CHART_PALETTE.items())
            + "\n\nSelection rules (Grammar of Graphics):\n"
            "  - line ONLY if x is a date/time column\n"
            "  - scatter ONLY if both x and y are numeric\n"
            "  - heatmap ONLY for entity × attribute matrix\n"
            "  - stacked_bar if columns include pos+neg+neutral counts\n"
            "  - doughnut/pie for distributions with <= 6 categories\n"
            "  - bar (default) for category comparisons"
        )

    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    structured_llm = llm.with_structured_output(ChartDecision)

    prompt = ChatPromptTemplate.from_messages([
        ("system", f"""You are a senior data visualization analyst.
You receive actual SQL query results and decide the best visualization.

{chart_instruction}

CRITICAL:
- x_column and y_column MUST be EXACT column names from the data.
  Copy them character-for-character. Never invent column names.
- color_by_value=True ONLY for sentiment scores or ± metrics.
- insight must use real numbers from the data."""),
        ("human", """User question: {question}
Focus: {focus}

{data}

Decide the best visualization.""")
    ])

    try:
        result: ChartDecision = (prompt | structured_llm).invoke({
            "question": user_question,
            "focus": focus,
            "data": _format_sample(rows, columns),
        })

        # Self-validate column names
        col_set = set(columns)
        if result.x_column not in col_set:
            result.x_column = columns[0]
        if result.y_column not in col_set:
            for col in columns[1:]:
                try:
                    float(str(rows[0][columns.index(col)]))
                    result.y_column = col
                    break
                except (ValueError, IndexError):
                    continue
            else:
                result.y_column = columns[-1]

        override_note = " [USER OVERRIDE]" if explicit_chart_type else ""
        print(f"  [analyst_agent] {result.chart_type} | "
              f"x={result.x_column} | y={result.y_column} | "
              f"color_by_value={result.color_by_value}{override_note}")

        return result

    except Exception as e:
        print(f"  [analyst_agent] ERROR: {e}")
        return None
