"""
Intelligence Orchestrator — unified, schema-agnostic entry point of the UI
(/api/intelligence). Works for any documented database (social_db, crm_dw, …)
by reading all domain knowledge from the Project 1 documentation.

Pipeline (v2, 24/10/2026):
  User input (+ conversation history)
    → Intent Planner (ReAct routing: question | chart | dashboard)
    → question  → Q&A LangGraph (qa/runner.ask: refuse / clarify / grounded answer)
    → chart     → Q&A LangGraph → chart spec (rules) → narrator + critic
    → dashboard → semantic model → Dashboard Planner → Q&A LangGraph × N (parallel)
                  → chart spec (rules) → narrator + critic          (dashboard/pipeline.py)
    → frontend renders specs (HITL approve / edit / regenerate)

v1 (archive/social_orchestrator_v1_20261024.py) generated dashboard questions
from a prompt with hardcoded social-media terms, called the Q&A agents one by
one (losing refuse/clarify) and let an LLM pick charts from column names.

References: ReAct (Yao et al. 2022), NL2Dashboard (2601.06126), Data-to-Dashboard
(2505.23695), LIDA (Dibia 2023), Draco (Moritz et al. 2019), Snowflake Cortex Analyst.
"""

import os
import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class OrchestratorResult:
    """Full result of one orchestrator run."""
    intent: object                          # IntentPlan
    schema_name: str
    text_answer: Optional[str] = None
    status: str = "answered"                # answered | refused | clarify | error
    sql: str = ""
    dashboard: Optional[object] = None      # dashboard.pipeline.DashboardResult
    charts: List[object] = field(default_factory=list)   # dashboard.pipeline.DashboardItem
    kpis: List[object] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def needs_hitl(self) -> bool:
        return any(c.has_chart for c in self.charts)


def _get_doc_path(schema_name: str) -> str:
    paths = {
        'social_db': 'generated_docs/social_db_documentation.json',
        # schema_1_updated = schema_1 (P2 evaluation doc, untouched) + legal processes extension (09/11, not evaluated)
        'crm_dw':    'generated_docs/schema_1_updated_documentation.json',
    }
    return paths.get(schema_name, f'generated_docs/{schema_name}_documentation.json')


# A follow-up refers to the previous answer ("show the second chart as a line chart", "what about Dove?",
# "and for 2025?"). Only then is the conversation history used. Before 22/11 any message containing a word
# such as "chart", "it", "this", "last" or "first" counted as a follow-up, so almost every new request was
# rewritten with the previous topic, and the intent planner carried over its entities (filters, highlights).
_FOLLOWUP = re.compile(
    r"^\s*(and|also|now|then|ok|what about|how about)\b"
    r"|\b(show|make|turn|plot|draw|put|display|visuali[sz]e|change|switch|convert)\s+(me\s+)?(that|this|it|those|these|them)\b"
    r"|\b(that|this|it|those|these|them)\s+(as|into|in)\s+(a|an)?\s*\w*\s*(chart|graph|plot|table|line|bar|pie|doughnut|heatmap)\b"
    r"|\bthe\s+(first|second|third|fourth|fifth|sixth|last|previous|same|above)\s+(chart|kpi|graph|plot|one|answer|result|question|dashboard)\b"
    r"|\b(chart|kpi|graph)\s+#?\d\b"
    r"|\b(do|same)\s+(the\s+)?same\b|\bsame\s+(for|but|with)\b"
    r"|\b(previous|above)\s+(answer|result|chart|question|one)\b"
    r"|\b(compare|break)\s+(that|this|it|them)\b",
    re.I)
# corrections of the previous answer ("I want active and inactive branches", UI test 29/11): short messages only,
# a long request that happens to start with "Including ..." is a new topic
_CORRECTION = re.compile(r"^\s*(i want|i meant|i mean|include|including|exclude|excluding|only|but|instead|without|not)\b", re.I)
_CORRECTION_MAX_WORDS = 10


def is_followup(user_input: str, conversation_history: list) -> bool:
    """True when the message refers to the previous answer (and there is one)."""
    if not conversation_history:
        return False
    text = (user_input or "").strip()
    words = len(text.split())
    return bool(_FOLLOWUP.search(text)) or words <= 3 or (words <= _CORRECTION_MAX_WORDS and bool(_CORRECTION.search(text)))


