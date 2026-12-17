from typing import List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from qa.indexing.doc_loader import LoadedDocumentation


class AnalyticalGoal(BaseModel):
    """A single analytical question the system decides is worth investigating."""
    question: str = Field(
        description="A specific, answerable natural-language question about the data. "
                    "Must be answerable via SQL against the documented tables."
    )
    perspective: str = Field(
        description="The analytical perspective this question explores. One of: "
                    "'distribution' (how is X spread), 'trend' (how does X change over time), "
                    "'comparison' (how does X differ across groups), 'correlation' (how do X and Y relate), "
                    "'anomaly' (what is unusual), 'summary' (key metrics/KPIs)."
    )
    priority: str = Field(
        description="One of: 'high' (likely actionable for a business stakeholder), "
                    "'medium' (interesting context), 'low' (nice-to-know)."
    )
    reasoning: str = Field(
        description="One sentence explaining why this question is interesting for a business analyst."
    )


class ExploredGoals(BaseModel):
    """The full set of analytical goals generated for a dataset."""
    domain: str = Field(
        description="The detected business domain of the data, e.g. 'Banking CRM', "
                    "'E-commerce', 'HR Management'. One or two words."
    )
    domain_context: str = Field(
        description="2-3 sentences describing what this data is about and what kind of "
                    "organization would use it."
    )
    goals: List[AnalyticalGoal] = Field(
        description="A diverse set of analytical questions covering multiple perspectives. "
                    "Aim for 8-12 goals spanning different tables and analytical angles."
    )


def _build_schema_summary(doc: LoadedDocumentation) -> str:
    """
    Builds a compact summary of the documented schema for the goal explorer.
    Includes table names, business entities, column business names, and
    relationships — but NOT raw column names or data types (the goal explorer
    thinks in business terms, not technical terms).
    """
    lines = []
    for table_name in doc.tables:
        cols = doc.columns_for_table(table_name)
        if not cols:
            continue
        entity = cols[0].business_name  # fallback
        # Find the business entity from the first column's table context
        col_names = [c.business_name for c in cols if c.business_name]
        sample_cols = ", ".join(col_names[:10])
        if len(col_names) > 10:
            sample_cols += f", ... ({len(col_names)} total)"
        lines.append(f"Table '{table_name}': {sample_cols}")

    if doc.relationships:
        lines.append("\nRelationships:")
        for rel in doc.relationships[:15]:
            lines.append(f"  {rel.source_table} -> {rel.target_table} ({rel.relationship_label})")
        if len(doc.relationships) > 15:
            lines.append(f"  ... ({len(doc.relationships)} total)")

    return "\n".join(lines)


def explore_goals(
    doc: LoadedDocumentation,
    n_goals: int = 10,
    focus: str = ""
) -> ExploredGoals:
    """
    Stage 1-2 of the insights pipeline: Domain detection + Goal exploration.

    Two modes:
      - Autonomous (focus=""): the agent decides what's interesting, covering
        the full breadth of the schema. Good for initial exploration / overview
        dashboards.
      - Guided (focus="loan payments and risk"): the agent concentrates on a
        specific business area the user cares about. Good for targeted
        analysis / role-specific dashboards (e.g. risk manager, marketing
        manager, CFO).

    In both modes, every generated question must be answerable via SQL against
    the documented tables — no speculation.
    """
    schema_summary = _build_schema_summary(doc)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)
    structured_llm = llm.with_structured_output(ExploredGoals)

    if focus:
        focus_instruction = f"""
        USER FOCUS: The user wants insights specifically about: "{focus}".
        Concentrate ALL your questions on this topic/area. Still use multiple
        perspectives (distribution, comparison, trend, anomaly, etc.) but all
        questions should be relevant to the user's focus area. If some tables
        are unrelated to the focus, skip them entirely."""
    else:
        focus_instruction = """
        No specific focus was given. Explore the FULL breadth of the schema,
        covering different tables and business areas. Provide a general
        overview that a C-level executive would want to see first."""

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior business analyst examining a database schema for the
        first time. Your job is to identify the most INTERESTING and ACTIONABLE analytical
        questions that this data can answer.

        {focus_instruction}

        RULES:
        - Generate {n_goals} diverse analytical questions spanning MULTIPLE perspectives:
          distribution, trend, comparison, correlation, anomaly, summary/KPI.
        - Every question MUST be answerable by a SQL SELECT query against the tables listed
          below. Do not ask about data that isn't in the schema.
        - Prioritize questions a C-level executive or department head would care about.
          'High' priority = directly affects business decisions. 'Medium' = provides useful
          context. 'Low' = interesting but not urgent.
        - Be SPECIFIC. Not "how are customers distributed" but "what is the distribution of
          customers across risk profiles, and which segment has the most high-risk customers?"
        - Include at least one question that requires JOINING multiple tables (cross-entity
          analysis), not just single-table queries.
        - Detect the business DOMAIN from the table/column names and provide context."""),
        ("human", """Here is the schema documentation (business names and relationships):

{schema}

Generate {n_goals} analytical goals for this dataset.""")
    ])

    chain = prompt | structured_llm
    result: ExploredGoals = chain.invoke({
        "schema": schema_summary,
        "n_goals": str(n_goals),
        "focus_instruction": focus_instruction,
    })

    mode = f"focus='{focus}'" if focus else "autonomous"
    print(f"  [goal_explorer] Domain: {result.domain} (mode: {mode})")
    print(f"  [goal_explorer] Generated {len(result.goals)} goal(s):")
    for i, goal in enumerate(result.goals, 1):
        print(f"    {i}. [{goal.perspective}/{goal.priority}] {goal.question[:80]}"
              f"{'...' if len(goal.question) > 80 else ''}")

    return result