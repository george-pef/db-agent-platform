from langgraph.types import interrupt
from graph.state import AgentState

MAX_FEEDBACK_ITERATIONS = 3


def human_feedback_gate_node(state: AgentState):
    """
    Runs AFTER the verifier has passed (no remaining deterministic/grounded
    issues). If the documentation still has columns needing human
    clarification, raises a SINGLE interrupt() with all pending questions.

    This is kept as a separate node (rather than living inside doc_merger)
    so the graph's flow is explicit: doc_merger -> verifier -> [loop back
    to doc_merger if issues] -> human_feedback_gate -> [loop back to
    doc_merger if human feedback needed] -> END.
    """
    iteration = state.get("feedback_iteration") or 0

    if state.get("requires_human_feedback") and iteration < MAX_FEEDBACK_ITERATIONS:
        resumed_human_input = interrupt({
            "message": "Some columns need clarification before documentation can be finalized.",
            "questions": state.get("human_questions", []),
            "iteration": iteration + 1,
            "max_iterations": MAX_FEEDBACK_ITERATIONS
        })

        return {
            "human_input": resumed_human_input,
            "feedback_iteration": iteration + 1,
            "verifier_issues": []  # clear so the next doc_merger pass starts fresh
        }

    return {
        "requires_human_feedback": False
    }