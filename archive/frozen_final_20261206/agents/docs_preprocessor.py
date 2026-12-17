import os
from graph.state import AgentState
from core.vector_store import build_vector_store


def _read_file(path: str) -> str:
    """
    Reads a file and returns its text content.
    Supports: .txt, .md, .docx
    Falls back through encodings for plain text files.
    """
    ext = os.path.splitext(path)[1].lower()
    filename = os.path.basename(path)

    # Skip Word temp files (start with ~$)
    if filename.startswith("~$"):
        return ""

    # Word documents
    if ext == ".docx":
        try:
            from docx import Document
            doc = Document(path)
            content = []
            for para in doc.paragraphs:
                if para.text.strip():
                    content.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        content.append(row_text)
            return "\n".join(content)
        except Exception as e:
            return f"[ERROR reading .docx: {e}]"

    # Plain text files — try multiple encodings
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            with open(path, "r", encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue

    return "[ERROR: Could not decode file]"


def docs_preprocessor_node(state: AgentState):
    """
    Node 0: Reads all documentation files from the provided paths and builds
    a RAG-style in-memory vector store (agents/vector_store.py) instead of
    concatenating everything into a single flat string.

    Why: dumping every supplementary doc into one giant block doesn't scale
    (context bloat, irrelevant text "polluting" reasoning) once there are
    multiple/large documentation files. Instead, each doc is paragraph-chunked
    and embedded; downstream agents will later query this store to retrieve
    only the chunks relevant to the specific table/cluster they're working on
    (see agents/ddl_analyzer.py and agents/doc_merger.py for the retrieval side).

    Supports .txt, .md, .docx files. Skips Word temp files (~$).
    """
    docs_by_file = {}

    if state.get("doc_file_paths"):
        for path in state["doc_file_paths"]:
            if not os.path.exists(path):
                print(f"  [WARNING] File not found: {path}")
                continue

            filename = os.path.basename(path)

            if filename.startswith("~$"):
                print(f"  [SKIP] Temp file ignored: {filename}")
                continue

            content = _read_file(path)
            if not content:
                print(f"  [SKIP] Empty content: {filename}")
                continue

            docs_by_file[filename] = content
            print(f"  [OK] Loaded: {filename} ({len(content)} chars)")

    print(f"  [docs_preprocessor] Building vector store from {len(docs_by_file)} file(s)...")
    vector_store = build_vector_store(docs_by_file)
    print(f"  [docs_preprocessor] Vector store built with {len(vector_store)} chunk(s).")

    # docs_content kept as a lightweight fallback/legacy field (small, just
    # for the ddl_analyzer's initial technical pass) — but the heavy lifting
    # for doc_merger now happens via retrieval, not concatenation.
    docs_content_summary = f"{len(docs_by_file)} supplementary document(s) loaded: " \
        f"{', '.join(docs_by_file.keys())}" if docs_by_file else "No supplementary documents provided."

    return {
        "docs_content": docs_content_summary,
        "doc_vector_store": vector_store
    }