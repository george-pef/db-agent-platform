"""
Social Intelligence Orchestrator — Unified agentic pipeline.

Schema-agnostic: works for any documented database (social_db, crm_dw, etc.)
by reading all domain knowledge from the IndexBundle (Project 1 output).

Pipeline:
  User Input
    → Intent Planner (ReAct routing)
    → [question] → Q&A Pipeline → text answer
    → [chart/dashboard] → SQL Planner → Execute → Analyst Agent → ChartDecision
    → Frontend renders with JS chart palette (HITL approval in UI)

References:
  ReAct: Yao et al. (2022)
  LIDA: Dibia, ACL 2023
  Data Formulator 2: Microsoft CHI 2025
"""

import os
from typing import List, Optional
from dataclasses import dataclass, field
from decimal import Decimal
from sqlalchemy import text


@dataclass
class ChartResult:
    """One executed query + visualization decision."""
    question: str
    sql: str
    columns: List[str]
    rows: List[List]
    decision: Optional[object]  # ChartDecision
    perspective: str
    error: Optional[str] = None

    @property
    def has_chart(self) -> bool:
        return self.decision is not None and len(self.rows) > 0


@dataclass
class OrchestratorResult:
    """Full result of one orchestrator run."""
    intent: object              # IntentPlan
    schema_name: str
    text_answer: Optional[str] = None
    charts: List[ChartResult] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def is_question(self) -> bool:
        return self.intent.intent == 'question'

    @property
    def needs_hitl(self) -> bool:
        return self.intent.intent in ('chart', 'dashboard') and len(self.charts) > 0


def _get_engine(schema_name: str):
    from sqlalchemy import create_engine
    from dotenv import dotenv_values
    env = dotenv_values(".env")
    return create_engine(
        f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
        f"@{env.get('DB_HOST','127.0.0.1')}:{env.get('DB_PORT','3306')}/{schema_name}",
        pool_pre_ping=True
    )


def _execute_sql(sql: str, schema_name: str):
    """Executes SQL and returns (rows, columns) with Decimal → float."""
    engine = _get_engine(schema_name)
    with engine.connect() as conn:
        result = conn.execute(text(sql))
        columns = list(result.keys())
        rows = [
            [float(v) if isinstance(v, Decimal) else v for v in row]
            for row in result.fetchall()
        ]
    return rows, columns


def _get_doc_path(schema_name: str) -> str:
    paths = {
        'social_db': 'generated_docs/social_db_documentation.json',
        'crm_dw':    'generated_docs/schema_1_documentation.json',
    }
    return paths.get(schema_name, f'generated_docs/{schema_name}_documentation.json')


def _generate_dashboard_questions(intent, bundle) -> list:
    """
    Generates N diverse analytical questions for dashboard intent.
    Covers different analytical dimensions: comparison, trend, 
    distribution, topic breakdown, anomaly.
    """
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate
    from pydantic import BaseModel, Field
    from typing import List as TList

    class Questions(BaseModel):
        questions: TList[str] = Field(
            description="List of diverse analytical questions"
        )

    # Build schema context from bundle
    tables = list({e.column.table_name for e in bundle.catalog.entries})
    col_vals = {}
    for val_key, locations in list(bundle.value_index.value_map.items())[:30]:
        for table, col, original in locations:
            k = f"{table}.{col}"
            if k not in col_vals:
                col_vals[k] = []
            if len(col_vals[k]) < 5:
                col_vals[k].append(str(original))

    schema_hint = f"Tables: {', '.join(tables)}\n"
    schema_hint += "Known values:\n" + "\n".join(
        f"  {k}: {', '.join(v)}" for k, v in list(col_vals.items())[:15]
    )

    n = intent.n_charts if hasattr(intent, 'n_charts') else 5
    focus = intent.focus or "general sentiment analysis"
    entities = intent.entity_filters or []
    attributes = intent.attribute_filters or []

    llm = ChatOpenAI(model="gpt-4o", temperature=0.3)
    structured = llm.with_structured_output(Questions)

    prompt = ChatPromptTemplate.from_messages([
        ("system", f"""You generate diverse analytical questions for a data dashboard.
Each question must explore a DIFFERENT analytical dimension.
Use these dimensions (one per question):
  1. COMPARISON: How do brands compare on a key metric?
  2. TREND: How has sentiment changed over time (by date)?
  3. DISTRIBUTION: What is the breakdown (positive/negative/neutral)?
  4. TOPIC BREAKDOWN: Which topics drive positive/negative sentiment?
  5. ANOMALY: Which brand/topic has the most extreme values?

Rules:
- Questions must be answerable by SQL on this database
- Reference actual column/table names from the schema
- Make questions specific — not "analyze sentiment" but 
  "What is the average sentiment score per brand name?"
- For trend questions: use date_key grouped by month or week
- For topic questions: join with dim_topic to get topic_name
- Always ask for brand_name not brand_key

{schema_hint}

Focus: {focus}
Entities of interest: {entities or 'all brands'}
Attributes: {attributes or 'all topics'}"""),
        ("human", f"""Generate exactly {n} specific SQL-answerable questions for a dashboard about: {focus}

        Each question must name:
        1. The exact metric (e.g. 'average sentiment score', 'count of posts', 'percentage of positive')
        2. The exact grouping (e.g. 'per brand name', 'per month', 'per topic name')

        Do NOT mention specific table names — the system will find the right tables automatically.
        Do NOT use technical terms like 'fact_sentiment_daily' or 'dim_brand'.
        Write questions as a business analyst would ask them.

        Examples of good questions:
        - 'What is the average sentiment score per brand name?'
        - 'How has the average sentiment score changed per month?'
        - 'What is the count of positive, negative and neutral posts per brand name?'
        - 'What is the average sentiment score per topic name and brand name?'
        - 'Which brand name has the highest negative post count?'

        Available tables by row count:
        {chr(10).join(f'  - {t}: {c} rows' for t,c in sorted(bundle.table_stats.items(), key=lambda x:-x[1]) if c > 0)}

        Generate {n} diverse questions covering different analytical angles.""")
    ])

    try:
        result = (prompt | structured).invoke({})
        questions = result.questions[:n]
        print(f"  [dashboard] Generated {len(questions)} questions:")
        for q in questions:
            print(f"    - {q[:70]}...")
        return questions
    except Exception as e:
        print(f"  [dashboard] Question generation failed: {e}")
        return [focus or "What are the key sentiment metrics in this database?"]


