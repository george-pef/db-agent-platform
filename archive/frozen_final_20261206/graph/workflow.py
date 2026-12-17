from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

from graph.state import AgentState
from agents.docs_preprocessor import docs_preprocessor_node
from agents.ddl_analyzer import ddl_analyzer_agent
from agents.selector import selector_node
from agents.db_profiler import db_profiler_node
from agents.doc_merger import doc_merger_agent
from agents.verifier import verifier_node
from agents.human_feedback_gate import human_feedback_gate_node

MAX_FEEDBACK_ITERATIONS = 3
MAX_VERIFIER_ITERATIONS = 2

conn = sqlite3.connect("checkpoints.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)


def should_retry_after_verifier(state: AgentState) -> str:
    """
    Conditional edge after verifier_node.
    - If issues were found AND the verifier retry limit hasn't been hit
      -> loop back to doc_merger with the issues as grounded context.
    - Otherwise -> proceed to the human feedback gate.
    """
    issues = state.get("verifier_issues") or []
    verifier_iteration = state.get("verifier_iteration") or 0

    if issues and verifier_iteration < MAX_VERIFIER_ITERATIONS:
        return "doc_merger"
    return "human_feedback_gate"


def should_continue_after_human_gate(state: AgentState) -> str:
    """
    Conditional edge after human_feedback_gate_node.
    - If feedback is still needed (resumed and re-flagged) -> loop back
      through doc_merger -> verifier again.
    - Otherwise -> END.
    """
    iteration = state.get("feedback_iteration") or 0
    if state.get("requires_human_feedback") and iteration < MAX_FEEDBACK_ITERATIONS:
        return "doc_merger"
    return END


def increment_verifier_iteration(state: AgentState):
    """Small helper node: bumps the verifier TTL counter before looping back."""
    return {"verifier_iteration": (state.get("verifier_iteration") or 0) + 1}


def build_graph():
    """
    Builds and compiles the LangGraph cyclic workflow.

    Flow:
        docs_preprocessor -> ddl_analyzer -> selector -> db_profiler -> doc_merger
                                                                              |
                                                                          verifier
                                                                         /         \\
                                                          issues found /             \\ no issues
                                                          (loop, TTL<2)               v
                                                              v                human_feedback_gate
                                                          doc_merger          /                 \\
                                                                   needs feedback                 no feedback
                                                                   (loop, TTL<3)                       v
                                                                       v                              END
                                                                   doc_merger
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("docs_preprocessor", docs_preprocessor_node)
    workflow.add_node("ddl_analyzer", ddl_analyzer_agent)
    workflow.add_node("selector", selector_node)
    workflow.add_node("db_profiler", db_profiler_node)
    workflow.add_node("doc_merger", doc_merger_agent)
    workflow.add_node("verifier", verifier_node)
    workflow.add_node("verifier_iteration_tracker", increment_verifier_iteration)
    workflow.add_node("human_feedback_gate", human_feedback_gate_node)

    workflow.add_edge(START, "docs_preprocessor")
    workflow.add_edge("docs_preprocessor", "ddl_analyzer")
    workflow.add_edge("ddl_analyzer", "selector")
    workflow.add_edge("selector", "db_profiler")
    workflow.add_edge("db_profiler", "doc_merger")
    workflow.add_edge("doc_merger", "verifier")

    workflow.add_conditional_edges(
        "verifier",
        should_retry_after_verifier,
        {
            "doc_merger": "verifier_iteration_tracker",
            "human_feedback_gate": "human_feedback_gate"
        }
    )
    workflow.add_edge("verifier_iteration_tracker", "doc_merger")

    workflow.add_conditional_edges(
        "human_feedback_gate",
        should_continue_after_human_gate,
        {
            "doc_merger": "doc_merger",
            END: END
        }
    )

    return workflow.compile(checkpointer=checkpointer)


agent_graph = build_graph()