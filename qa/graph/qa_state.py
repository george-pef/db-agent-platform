from typing import Optional, TypedDict, List, Any


class QAState(TypedDict):
    """
    Shared state for the Q&A LangGraph workflow.

    The indexing structures (catalog, value_index, join_graph) are NOT stored
    here — they're heavy, immutable objects that can't be serialized into the
    checkpoint. Instead they live in a module-level registry that nodes access
    directly (see qa/graph/qa_workflow.py: set_index_bundle / get_index_bundle).
    """
    # --- Input ---
    question: str
    doc_path: str

    # --- Stage 1-2: question understanding + schema linking ---
    linked_schema: Optional[Any]  # LinkedSchema
    is_answerable: Optional[bool]
    unanswerable_reason: Optional[str]
    is_ambiguous: Optional[bool]
    clarifying_question: Optional[str]
    clarification_response: Optional[str]
    clarification_iteration: Optional[int]

    # --- Stage 3-4: SQL generation + refinement ---
    candidates: Optional[List[Any]]
    refined_candidates: Optional[List[Any]]

    # --- Stage 5: selection ---
    selection_outcome: Optional[Any]

    # --- Stage 6: final answer ---
    final_answer: Optional[Any]