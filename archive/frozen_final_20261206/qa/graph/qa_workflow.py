import sqlite3
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import interrupt

from qa.graph.qa_state import QAState
from qa.agents.schema_linker import link_schema
from qa.agents.sql_generator import generate_sql_candidates
from qa.agents.refiner import refine_all_candidates
from qa.agents.candidate_selector import select_best_candidate
from qa.agents.answer_synthesizer import synthesize_answer, FinalAnswer
from qa.agents.sql_executor import ExecutionResult

MAX_CLARIFICATION_ROUNDS = 1

conn = sqlite3.connect("qa_checkpoints.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)

# ---------- Index bundle registry (module-level, not in state) ----------
# The indexing structures are heavy, immutable objects built once at startup.
# Storing them in the LangGraph state would fail serialization (they contain
# numpy arrays, DB connections, etc.). Instead, qa_main.py sets them here
# before invoking the graph, and nodes read them via get_index_bundle().

_index_bundle = None


def set_index_bundle(bundle):
    """Called once by qa_main.py at startup after building/loading the index."""
    global _index_bundle
    _index_bundle = bundle


def get_index_bundle():
    """Called by nodes that need the indexing structures."""
    if _index_bundle is None:
        raise RuntimeError(
            "Index bundle not set. Call set_index_bundle() before running the graph."
        )
    return _index_bundle


# ---------- Nodes ----------

def _alias_doc(doc_path: str) -> str:
    """
    Semantic aliasing (06/12, qa/agents/aliasing.py): on by default since the ablation of 06/12 (cryptic 79.5 -> 87.2%,
    anonymised 48.7 -> 69.2%, readable unchanged); QA_ALIAS=0 switches it off.
    """
    import os
    return doc_path if os.environ.get("QA_ALIAS", "1") != "0" and doc_path else ""


def schema_linking_node(state: QAState):
    """Stages 1-2: assess the question, then link it to the relevant schema."""
    bundle = get_index_bundle()

    question = state["question"]
    clarification = state.get("clarification_response")
    if clarification:
        question = f"{question}\n\n(User clarification: {clarification})"

    linked = link_schema(
        question=question,
        catalog=bundle.catalog,
        value_index=bundle.value_index,
        join_graph=bundle.join_graph,
        relationships=getattr(bundle.doc, "relationships", None), row_counts=getattr(bundle, "table_stats", None),
        alias_doc=_alias_doc(state.get("doc_path", "")),
    )

    u = linked.understanding
    return {
        "linked_schema": linked,
        "is_answerable": u.is_answerable,
        "unanswerable_reason": u.unanswerable_reason,
        "is_ambiguous": u.is_ambiguous and not clarification,
        "clarifying_question": u.clarifying_question,
    }


def clarification_gate_node(state: QAState):
    """Human-in-the-loop gate for genuinely ambiguous questions."""
    iteration = state.get("clarification_iteration") or 0

    if state.get("is_ambiguous") and iteration < MAX_CLARIFICATION_ROUNDS:
        response = interrupt({
            "message": "I need one clarification before I can answer accurately.",
            "clarifying_question": state.get("clarifying_question", ""),
            "original_question": state["question"],
        })
        return {
            "clarification_response": response,
            "clarification_iteration": iteration + 1,
        }

    return {"is_ambiguous": False}


def sql_generation_node(state: QAState):
    """Stage 3: generate multiple SQL candidates from the linked schema."""
    # few-shot: verified question -> SQL pairs of similar questions (golden examples, 25/11)
    from qa import golden
    examples = golden.format_examples(golden.similar_examples(state.get("doc_path", ""), state["question"]))
    candidates = generate_sql_candidates(
        question=state["question"],
        linked=state["linked_schema"],
        examples=examples,
    )
    return {"candidates": candidates}


def refinement_node(state: QAState):
    """Stage 4: execute each candidate; fix failures using DB error feedback."""
    refined = refine_all_candidates(
        question=state["question"],
        linked=state["linked_schema"],
        candidates=state["candidates"],
    )
    return {"refined_candidates": refined}


def selection_node(state: QAState):
    """Stage 5: pick the best candidate via execution-result self-consistency."""
    outcome = select_best_candidate(state["refined_candidates"])
    return {"selection_outcome": outcome}


def synthesis_node(state: QAState):
    """Stage 6: synthesize a grounded natural-language answer."""
    final = synthesize_answer(
        question=state["question"],
        outcome=state["selection_outcome"],
    )
    return {"final_answer": final}


def unanswerable_node(state: QAState):
    """Terminal node for out-of-scope questions — honest refusal."""
    reason = state.get("unanswerable_reason") or "This question can't be answered from the available data."
    final = FinalAnswer(
        answer=f"I can't answer that from this database. {reason}",
        sql="",
        result=ExecutionResult(success=False, columns=[], rows=[], row_count=0),
        grounding_passed=True,
    )
    print(f"  [unanswerable] {reason}")
    return {"final_answer": final}


# ---------- Conditional edges ----------

def route_after_linking(state: QAState) -> str:
    if not state.get("is_answerable"):
        return "unanswerable"
    if state.get("is_ambiguous"):
        return "clarification_gate"
    return "sql_generation"


def route_after_clarification(state: QAState) -> str:
    if state.get("clarification_response") and state.get("clarification_iteration", 0) > 0:
        if state.get("is_ambiguous"):
            return "schema_linking"
    return "sql_generation"


def build_qa_graph(checkpointer_override=None):
    """
    Builds the Q&A LangGraph workflow.

    Flow:
        schema_linking
             |
        [answerable?] --no--> unanswerable -> END
             | yes
        [ambiguous?] --yes--> clarification_gate --(interrupt)--> schema_linking
             | no
        sql_generation -> refinement -> selection -> synthesis -> END
    """
    workflow = StateGraph(QAState)

    workflow.add_node("schema_linking", schema_linking_node)
    workflow.add_node("clarification_gate", clarification_gate_node)
    workflow.add_node("sql_generation", sql_generation_node)
    workflow.add_node("refinement", refinement_node)
    workflow.add_node("selection", selection_node)
    workflow.add_node("synthesis", synthesis_node)
    workflow.add_node("unanswerable", unanswerable_node)

    workflow.add_edge(START, "schema_linking")

    workflow.add_conditional_edges(
        "schema_linking",
        route_after_linking,
        {
            "unanswerable": "unanswerable",
            "clarification_gate": "clarification_gate",
            "sql_generation": "sql_generation",
        },
    )

    workflow.add_conditional_edges(
        "clarification_gate",
        route_after_clarification,
        {
            "schema_linking": "schema_linking",
            "sql_generation": "sql_generation",
        },
    )

    workflow.add_edge("sql_generation", "refinement")
    workflow.add_edge("refinement", "selection")
    workflow.add_edge("selection", "synthesis")
    workflow.add_edge("synthesis", END)
    workflow.add_edge("unanswerable", END)

    return workflow.compile(checkpointer=checkpointer if checkpointer_override is None else checkpointer_override)


qa_graph = build_qa_graph()