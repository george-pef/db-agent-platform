from langgraph.types import Command
from graph.workflow import agent_graph
from core.database import load_docs_from_env

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
SCHEMA_PATH = "schemas/crm_dw_anonymized_2.sql"
THREAD_ID = "crm_dw_anonymized_2_run_002"

config = {"configurable": {"thread_id": THREAD_ID}}


def run_initial():
    """
    First run: loads the SQL schema and docs, starts the graph.
    If ambiguous columns are found, the graph pauses and prints questions.
    """
    print("\n" + "="*60)
    print("STARTING DB AGENT PLATFORM")
    print("="*60)

    doc_paths = load_docs_from_env()
    print(f"\n Docs loaded: {len(doc_paths)} file(s)")
    print(f" Schema: {SCHEMA_PATH}\n")

    initial_state = {
        "input_file_path": SCHEMA_PATH,
        "doc_file_paths": doc_paths,
        "human_input": "",
        "feedback_iteration": 0
    }

    result = agent_graph.invoke(initial_state, config=config)
    _handle_result(result)


def submit_feedback(feedback_text: str):
    """
    Resume run: injects human feedback and continues from where the graph paused.
    Call this after run_initial() if the graph asked for clarification.

    Args:
        feedback_text: Your answer to the agent's questions.
                       e.g. "col_2 is customer full name, col_3 is email address"
    """
    print("\n" + "="*60)
    print("SUBMITTING HUMAN FEEDBACK")
    print("="*60)
    print(f"\n Feedback: {feedback_text}\n")

    # Command(resume=...) is the LangGraph way to resume after interrupt()
    result = agent_graph.invoke(Command(resume=feedback_text), config=config)
    _handle_result(result)


def _debug(result: dict):
    """Prints raw debug info to diagnose profiler and merger output."""
    print("\n--- DEBUG ---")
    print("Result keys:", list(result.keys()))
    print("output_file_path:", result.get("output_file_path"))
    print("final_documentation length:", len(result.get("final_documentation") or ""))
    print("requires_human_feedback:", result.get("requires_human_feedback"))
    print("feedback_iteration:", result.get("feedback_iteration"))

    # Check for interrupt
    interrupt_data = result.get("__interrupt__")
    if interrupt_data:
        print("\nINTERRUPT DETECTED:")
        print(json.dumps(interrupt_data, indent=2, default=str))

    profiled = result.get("profiled_data")
    if profiled:
        print("\nProfiled Data:")
        print(json.dumps(profiled, indent=2, default=str))
    else:
        print("\nProfiled Data: EMPTY")
    print("--- END DEBUG ---\n")


def _handle_result(result: dict):
    """Prints the result of each graph invocation."""

    # Detect interrupt — graph is paused waiting for human input
    interrupt_data = result.get("__interrupt__")
    if interrupt_data:
        # Extract questions from interrupt payload
        payload = interrupt_data[0].value if isinstance(interrupt_data, list) else interrupt_data
        questions = payload.get("questions", []) if isinstance(payload, dict) else []
        iteration = payload.get("iteration", 1) if isinstance(payload, dict) else 1

        print(f"NEEDS HUMAN FEEDBACK (iteration {iteration}/3)")
        print("-"*60)
        print("Please answer the following and call submit_feedback():\n")
        for i, q in enumerate(questions, 1):
            print(f"  {i}. {q}")
        print("\nExample:")
        print('  submit_feedback("col_2 is customer name, col_3 is email")')
        return

    if result.get("requires_human_feedback"):
        questions = result.get("human_questions", [])
        iteration = result.get("feedback_iteration", 1)
        print(f"NEEDS HUMAN FEEDBACK (iteration {iteration}/3)")
        print("-"*60)
        for i, q in enumerate(questions, 1):
            print(f"  {i}. {q}")
        return

    print("SUCCESS — Documentation generated!")
    print("-"*60)
    print(f"  Saved at      : {result.get('output_file_path')}")
    print(f"  Feedback loops: {result.get('feedback_iteration', 0)}")
    print("\n--- PREVIEW (first 1000 chars) ---\n")
    preview = result.get("final_documentation", "")
    print(preview[:1000] if preview else "EMPTY")


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    run_initial()

    # After run_initial(), if questions appear, comment out run_initial()
    # and uncomment submit_feedback() with your answers:
    #
    #submit_feedback("""
    #table_1: col_10 is Postal Code, col_11 is Employee Count, col_12 is VAT Number,
    #col_13 is Language Code, col_15 is Active Status, col_16 is Is Customer flag,
    #col_17 is Country ID (FK to countries), col_18 is Parent Company ID (FK to same table).
    #table_2: col_10 is Tax Amount, col_11 is Discount Amount,
    #col_12 is Salesperson ID, col_13 is Payment Terms, col_14 is Invoice Status.

    #Additionally important: table_1.col_3 (Registration Number) and table_2.col_3 (Lead ID)
    #both ultimately refer to the same external CRM contract reference number for that
    #business account, even though there is no formal foreign key between them in the database.
    #""")