def _enrich_question(user_input: str, conversation_history: list) -> str:
    """
    Enriches an ambiguous user message with context from conversation history.
    
    Handles cases like:
    - "show me that as a chart" → understands what "that" is
    - "what about Company 3?" → knows what metric we were discussing
    - "compare with the previous" → knows what to compare
    
    Uses a lightweight LLM call to resolve references.
    Only activates when the message contains ambiguous pronouns/references.
    """
    AMBIGUOUS_SIGNALS = [
        'that', 'this', 'it', 'those', 'these',
        'previous', 'last', 'above', 'same',
        'what about', 'and for', 'now compare',
        'also show', 'do the same'
    ]
    
    lower = user_input.lower()
    has_ambiguity = any(sig in lower for sig in AMBIGUOUS_SIGNALS)
    
    # No ambiguity or no history → return as-is
    if not has_ambiguity or not conversation_history:
        return user_input
    
    # Build compact history summary
    recent = conversation_history[-4:]
    history_str = "\n".join(
        f"{'User' if t['role']=='user' else 'Assistant'}: {str(t['content'])[:150]}"
        for t in recent
    )
    
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate
    
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You resolve ambiguous references in data analytics questions.
Given a conversation history and a new message, rewrite the message to be
self-contained and unambiguous. Keep it concise.

Examples:
- History: "Posts per brand: Company 1 155, Company 3 7"
  Message: "show me that as a bar chart"
  Result: "show me a bar chart of posts per brand"

- History: "Average sentiment per brand discussed"  
  Message: "what about Company 3 specifically?"
  Result: "what is the average sentiment score for Company 3?"

If the message is already clear, return it unchanged."""),
        ("human", """Conversation history:
{history}

New message: {message}

