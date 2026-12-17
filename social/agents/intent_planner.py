"""
Intent Planner — Schema-Agnostic Orchestrator Agent.

Implements the ReAct pattern (Yao et al., 2022): reasons about user
intent BEFORE routing to downstream agents.

Key design principle: ZERO hardcoded domain knowledge.
All schema context (entities, values, relationships) is read
dynamically from the IndexBundle produced by Project 1's documentation
pipeline. This makes the planner work identically for:
  - social_db (brands, topics, sentiment)
  - crm_dw (segments, channels, products)
  - any future schema that has been documented

References:
  ReAct: Yao et al. (2022), arXiv:2210.03629
  NL4DV: Narechania et al. (2021), IEEE VIS
  Data Formulator 2: Microsoft CHI 2025
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


SUPPORTED_CHART_TYPES = [
    "bar", "bar_vertical", "stacked_bar", "line", "scatter",
    "heatmap", "waterfall", "doughnut", "pie"
]


class IntentPlan(BaseModel):
    intent: str = Field(
        description="One of: 'question' (text answer only), "
                    "'chart' (single visualization), "
                    "'dashboard' (multiple charts + analysis). "
                    "Default to 'question' when ambiguous."
    )
    reasoning: str = Field(
        description="One sentence: why this intent classification."
    )
    explicit_chart_type: Optional[str] = Field(
        default=None,
        description="If user explicitly named a chart type, extract it. "
                    "This OVERRIDES the Analyst Agent — user preference is final. "
                    f"Must be one of: {', '.join(SUPPORTED_CHART_TYPES)}, or null."
    )
    entity_filters: List[str] = Field(
        default_factory=list,
        description="Specific entity values the user mentioned. Empty = all."
    )
    attribute_filters: List[str] = Field(
        default_factory=list,
        description="Specific attributes/topics/dimensions mentioned. Empty = all."
    )
    focus: str = Field(
        default="",
        description="The core analytical question, rephrased clearly."
    )
    n_charts: int = Field(
        default=1,
        description="For dashboard: how many charts (3-5). For chart: always 1."
    )
    time_range: Optional[str] = Field(
        default=None,
        description="Time range if mentioned. Null if not specified."
    )
    requires_comparison: bool = Field(
        default=False,
        description="True if user wants to compare entities against each other."
    )
    mode: str = Field(
        default="guided",
        description="'guided' = user specified. 'auto' = AI explores autonomously."
    )


def _build_schema_context(bundle) -> str:
    """
    Dynamically builds schema context from the IndexBundle.
    No hardcoded domain knowledge.
    """
    lines = []

    lines.append("Available tables:")
    seen = set()
    for entry in bundle.catalog.entries:
        col = entry.column
        if col.table_name not in seen:
            seen.add(col.table_name)
            lines.append(f"  - {col.table_name}")

    if bundle.value_index.value_map:
        lines.append("\nKnown categorical values:")
        col_values = {}
        for val_key, locations in bundle.value_index.value_map.items():
            for table, col, original in locations:
                key = f"{table}.{col}"
                if key not in col_values:
                    col_values[key] = []
                if len(col_values[key]) < 6:
                    col_values[key].append(original)
        for col_path, values in list(col_values.items())[:15]:
            lines.append(f"  {col_path}: {', '.join(str(v) for v in values)}")

    if bundle.doc.relationships:
        lines.append(f"\nRelationships: {len(bundle.doc.relationships)} FK connections")
        for rel in bundle.doc.relationships[:5]:
            lines.append(f"  {rel.source_table} -> {rel.target_table} via {rel.source_column}")

    return "\n".join(lines)


def plan_intent(user_input: str, bundle, conversation_history: list = None) -> IntentPlan:
    """
    Schema-agnostic intent planning with multi-turn context.
    
    conversation_history: list of dicts with 'role' and 'content'
      e.g. [
        {"role": "user", "content": "How many posts per brand?"},
        {"role": "assistant", "content": "Company 1 has 155 posts..."},
        {"role": "user", "content": "Show me that as a bar chart"}
      ]
    """
    schema_context = _build_schema_context(bundle)
    
    # Build conversation context string
    conv_context = ""
    if conversation_history and len(conversation_history) > 0:
        conv_context = "\n\nCONVERSATION HISTORY (most recent last):\n"
        # Send last 6 turns max to avoid token overflow
        recent = conversation_history[-6:]
        for turn in recent:
            role = "User" if turn["role"] == "user" else "Assistant"
            content = str(turn["content"])[:200 if turn["role"] == "user" else 1000]
            conv_context += f"{role}: {content}\n"
        conv_context += "\nCurrent message refers to the above context if needed."

    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    structured_llm = llm.with_structured_output(IntentPlan)

    prompt = ChatPromptTemplate.from_messages([
        ("system", f"""You are an intent planner for a Data Intelligence system.
You analyze user requests and route them to the correct downstream agent.

Schema information (from database documentation):
{schema_context}

{conv_context}

ROUTING RULES:
1. intent='question': user wants a TEXT answer.
   Examples: "how many posts?", "what is the average sentiment?", "which brand leads?"

2. intent='chart': user wants ONE specific visualization.
   Examples: "show me a bar chart of...", "pie chart of...", "plot sentiment by brand",
   "show me that as a chart" (referring to previous answer)

3. intent='dashboard': user wants MULTIPLE charts or full analysis.
   Examples: "give me a dashboard", "full analysis", "show me everything about..."

MULTI-TURN AWARENESS:
- If user says "show me that", "visualize this", "make a chart of that" →
  look at the conversation history to understand what "that" refers to.
- If user says "now compare with X" → keep the same analytical focus but add X.
- If user says "what about topic Y" → same intent type but different focus.

ENTITY EXTRACTION:
- Match entity_filters against the known categorical values listed above.
- Also extract entities mentioned in recent conversation history.

CHART TYPE:
- If user names a chart type explicitly, set explicit_chart_type.
- Supported: {', '.join(SUPPORTED_CHART_TYPES)}
- This CANNOT be overridden downstream — user preference is final.

DASHBOARD SIZE:
- n_charts=5 for 'dashboard', 'full analysis', 'show me everything'.
- n_charts=3 for 'quick overview', 'brief summary'.
- n_charts=1 for single chart requests."""),
        ("human", "Current user message: {input}")
    ])

    result: IntentPlan = (prompt | structured_llm).invoke({"input": user_input})

    print(f"  [intent_planner] intent={result.intent} | "
          f"chart={result.explicit_chart_type} | "
          f"entities={result.entity_filters or 'all'} | "
          f"n_charts={result.n_charts}")

    return result