def _enrich_question(user_input: str, conversation_history: list) -> str:
    """
    Rewrites a follow-up ("show me that as a bar chart", "what about Dove?") into a
    self-contained request using the recent conversation. Only runs for follow-ups.
    """
    if not is_followup(user_input, conversation_history):
        return user_input

    recent = conversation_history[-4:]
    history_str = "\n".join(
        f"{'User' if t['role'] == 'user' else 'Assistant'}: "
        f"{str(t['content'])[:200 if t['role'] == 'user' else 1500]}"
        for t in recent
    )

    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You resolve references in data analytics requests.
Given a conversation history and a new message, rewrite the message to be
self-contained and unambiguous. Keep it concise. Keep any requested chart type.
If the message refers to an element by position ("the second chart", "chart 3", "the first KPI"),
use the numbered list of the previous answer and restate that element's QUESTION in full.
If the message is already clear, return it unchanged."""),
        ("human", "Conversation history:\n{history}\n\nNew message: {message}\n\nSelf-contained version:")
    ])
    try:
        enriched = (prompt | llm).invoke({"history": history_str, "message": user_input}).content.strip()
        if enriched and enriched != user_input:
            print(f"  [orchestrator] Enriched: '{user_input}' → '{enriched}'")
            return enriched
    except Exception as e:
        print(f"  [orchestrator] enrichment skipped: {e}")
    return user_input


def run_intelligence(
    user_input: str,
    schema_name: str,
    conversation_history: list = None,
) -> OrchestratorResult:
    """
    Main orchestrator — schema-agnostic agentic pipeline.

    Args:
        user_input:           raw user request
        schema_name:          which database ('social_db', 'crm_dw', ...)
        conversation_history: previous turns [{"role": "user"|"assistant", "content": "..."}]
    """
    from qa.indexing.index_cache import build_or_load_index
    from qa.graph.qa_workflow import set_index_bundle
    from social.agents.intent_planner import plan_intent
    from dashboard.pipeline import run_dashboard, run_single_chart, _qa_graph

    conversation_history = conversation_history or []
    print(f"\n[orchestrator] schema={schema_name} | turns={len(conversation_history)} | "
          f"input={user_input[:60]}...")

    doc_path = _get_doc_path(schema_name)
    os.environ['DB_NAME'] = schema_name
    bundle = build_or_load_index(doc_path)
    set_index_bundle(bundle)

    # Step 1: intent. A failure here (e.g. network) is an ERROR, never a silent
    # fallback to 'question' (bug found in the 22/10 baseline: dashboards were
    # answered as plain questions when the API connection dropped).
    try:
        followup = is_followup(user_input, conversation_history)
        # a new, self-contained request starts a new topic: no history, so no entities/focus carry over
        intent = plan_intent(user_input, bundle, conversation_history if followup else [])
    except Exception as e:
        from social.agents.intent_planner import IntentPlan
        print(f"[orchestrator] Intent planning failed: {e}")
        return OrchestratorResult(
            intent=IntentPlan(intent='error', reasoning='intent planning failed', focus=user_input),
            schema_name=schema_name, status="error",
            error=f"The request could not be processed (intent planning failed: {type(e).__name__}: {e}). "
                  f"Please try again.")

    result = OrchestratorResult(intent=intent, schema_name=schema_name)
    request = _enrich_question(user_input, conversation_history)

    try:
        if intent.intent == 'dashboard':
            dash = run_dashboard(request, intent, bundle, doc_path)
            result.dashboard, result.kpis, result.charts = dash, dash.kpis, dash.charts
            if not any(c.has_chart for c in dash.charts) and not any(k.status == "answered" for k in dash.kpis):
                result.status = "refused"
                result.text_answer = ("I could not build this dashboard from the "
                                      f"{schema_name} data." + (" " + " ".join(dash.not_available)
                                                                if dash.not_available else ""))
            return result

        if intent.intent == 'chart':
            item = run_single_chart(request, bundle, doc_path, intent.explicit_chart_type)
            if item.spec and item.spec.get("type") == "kpi":
                result.kpis = [item]
            else:
                result.charts = [item]
            if item.status != "answered":
                result.status = item.status
                result.text_answer = item.message
            return result

        # question → the full Q&A graph (refuse / clarify / grounded answer)
        from qa.runner import ask
        res = ask(_qa_graph(), request, doc_path, on_clarify=None)
        result.status = res["status"]
        result.sql = res.get("sql") or ""
        if res["status"] == "clarify":
            result.text_answer = f"I need one clarification: {res['clarifying_question']}"
        else:
            result.text_answer = res.get("answer") or "No answer was produced."
        return result

    except Exception as e:
        import traceback; traceback.print_exc()
        result.status, result.error = "error", f"{type(e).__name__}: {e}"
        return result