Rewrite to be self-contained (or return unchanged if already clear):""")
    ])
    
    try:
        response = (prompt | llm).invoke({
            "history": history_str,
            "message": user_input
        })
        enriched = response.content.strip()
        if enriched != user_input:
            print(f"  [orchestrator] Enriched: '{user_input}' → '{enriched}'")
        return enriched
    except Exception:
        return user_input


def run_intelligence(
    user_input: str,
    schema_name: str,
    conversation_history: list = None,
) -> OrchestratorResult:
    """
    Main orchestrator — schema-agnostic agentic pipeline.

    Args:
        user_input:           Raw user request
        schema_name:          Which database ('social_db' or 'crm_dw')
        conversation_history: Previous turns for multi-turn context
                              [{"role": "user", "content": "..."},
                               {"role": "assistant", "content": "..."}]
    """
    from qa.indexing.index_cache import build_or_load_index
    from qa.graph.qa_workflow import set_index_bundle
    from social.agents.intent_planner import plan_intent
    from social.agents.analyst_agent import decide_visualization

    conversation_history = conversation_history or []

    print(f"\n[orchestrator] schema={schema_name} | "
          f"turns={len(conversation_history)} | "
          f"input={user_input[:60]}...")

    # Load IndexBundle for this schema
    doc_path = _get_doc_path(schema_name)
    os.environ['DB_NAME'] = schema_name
    bundle = build_or_load_index(doc_path)
    set_index_bundle(bundle)

    # Step 1: Intent Planning με conversation context
    print("[orchestrator] Step 1: Intent planning...")
    try:
        intent = plan_intent(user_input, bundle, conversation_history)
    except Exception as e:
        from social.agents.intent_planner import IntentPlan
        intent = IntentPlan(
            intent='question',
            reasoning='fallback',
            focus=user_input
        )
        print(f"[orchestrator] Intent planning failed: {e}")

    result = OrchestratorResult(intent=intent, schema_name=schema_name)

    # Step 2a: Question → Q&A Pipeline
    if intent.intent == 'question':
        print("[orchestrator] Step 2: Q&A pipeline...")
        try:
            from qa.agents.schema_linker import link_schema
            from qa.agents.sql_generator import generate_sql_candidates
            from qa.agents.refiner import refine_all_candidates
            from qa.agents.candidate_selector import select_best_candidate
            from qa.agents.answer_synthesizer import synthesize_answer

            # Enrich question with conversation context if needed
            enriched_question = _enrich_question(user_input, conversation_history)

            linked = link_schema(
                question=enriched_question,
                catalog=bundle.catalog,
                value_index=bundle.value_index,
                join_graph=bundle.join_graph,
                table_stats=bundle.table_stats,  # ← αυτό λείπει
            )
            if not linked.understanding.is_answerable:
                result.text_answer = (
                    f"I can't answer that from the {schema_name} database. "
                    f"{linked.understanding.unanswerable_reason}"
                )
                return result

            candidates = generate_sql_candidates(enriched_question, linked)
            refined = refine_all_candidates(enriched_question, linked, candidates)
            outcome = select_best_candidate(refined)
            final = synthesize_answer(enriched_question, outcome)
            result.text_answer = final.answer

        except Exception as e:
            result.text_answer = f"Could not answer: {e}"
        return result

    # Step 2b: Chart/Dashboard → Q&A Pipeline × N → Analyst Agent
    # Uses the SAME Q&A pipeline as Project 2 — schema-agnostic via IndexBundle
    from qa.agents.schema_linker import link_schema
    from qa.agents.sql_generator import generate_sql_candidates
    from qa.agents.refiner import refine_all_candidates
    from qa.agents.candidate_selector import select_best_candidate
    from qa.agents.answer_synthesizer import synthesize_answer
    from social.agents.analyst_agent import decide_visualization

    # For dashboard: generate N analytical questions from the focus
    # For chart: use the user input directly as the question
    if intent.intent == 'dashboard':
        questions = _generate_dashboard_questions(intent, bundle)
    else:
        # Enrich the question with conversation context before sending to Q&A
        enriched = _enrich_question(user_input, conversation_history)
        questions = [enriched]

    print(f"[orchestrator] Step 2: Running {len(questions)} question(s) through Q&A pipeline...")

    for question in questions:
        print(f"  Q: {question[:60]}...")
        try:
            # Schema linking — finds relevant tables/columns from IndexBundle
            linked = link_schema(
                question=question,
                catalog=bundle.catalog,
                value_index=bundle.value_index,
                join_graph=bundle.join_graph,
                table_stats=bundle.table_stats,  # ← αυτό λείπει
            )

            if not linked.understanding.is_answerable:
                result.charts.append(ChartResult(
                    question=question, sql='',
                    columns=[], rows=[], decision=None,
                    perspective='unknown',
                    error=f"Not answerable: {linked.understanding.unanswerable_reason}"
                ))
                continue

            # SQL generation + execution-guided refinement
            candidates = generate_sql_candidates(question, linked)
            refined = refine_all_candidates(question, linked, candidates)
            outcome = select_best_candidate(refined)

            if not outcome or not outcome.winner or not outcome.winner.result or not outcome.winner.result.rows:
                result.charts.append(ChartResult(
                    question=question, sql=outcome.winner.sql if outcome and outcome.winner else '',
                    columns=[], rows=[], decision=None,
                    perspective=linked.understanding.complexity or 'unknown',
                    error="Query returned no rows"
                ))
                continue

            rows = [
                [float(v) if isinstance(v, Decimal) else v for v in row]
                for row in outcome.winner.result.rows
            ]
            columns = list(outcome.winner.result.columns)
            print(f"  → {len(rows)} rows, {len(columns)} columns")

            # Analyst Agent — visualization decision grounded in real data
            print(f"  [orchestrator] Analyst agent...")
            decision = decide_visualization(
                rows=rows,
                columns=columns,
                user_question=question,
                focus=intent.focus,
                explicit_chart_type=intent.explicit_chart_type,
            )

            result.charts.append(ChartResult(
                question=question,
                sql=outcome.winner.sql if outcome and outcome.winner else '',
                columns=columns,
                rows=rows,
                decision=decision,
                perspective=linked.understanding.complexity or 'comparison',
            ))

        except Exception as e:
            print(f"  ERROR: {e}")
            result.charts.append(ChartResult(
                question=question, sql='',
                columns=[], rows=[], decision=None,
                perspective='unknown', error=str(e)
            ))

    good = sum(1 for c in result.charts if c.has_chart)
    print(f"[orchestrator] Done: {good}/{len(result.charts)} charts ready.")
    return result
