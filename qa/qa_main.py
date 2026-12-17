"""
Q&A System — Project 2 Entrypoint

Usage:
  python qa/qa_main.py "How many branches does the bank have?"
  python qa/qa_main.py --doc generated_docs/<other>_documentation.json "question"
  python qa/qa_main.py                       # interactive mode
  QA_DOC_PATH=... python qa/qa_main.py ...   # alternative to --doc

Each question runs on its own fresh LangGraph thread (no state leakage between
questions). If the system needs a clarification it asks you in the terminal and
resumes with your reply.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from qa.indexing.index_cache import build_or_load_index
from qa.graph.qa_workflow import qa_graph, set_index_bundle
from qa.runner import ask, resolve_doc_path


def _terminal_clarify(clarifying_question: str):
    print("\n" + "-" * 60)
    print("CLARIFICATION NEEDED:")
    print(f"  {clarifying_question}")
    if not sys.stdin.isatty():
        return None
    try:
        reply = input("Your answer (empty = skip): ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    return reply or None


def print_result(res: dict) -> None:
    status = res["status"]
    print("\n" + "=" * 60)
    print(f"STATUS: {status.upper()}")

    if status == "clarify":
        print("The system asked for clarification (no answer produced):")
        print(f"  {res['clarifying_question']}")
        print("=" * 60)
        return
    if status == "error":
        print("[ERROR] Pipeline completed but no answer was produced.")
        print("=" * 60)
        return

    final = res["final"]
    print("ANSWER:")
    print(f"  {final.answer}")
    if getattr(final, "confidence_note", ""):
        print(f"  [note: {final.confidence_note}]")
    if status == "refused":
        print("=" * 60)
        return
    print()
    print("SQL:")
    print(f"  {final.sql}")
    print()
    print("DATA:")
    print(f"  {final.result.preview()}")
    print()
    print(f"Grounding check: {'PASSED' if final.grounding_passed else 'FAILED'}")
    for issue in (final.grounding_issues or []):
        print(f"  - {issue}")
    print("=" * 60)


def interactive_mode(bundle, doc_path: str) -> None:
    """Runs a REPL loop, accepting questions until the user types 'quit'."""
    print("\n" + "=" * 60)
    print("  Q&A System — Interactive Mode")
    print(f"  Schema: {doc_path}")
    print(f"  Tables: {len(bundle.doc.tables)} | "
          f"Columns: {len(bundle.doc.columns)} | "
          f"Relationships: {len(bundle.doc.relationships)}")
    print("  Type your question, or 'quit' to exit.")
    print("=" * 60)

    while True:
        try:
            question = input("\nQuestion: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break
        print_result(ask(qa_graph, question, doc_path, on_clarify=_terminal_clarify))


def main():
    doc_path, args = resolve_doc_path(sys.argv[1:])

    print("\n" + "=" * 60)
    print("  STARTING Q&A SYSTEM")
    print(f"  Documentation: {doc_path}")
    print("=" * 60)

    bundle = build_or_load_index(doc_path)
    set_index_bundle(bundle)

    if args:
        question = " ".join(args)
        print_result(ask(qa_graph, question, doc_path, on_clarify=_terminal_clarify))
    else:
        interactive_mode(bundle, doc_path)


if __name__ == "__main__":
    main()
