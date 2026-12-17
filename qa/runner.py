"""
Runs ONE question through the Q&A LangGraph, safely.

Why this module exists (bugs found in the 18/10 evaluation):
  1. qa_main.py single-question mode reused a FIXED thread_id ("qa_session_001")
     with a persistent SqliteSaver checkpointer. State from previous questions
     (final_answer, clarification_response, clarification_iteration…) leaked into
     the next run → answers of another question were printed (Q18, Q37).
  2. When the graph paused at clarification_gate (interrupt), the CLI did not
     notice: it printed "[ERROR] Pipeline completed but no answer was produced."
     and the clarifying question was lost (Q37, Q40).

Fix: a fresh thread per question, explicit interrupt detection, optional
resume with the user's clarification. Pure orchestration — no LLM/DB imports,
so it is unit-testable with a fake graph.
"""
import os
import uuid
from typing import Callable, Optional

from langgraph.types import Command

DEFAULT_DOC_PATH = "generated_docs/schema_1_documentation.json"


def resolve_doc_path(argv: list) -> tuple:
    """
    Returns (doc_path, remaining_args). Priority: --doc <path> > env QA_DOC_PATH > default.
    """
    args = list(argv)
    doc = os.environ.get("QA_DOC_PATH") or DEFAULT_DOC_PATH
    if "--doc" in args:
        i = args.index("--doc")
        if i + 1 >= len(args):
            raise SystemExit("--doc needs a path")
        doc = args[i + 1]
        del args[i:i + 2]
    return doc, args


def _pending_interrupt(graph, config) -> Optional[dict]:
    snap = graph.get_state(config)
    for task in (snap.tasks or ()):
        for itr in (getattr(task, "interrupts", None) or ()):
            value = getattr(itr, "value", itr)
            return value if isinstance(value, dict) else {"clarifying_question": str(value)}
    return None


def _verified_answer(question: str, doc_path: str) -> Optional[dict]:
    """
    Golden-example cache (25/11): a question a user already confirmed as correct is answered with the verified
    SQL, executed on the current data, so the same question always gets the same query. Returns None when there
    is no verified match or the verified SQL no longer runs (then the normal workflow answers).
    """
    from qa import golden
    hit = golden.exact_match(doc_path, question)
    if not hit:
        return None
    from qa.agents.sql_executor import execute_sql
    from qa.agents.refiner import RefinedCandidate
    from qa.agents.candidate_selector import SelectionOutcome
    from qa.agents.answer_synthesizer import synthesize_answer
    result = execute_sql(hit["sql"])
    if not result.success:
        print(f"  [golden] verified SQL failed, using the workflow: {result.error}")
        return None
    winner = RefinedCandidate(sql=hit["sql"], strategy="verified", result=result)
    final = synthesize_answer(question, SelectionOutcome(winner=winner, total_executable=1, agreement_count=1,
                                                         distinct_result_groups=1, reason="verified example"))
    print(f"  [golden] answered with the verified SQL of: {hit['question'][:70]}")
    return dict(status="answered", answer=final.answer, clarifying_question="", sql=hit["sql"], final=final,
                thread_id="verified", source="verified")


def ask(graph, question: str, doc_path: str,
        on_clarify: Optional[Callable[[str], Optional[str]]] = None, use_golden: bool = True) -> dict:
    """
    Runs one question on a FRESH thread.

    on_clarify(clarifying_question) -> reply | None
        Called if the graph asks for clarification. Return the user's reply to
        resume, or None to stop and report status="clarify" (batch mode).

    Returns a dict:
      status: "answered" | "refused" | "clarify" | "error"
      answer, clarifying_question, sql, final (FinalAnswer or None), thread_id
    """
    if use_golden:
        cached = _verified_answer(question, doc_path)
        if cached is not None:
            return cached
    thread_id = f"qa_{uuid.uuid4().hex}"
    config = {"configurable": {"thread_id": thread_id}}
    out = dict(status="error", answer="", clarifying_question="", sql="",
               final=None, thread_id=thread_id)

    graph.invoke({"question": question, "doc_path": doc_path}, config=config)

    pending = _pending_interrupt(graph, config)
    if pending is not None:
        cq = pending.get("clarifying_question") or pending.get("message") or ""
        out["clarifying_question"] = cq
        reply = on_clarify(cq) if on_clarify else None
        if not reply:
            out["status"] = "clarify"
            return out
        graph.invoke(Command(resume=reply), config=config)
        if _pending_interrupt(graph, config) is not None:   # asked again → give up
            out["status"] = "clarify"
            return out

    values = graph.get_state(config).values
    final = values.get("final_answer")
    out["final"] = final
    if final is None:
        return out                                            # status stays "error"
    out["answer"] = getattr(final, "answer", "") or ""
    out["sql"] = getattr(final, "sql", "") or ""
    refused = (values.get("is_answerable") is False
               or "'NOT_ANSWERABLE'" in out["sql"].upper().replace('"', "'"))
    out["status"] = "refused" if refused else "answered"
    return out
