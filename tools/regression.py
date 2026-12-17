"""
Regression test from the golden examples (25/11): every question a user verified is asked again through the
full Q&A workflow (NOT from the cache) and its result is compared with the verified result. Run it after every
change of the documentation or the code.

  PYTHONPATH=. python3proj tools/regression.py crm_dw            # uses the documentation the UI uses for crm_dw
  PYTHONPATH=. python3proj tools/regression.py social_db
"""
import os
import sys

sys.path.insert(0, ".")
from dotenv import load_dotenv

load_dotenv()


def main(schema: str):
    from qa import golden
    from qa.graph.qa_workflow import qa_graph, set_index_bundle
    from qa.indexing.index_cache import build_or_load_index
    from qa.runner import ask
    from social.pipeline.social_orchestrator import _get_doc_path
    os.environ["DB_NAME"] = schema
    doc = _get_doc_path(schema)
    items = golden.verified(doc)
    if not items:
        sys.exit(f"No verified examples for {doc} yet.")
    set_index_bundle(build_or_load_index(doc))
    ok, fail = 0, []
    for e in items:
        res = ask(qa_graph, e["question"], doc, on_clarify=lambda q: None, use_golden=False)
        r = getattr(res.get("final"), "result", None)
        sig = golden.signature(r.columns, r.rows) if r is not None and r.success else ""
        if sig and sig == e.get("signature"):
            ok += 1
            print(f"  PASS  {e['question']}")
        else:
            fail.append(e["question"])
            print(f"  FAIL  {e['question']}   (status {res.get('status')})")
    print(f"\n{ok}/{len(items)} verified questions still give the verified result.")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__))
